# SPDX-FileCopyrightText: 2020-present The Firebird Projects <www.firebirdsql.org>
#
# SPDX-License-Identifier: MIT
#
# PROGRAM/MODULE: firebird-base
# FILE:           firebird/base/hooks.py
# DESCRIPTION:    Hook manager
# CREATED:        14.5.2020
#
# The contents of this file are subject to the MIT License
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# Copyright (c) 2020 Firebird Project (www.firebirdsql.org)
# All Rights Reserved.
#
# Contributor(s): Pavel Císař (original code)
#                 ______________________________________

"""This module provides a general framework for callbacks and "hookable" events,
implementing a variation of the publish-subscribe pattern. It allows different
parts of an application to register interest in events triggered by specific
objects or classes and execute custom code (callbacks) when those events occur.
"""

from __future__ import annotations

from collections.abc import Callable, MutableMapping
from dataclasses import dataclass, field
from enum import Enum, Flag, auto
from typing import Any, cast
from weakref import ReferenceType, ref

from .collections import Registry
from .types import ANY, Distinct, Singleton


@dataclass(order=True, frozen=True)
class Hook(Distinct):
    """Represents a registered hook subscription.

    Instances of this class store the details of a callback registered
    for a specific event and source combination within the `HookManager`.

    Arguments:
        event: The specific event this hook subscribes to (can be `ANY`).
        cls: The specific class this hook targets. `ANY` if targeting an instance/name directly or globally.
        instance: The specific instance or instance name this hook targets. `ANY` if targeting a class or globally.
        callbacks: A list of callable functions to be executed when the specified event occurs for the specified source.
    """
    event: Any
    "The specific event this hook subscribes to (can be `ANY`)."
    cls: type = ANY
    "The specific class this hook targets. `ANY` if targeting an instance/name directly or globally."
    instance: Any = ANY
    "The specific instance or instance name this hook targets. `ANY` if targeting a class or globally."
    callbacks: list[Callable] = field(default_factory=list)
    "A list of callable functions to be executed when the specified event occurs for the specified source."
    def get_key(self) -> Any:
        """Return the public (event, class, instance/name) tuple.

        The manager's registry compares the instance by identity. Ordinary
        Python tuples follow the instance's own equality and hashing rules.
        """
        return (self.event, self.cls, self.instance)


class _InstanceKey:
    """Own the key's source independently of the stored Hook."""
    __slots__ = ('source',)

    def __init__(self, source):
        self.source = source

    def __hash__(self):
        return id(self.source)

    def __eq__(self, other):
        return isinstance(other, _InstanceKey) and self.source is other.source


def _index_key(key):
    """Translate a public hook tuple for identity-based storage."""
    if isinstance(key, tuple) and len(key) == 3:  # noqa: PLR2004
        event, cls, source = key
        if source is not ANY and not isinstance(source, str):
            return (event, cls, _InstanceKey(source))
    return key


class _HookIndex(dict):
    """Apply identity semantics at the registry's dictionary boundary."""
    def __getitem__(self, key):
        return super().__getitem__(_index_key(key))
    def __setitem__(self, key, value):
        super().__setitem__(_index_key(key), value)
    def __delitem__(self, key):
        super().__delitem__(_index_key(key))
    def __contains__(self, key):
        return super().__contains__(_index_key(key))
    def get(self, key, default=None):
        return super().get(_index_key(key), default)
    def pop(self, key, *args):
        return super().pop(_index_key(key), *args)


class _HookRegistry(Registry):
    """Keep raw tuple and Hook lookups consistent, including on registry copies."""
    def __init__(self, data=None):
        if isinstance(data, _HookRegistry):
            self._reg = _HookIndex(data._reg)
        else:
            self._reg = _HookIndex()
            if data:
                self.update(data)
    def popitem(self, *, last: bool=True) -> Distinct:
        if last or not self._reg:
            return super().popitem(last=last)
        # FIFO removal must use the stored index key, even after explicit assignment.
        return dict.pop(self._reg, next(iter(self._reg)))


class _InstanceNames(MutableMapping):
    """Weakly associate names with instances, independently of value equality."""
    def __init__(self):
        self._entries: dict[int, tuple[ReferenceType, str]] = {}
    def __len__(self):
        return len(self._entries)
    def __iter__(self):
        for owner, _ in tuple(self._entries.values()):
            if (instance := owner()) is not None:
                yield instance
    def __getitem__(self, instance):
        entry = self._entries.get(id(instance))
        if entry is None or entry[0]() is not instance:
            raise KeyError(instance)
        return entry[1]
    def __setitem__(self, instance, name):
        key = id(instance)

        def discard(dead):
            entry = self._entries.get(key)
            if entry is not None and entry[0] is dead:
                del self._entries[key]

        self._entries[key] = (ref(instance, discard), name)
    def __delitem__(self, instance):
        del self._entries[id(instance)]
    def clear(self):
        self._entries.clear()
    def copy(self):
        """Return an independent weak mapping of the same live instances."""
        result = _InstanceNames()
        result.update(self)
        return result
    def keyrefs(self):
        """Return weak references to the registered instances."""
        return [owner for owner, _ in self._entries.values()]


class HookFlag(Flag):
    """Internal flags used by HookManager to optimize callback lookups.

    These flags track the *types* of registrations present (e.g., if any
    instance hooks, class hooks, or ANY_EVENT hooks exist) to potentially
    speed up `get_callbacks` by avoiding unnecessary checks.
    """
    NONE = 0
    "NONE value"
    INSTANCE = auto()
    "A hook targets a specific object instance"
    CLASS = auto()
    "A hook targets a class (applies to all instances)"
    NAME = auto()
    "A hook targets a registered instance name"
    ANY_EVENT = auto()
    "A hook targets ANY event"
    ANY_SOURCE = auto()
    "A hook targets ANY source"

class HookManager(Singleton):
    """Manages the registration and retrieval of hooks (callbacks).

    This singleton class acts as the central registry for hookable classes,
    named instances, and the hooks themselves. It provides methods to add,
    remove, and retrieve callbacks based on event and source specifications.
    """
    def __init__(self):
        self.obj_map: MutableMapping[Any, str] = _InstanceNames()
        self.hookables: dict[type, set[Any]] = {}
        self.hooks: Registry = _HookRegistry()
        self.flags: HookFlag = HookFlag.NONE
    def _update_flags(self, event: Any, cls: type, obj: Any) -> None:
        if event is ANY:
            self.flags |= HookFlag.ANY_EVENT
        if cls is ANY and obj is ANY:
            self.flags |= HookFlag.ANY_SOURCE
        if cls is not ANY:
            self.flags |= HookFlag.CLASS
        if obj is not ANY:
            self.flags |= HookFlag.NAME if isinstance(obj, str) else HookFlag.INSTANCE
    def register_class(self, cls: type, events: type[Enum] | set | None=None) -> None:
        """Register a class as being capable of generating hookable events.

        Registration is necessary for validation when adding hooks and potentially
        for optimizing callback lookups.

        Arguments:
            cls: The class that acts as an event source.
            events: The set of events this class (and its instances) can trigger.
                    Can be specified using an `~enum.Enum` type (recommended),
                    a `set` of event identifiers, or `None` if events are not
                    statically known or validated at registration time.

        Raises:
            TypeError: If `events` is provided but is not an Enum type or a set.
        """
        event_set = set()
        if events is not None:
            if isinstance(events, type) and issubclass(events, Enum):
                event_set = set(events.__members__.values())
            elif isinstance(events, set):
                event_set = events
            else:
                raise TypeError("`events` must be an Enum type or a set")
        self.hookables[cls] = event_set # Store the processed set
    def register_name(self, instance: Any, name: str) -> None:
        """Associate a unique string name with an instance of a hookable class.

        The association is weak and specific to this instance. Registering a
        name again for the same object replaces its previous association.
        Hooks registered under a string remain installed when the object dies.

        Arguments:
            instance: An instance of a class previously registered via `register_class`.
            name:     A unique string name to assign to the instance.

        Raises:
            TypeError: If `instance` is not an instance of any registered hookable class.
        """
        if not isinstance(instance, tuple(self.hookables.keys())):
            raise TypeError("The instance is not of hookable type")
        self.obj_map[instance] = name
    def add_hook(self, event: Any, source: Any, callback: Callable) -> None:
        """Register a callback function (hook) for a specific event and source.

        Arguments:
            event:    The event identifier the callback subscribes to. Can be `ANY`
                      to subscribe to all events from the specified source.
            source:   The source of the event. Can be:

                      - A hookable class (registered via `register_class`): The callback
                        will trigger for this event from *any* instance of this class.
                      - An instance of a hookable class: The callback will trigger
                        only for this event from **this specific** instance.
                      - A string name (registered via `register_name`): The callback
                        will trigger only for this event from the instance associated
                        with this name.
                      - `ANY`: The callback will trigger for this event from *any* source.
            callback: The function or method to be called when the event occurs.

        Important:
            The manager retains callbacks and direct instance sources strongly
            until removal. Instance matching uses object identity.

            The signature of the `callback` function must match the signature expected
            by the code that *triggers* the event (the event provider). This framework
            does not enforce signature matching; it's the responsibility of the event
            provider and consumer documentation.

        Raises:
            TypeError: If `source` is a class/instance type not registered as hookable,
                       or if `source` is not a class, instance, name, or `ANY`.
            ValueError: If `event` is not `ANY` and is not declared as a supported event
                        by the specified `source` class (during `register_class`).
        """
        cls: type = ANY
        obj: Any = ANY
        if source is ANY:
            pass
        elif isinstance(source, type):
            if source in self.hookables:
                cls = source
                if event is not ANY:
                    found = False
                    for cls_ in (c for c in self.hookables if issubclass(cls, c)):
                        if event in self.hookables[cls_]:
                            found = True
                            break
                    if not found:
                        raise ValueError(f"Event '{event}' is not supported by '{cls.__name__}'")
            else:
                raise TypeError("The type is not registered as hookable")
        elif isinstance(source, tuple(self.hookables)):
            obj = source
            if event is not ANY:
                found = False
                for cls_ in (c for c in self.hookables if isinstance(obj, c)):
                    if event in self.hookables[cls_]:
                        found = True
                        break
                if not found:
                    raise ValueError(f"Event '{event}' is not supported by '{obj.__class__.__name__}'")
        elif isinstance(source, str):
            obj = source
        else:
            raise TypeError("Subject must be hookable class or instance, or name")
        self._update_flags(event, cls, obj)
        key = (event, cls, obj)
        hook: Hook = self.hooks[key] if key in self.hooks else self.hooks.store(Hook(*key))
        hook.callbacks.append(callback)
    def remove_hook(self, event: Any, source: Any, callback: Callable) -> None:
        """Remove a previously registered hook callback.

        Arguments:
            event:    The event identifier used when registering the hook.
            source:   The hookable class, instance, name, or `ANY` used when registering.
            callback: The specific callback function instance that was registered.

        Important:
            To successfully remove a hook, all arguments (`event`, `source`, `callback`)
            must *exactly* match the values used in the original `add_hook()` call.
            Comparing function objects requires using the **same** function object.

            This method does nothing if no matching hook registration is found.
        """
        cls: type = ANY
        obj: Any = ANY
        if isinstance(source, type):
            cls = source
        else:
            obj = source
        key = (event, cls, obj)
        hook: Hook | None = self.hooks.get(key)
        if hook is not None:
            hook.callbacks.remove(callback)
            if not hook.callbacks:
                del self.hooks[key]
                self.flags = HookFlag.NONE
                for h in self.hooks:
                    self._update_flags(h.event, h.cls, h.instance)
    def remove_all_hooks(self) -> None:
        """Removes all installed hooks.
        """
        self.hooks.clear()
        self.flags = HookFlag.NONE
    def reset(self) -> None:
        """Removes all installed hooks and unregisters all hookable classes and instances.
        """
        self.remove_all_hooks()
        self.hookables.clear()
        self.obj_map.clear()
    def get_callbacks(self, event: Any, source: Any) -> list:
        """Return a list of all callbacks applicable to the specified event and source.

        The method searches for matching hook registrations based on the provided
        `event` and `source`, considering class hierarchy, registered names, and
        the `ANY` sentinel for broader matches.

        Arguments:
            event:  The specific event identifier being triggered.
            source: The source triggering the event. Can be:

                    - An instance of a hookable class.
                    - A hookable class itself (e.g., for class-level events).
                    - A registered string name.

                    Note:
                       Using `ANY` as the `source` here is generally not meaningful,
                       as event triggers typically originate from a specific source.

        Returns:
            A new list of callbacks. For an instance, lookup visits the exact
            object, its registered name, and matching classes in registration
            order. A class or name supplied directly selects that class or name.
            Global hooks follow. Each group contributes the specific event
            before the wildcard event, in callback registration order.
        """
        result: list[Callable] = []
        hook: Hook | None
        if isinstance(source, type):
            if HookFlag.CLASS in self.flags:
                if (hook := self.hooks.get((event, source, ANY))) is not None:
                    result.extend(cast(Hook, hook).callbacks)
                if HookFlag.ANY_EVENT in self.flags and (hook := self.hooks.get((ANY, source, ANY))) is not None:
                    result.extend(cast(Hook, hook).callbacks)
        elif isinstance(source, str):
            if HookFlag.NAME in self.flags:
                if (hook := self.hooks.get((event, ANY, source))) is not None:
                    result.extend(cast(Hook, hook).callbacks)
                if HookFlag.ANY_EVENT in self.flags and (hook := self.hooks.get((ANY, ANY, source))) is not None:
                    result.extend(cast(Hook, hook).callbacks)
        else:
            if HookFlag.INSTANCE in self.flags:
                if (hook := self.hooks.get((event, ANY, source))) is not None:
                    result.extend(cast(Hook, hook).callbacks)
                if HookFlag.ANY_EVENT in self.flags and (hook := self.hooks.get((ANY, ANY, source))) is not None:
                    result.extend(cast(Hook, hook).callbacks)
            if HookFlag.NAME in self.flags:
                if (name := self.obj_map.get(source)) is not None:
                    if (hook := self.hooks.get((event, ANY, name))) is not None:
                        result.extend(cast(Hook, hook).callbacks)
                    if HookFlag.ANY_EVENT in self.flags and (hook := self.hooks.get((ANY, ANY, name))) is not None:
                        result.extend(cast(Hook, hook).callbacks)
            if HookFlag.CLASS in self.flags:
                for cls in (c for c in self.hookables if isinstance(source, c)):
                    if (hook := self.hooks.get((event, cls, ANY))) is not None:
                        result.extend(cast(Hook, hook).callbacks)
                    if HookFlag.ANY_EVENT in self.flags and (hook := self.hooks.get((ANY, cls, ANY))) is not None:
                        result.extend(cast(Hook, hook).callbacks)
        if HookFlag.ANY_SOURCE in self.flags:
            if (hook := self.hooks.get((event, ANY, ANY))) is not None:
                result.extend(cast(Hook, hook).callbacks)
            if event is not ANY and HookFlag.ANY_EVENT in self.flags \
                    and (hook := self.hooks.get((ANY, ANY, ANY))) is not None:
                result.extend(cast(Hook, hook).callbacks)
        return result

hook_manager: HookManager = HookManager()
"Hook manager singleton instance."

register_class = hook_manager.register_class
"Shortcut for `hook_manager.register_class()`"
register_name = hook_manager.register_name
"shortcut for `hook_manager.register_name()`"
add_hook = hook_manager.add_hook
"shortcut for `hook_manager.add_hook()`"
get_callbacks = hook_manager.get_callbacks
"shortcut for `hook_manager.get_callbacks()`"
