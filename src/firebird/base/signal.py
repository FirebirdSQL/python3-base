# SPDX-FileCopyrightText: 2020-present The Firebird Projects <www.firebirdsql.org>
#
# SPDX-License-Identifier: MIT
#
# PROGRAM/MODULE: firebird-base
# FILE:           firebird/base/signal.py
# DESCRIPTION:    Callback system based on Signals and Slots, and "Delphi events"
# CREATED:        22.11.2020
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
# Copyright (c) 2016 Dhruv Govil, PySignal 1.1.4, original code
# fork source: https://github.com/dgovil/PySignal
# Copyright (c) 2020 Firebird Project (www.firebirdsql.org), after fork
# All Rights Reserved.
#
# Contributor(s): Based on PySignal 1.1.4 contributors: John Hood, Jason Viloria,
#                 Adric Worley, Alex Widener
#                 Pavel Císař - fork and reduction & adaptation for firebird-base and
#                               Python 3.8, added Delphi events
#                 ______________________________________

"""This module provides two callback mechanisms:

1.  **Signals and Slots (`Signal`, `signal` decorator):** Inspired by Qt, a signal
    can be connected to multiple slots (callbacks). When the signal is emitted,
    all connected slots are called. Return values from slots are ignored.
2.  **Eventsockets (`eventsocket` decorator):** Similar to Delphi events, an
    eventsocket holds a reference to a **single** slot (callback). Assigning a new
    slot replaces the previous one. Calling the eventsocket delegates the call
    directly to the connected slot. Return values are passed back from the slot.

In both cases, slots can be functions, instance/class methods, `functools.partial`
objects, or lambda functions. The `inspect` module is used to enforce signature
matching between the signal/eventsocket definition and the connected slots.

Important:
    Parameter annotations are significant. Events also require matching return
    annotations. Slots may add defaulted keyword-capable parameters only when
    they preserve the binding of every argument accepted by the declared signature.

Tip:
    You may use [functools.partial][] to adapt callable with different signatures. However,
    you can "mask" only keyword arguments (without default) and leading positional arguments
    (as any positional argument binded by name will not mask-out parameter from signature
    introspection).
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from inspect import Parameter, Signature, ismethod
from typing import Any
from weakref import ReferenceType, ref


def _store_weak(mapping: dict, key: Any, owner: Any, value: Any) -> None:
    """Keep the value until its owner dies, without comparing or hashing owners."""
    def discard(dead):
        entry = mapping.get(key)
        if entry is not None and entry[0] is dead:
            del mapping[key]

    mapping[key] = (ref(owner, discard), value)


def _matches(expected: Signature, given: Signature) -> bool:
    """Allow optional extras only where they cannot intercept a valid argument."""
    if expected.return_annotation != given.return_annotation:
        return False
    required = iter(expected.parameters.values())
    current = next(required, None)
    for param in given.parameters.values():
        if param == current and type(param.default) is type(current.default):
            current = next(required, None)
            continue
        if param.name in expected.parameters or param.default is Parameter.empty:
            return False
        if param.kind not in (Parameter.POSITIONAL_OR_KEYWORD, Parameter.KEYWORD_ONLY):
            return False
        if (param.kind == Parameter.POSITIONAL_OR_KEYWORD and current is not None
                and current.kind <= Parameter.VAR_POSITIONAL):
            return False
        if any(p.kind == Parameter.VAR_KEYWORD for p in expected.parameters.values()):
            return False
    return current is None


class Signal:
    """Handles connections between a signal and multiple slots (callbacks).

    When the signal is emitted, all connected slots are called with the
    provided arguments. Return values from slots are ignored.

    Arguments:
        signature: The `inspect.Signature` object defining the expected parameters for
                   connected slots.

    Important:
        Parameter names, kinds, order, defaults and annotations must match.
        Additional defaulted keyword-capable parameters are allowed when they
        preserve existing bindings. Signals ignore the return annotation.

    Note:
        Signal functions with signatures different from signal could be adapted using
        `functools.partial`. However, you can "mask" only keyword arguments (without
        default) and leading positional arguments (as any positional argument binded
        by name will not mask-out parameter from signature introspection).
    """
    def __init__(self, signature: Signature):
        self._sig: Signature = signature.replace(parameters=[p for p in signature.parameters.values()
                                                             if p.name != 'self'],
                                                 return_annotation=Signature.empty)
        self.block: bool = False
        "Toggle to block / unblock signal transmission"
        self._slots: list[Callable | ReferenceType[Callable]] = []
        self._islots: dict[tuple[int, int], tuple[ReferenceType, Callable]] = {}
    def __call__(self, *args, **kwargs):
        """Shortcut for `emit(*args, **kwargs)`."""
        self.emit(*args, **kwargs)
    def emit(self, *args, **kwargs) -> None:
        """Emit the signal, calling all connected slots with the given arguments.

        Does nothing if `self.block` is True. Handles different storage types
        (functions, methods, lambdas, partials) correctly.

        Arguments:
            *args: Positional arguments to pass to the slots.
            **kwargs: Keyword arguments to pass to the slots.
        """
        if self.block:
            return
        # Keep additions visible during delivery, but call a reconnected
        # function only once. Removal can shift several earlier entries.
        delivered: dict[int, ReferenceType] = {}
        index = 0
        while index < len(self._slots):
            entry = self._slots[index]
            slot = entry() if isinstance(entry, ref) else entry
            if slot is not None:
                # An earlier callback can die and its ID can be reused during emission.
                key = id(slot)
                previous = delivered.get(key)
                if previous is None or previous() is not slot:
                    delivered[key] = entry if isinstance(entry, ref) else ref(slot)
                    slot(*args, **kwargs)
            del slot
            if index < len(self._slots) and self._slots[index] is entry:
                index += 1
            else:
                index = 0
        # Snapshot weak references so removal during delivery is safe.
        for key, connection in tuple(self._islots.items()):
            receiver, method = connection
            if self._islots.get(key) is connection and (obj := receiver()) is not None:
                method(obj, *args, **kwargs)
                del obj
    def connect(self, slot: Callable) -> None:
        """Connect a callable slot to this signal.

        The slot will be called whenever the signal is emitted.

        Arguments:
            slot: The callable (function, method, lambda, partial) to connect.
                  Its signature must match the signal's signature (see class docs).

        Raises:
            ValueError: If `slot` is not callable or if its signature does not match
                    the signal's signature (parameters and their types/names/kinds,
                    excluding return type and allowing extra keyword args with defaults).

        Storage Note:
            - Regular functions are stored using `weakref.ref` to avoid preventing
              garbage collection if the signal outlives the function's scope.
            - Methods are identified by their receiver and function. Receivers
              are held weakly.
            - Lambdas and `functools.partial` objects are stored directly, as weak
              references to them are often problematic.
        """
        if not callable(slot):
            raise ValueError(f"Connection to non-callable '{slot.__class__.__name__}' object failed")
        # Verify signatures
        sig = Signature.from_callable(slot).replace(return_annotation=Signature.empty)
        if not _matches(self._sig, sig):
            raise ValueError("Callable signature does not match the signal signature")
        if ismethod(slot):
            key = (id(slot.__self__), id(slot.__func__))
            if key not in self._islots:
                _store_weak(self._islots, key, slot.__self__, slot.__func__)
        elif isinstance(slot, partial) or slot.__name__ == '<lambda>':
            if not any(entry is slot for entry in self._slots):
                self._slots.append(slot)
        elif ref(slot) not in self._slots:
            owner = ref(self)

            def discard(dead):
                if (emitter := owner()) is not None and dead in emitter._slots:
                    emitter._slots.remove(dead)

            self._slots.append(ref(slot, discard))

    def disconnect(self, slot: Callable) -> None:
        """Disconnect a previously connected slot from the signal.

        Attempts to remove the specified slot. Does nothing if the slot
        is not currently connected or not callable.

        Arguments:
            slot: The callable that was previously passed to `connect()`.
        """
        if not callable(slot):
            return

        if ismethod(slot):
            self._islots.pop((id(slot.__self__), id(slot.__func__)), None)
        else:
            for index, entry in enumerate(self._slots):
                if (entry() if isinstance(entry, ref) else entry) is slot:
                    del self._slots[index]
                    break
    def clear(self) -> None:
        """Clears the signal of all connected slots.
        """
        self._slots.clear()
        self._islots.clear()


class signal: # noqa: N801
    """Decorator to define a `Signal` instance as a read-only property on a class.

    The decorated function's signature (excluding 'self') defines the required
    signature for slots connecting to this signal. The body of the decorated
    function is never executed.

    A unique `Signal` instance is lazily created for each object instance the
    first time the signal property is accessed.

    Example:
        ```python
        class MyClass:
            @signal
            def value_changed(self, new_value: int):
                # This signature dictates slots must accept (new_value: int)
                pass # Body is ignored

        instance = MyClass()
        instance.value_changed.connect(my_slot_function)
        instance.value_changed.emit(10)
        ```
    """
    def __init__(self, fget, doc=None):
        self._sig_ = Signature.from_callable(fget)
        self._map: dict[int, tuple[ReferenceType, Signal]] = {}
        if doc is None and fget is not None:
            doc = fget.__doc__
        self.__doc__ = doc
    def __get__(self, obj, objtype):
        if obj is None:
            return self
        key = id(obj)
        entry = self._map.get(key)
        if entry is None or entry[0]() is not obj:
            value = Signal(self._sig_)
            _store_weak(self._map, key, obj, value)
            return value
        return entry[1]
    def __set__(self, obj, val):
        raise AttributeError("Can't assign to signal")
    def __delete__(self, obj):
        raise AttributeError("Can't delete signal")

class _EventSocket:
    """Internal EventSocket handler.
    """
    def __init__(self, slot: Callable | None=None):
        self._receiver = None
        if ismethod(slot):
            self._receiver = ref(slot.__self__)
            self._slot = slot.__func__
        elif slot is None or isinstance(slot, partial) or slot.__name__ == '<lambda>':
            self._slot = slot
        else:
            self._slot = ref(slot)

    def __call__(self, *args, **kwargs):
        if self._receiver is not None:
            receiver = self._receiver()
            if receiver is None:
                return None
            return self._slot(receiver, *args, **kwargs)
        slot = self._slot() if isinstance(self._slot, ref) else self._slot
        if slot is not None:
            return slot(*args, **kwargs)
        return None

    def is_set(self) -> bool:
        """Return whether the assigned callback is still alive."""
        if self._receiver is not None:
            return self._receiver() is not None
        return self._slot() is not None if isinstance(self._slot, ref) else self._slot is not None


class eventsocket: # noqa: N801
    """Decorator defining a property that holds a single callable slot (like a Delphi event).

    Assigning a callable (function, method, lambda, partial) to the property connects it
    as the event handler. Assigning `None` disconnects the current handler. Calling the
    property like a method invokes the currently connected handler, passing through
    arguments and returning its result.

    The decorated function's signature (excluding 'self' but including the return
    type annotation) defines the required signature for the assigned slot.

    Use the `is_set()` method on the property access to check if a handler is assigned.

    Example:
        ```python
        class MyComponent:
            @eventsocket
            def on_update(self, data: dict) -> None:
                # Slots must match (data: dict) -> None
                pass

            def do_update(self) -> None:
                data = {'value': 1}
                self.on_update(data) # Call the assigned handler (or pass if not set)

        def my_handler(data: dict) -> None:
            print(f"Handler received: {data}")

        comp = MyComponent()
        comp.on_update = my_handler # Connect handler
        comp.do_update()            # Calls my_handler
        comp.on_update = None       # Disconnect handler
        ```

    Important:
        Signature matching includes parameter names, types, kinds, order, *and* the
        return type annotation. The only exception is that the assigned slot may have
        extra defaulted keyword-capable parameters that preserve existing bindings.

    Storage Note:
        Similar to `Signal`, functions and methods are stored using weak references
        where appropriate to prevent memory leaks. Lambdas/partials are stored directly.
    """
    _empty: _EventSocket = _EventSocket()
    def __init__(self, fget: Callable, doc: str | None=None):
        # Store callable for later signature inspection
        self._callable = fget
        self._map: dict[int, tuple[ReferenceType, _EventSocket]] = {}
        if doc is None and fget is not None:
            doc = fget.__doc__
        self.__doc__ = doc
    def __get__(self, obj, objtype):
        if obj is None:
            return self
        entry = self._map.get(id(obj))
        return entry[1] if entry is not None and entry[0]() is obj else eventsocket._empty
    def __set__(self, obj, value):
        if value is None:
            self._map.pop(id(obj), None)
            return
        if not callable(value):
            raise ValueError(f"Connection to non-callable '{value.__class__.__name__}' object failed")
        # Verify signatures
        expected_sig: Signature = Signature.from_callable(self._callable, eval_str=True)
        # Remove 'self' from list of parameters
        expected_sig = expected_sig.replace(parameters=[v for k,v in expected_sig.parameters.items()
                                                        if k.lower() != 'self'])

        given_sig = Signature.from_callable(value, eval_str=True)
        if not _matches(expected_sig, given_sig):
            raise ValueError("Callable signature does not match the event signature")
        _store_weak(self._map, id(obj), obj, _EventSocket(value))
    def __delete__(self, obj):
        raise AttributeError("Can't delete eventsocket")
