# signal - Callback system based on Signals and Slots, and "Delphi events"

## Overview

::: firebird.base.signal
    options:
        members: false

### Signals and Slots

Signals and slots are suitable for 1:N notification schemes. The `Signal` works as a point
to which one or more Slots could be connected. When `Signal` is "emitted", all connected
slots are called (executed). It's possible to pass parameters to slot callables, but any
value returned by slot callable is ignored. The Signal contructor takes [inspect.Signature][]
argument that defines the required signature that callables (slots) must have to connect
to this signal.

This mechanism is provided in two forms:

- The `Signal` class to create signal instances for direct use.
- The `signal` decorator to define signals on classes. This decorator works like builtin
  `property` (without setter and deleter), where the 'getter' method is used only to define
  the signature required for slots.

Connections belong to the individual sender, even when two senders compare equal.
You can connect several methods of the same receiver. Connecting the same method
twice has no additional effect. Passing that method to `disconnect()` removes only
that connection.

Functions, lambdas and partials run first, followed by methods. Each group uses
connection order. A function added during function delivery can run immediately.
Reconnecting a function already called during that emission does not call it twice.
The method list is taken when method delivery starts. Methods added during that
phase wait for the next emission. Disconnecting a pending callback skips it.
An exception stops delivery and propagates to the caller.

**Example:**

```python
from __future__ import annotations
from firebird.base.signal import signal

class Emitor:
    def __init__(self, name: str):
        self.name = name
    def showtime(self):
        self.signal_a(self, 'They Live!', 42)
    @signal
    def signal_a(self, source: Emitor, msg: str, value: int) -> None:
        "Documentation for signal"

class Receptor:
    def __init__(self, name: str):
        self.name = name
    def on_signal_a(self, source: Emitor, msg: str, value: int) -> None:
        print(f"{self.name} received signal from {source.name} ({msg=}, {value=})")
    @classmethod
    def cls_on_signal_a(cls, source: Emitor, msg: str, value: int) -> None:
        print(f"{cls.__name__} received signal from {source.name} ({msg=}, {value=})")

def on_signal_a(source: Emitor, msg: str, value: int):
    print(f"Function 'on_signal_a' received signal from {source.name} ({msg=}, {value=})")

e1 = Emitor('e1')
e2 = Emitor('e2')
r1 = Receptor('r1')
r2 = Receptor('r2')
#
e1.signal_a.connect(r1.on_signal_a)
e1.signal_a.connect(r2.on_signal_a)
e1.signal_a.connect(r1.cls_on_signal_a)
e2.signal_a.connect(on_signal_a)
e2.signal_a.connect(r2.on_signal_a)
#
e1.showtime()
e2.showtime()
```


**Output from sample code**:

```text
r1 received signal from e1 (msg='They Live!', value=42)
r2 received signal from e1 (msg='They Live!', value=42)
Receptor received signal from e1 (msg='They Live!', value=42)
Function 'on_signal_a' received signal from e2 (msg='They Live!', value=42)
r2 received signal from e2 (msg='They Live!', value=42)
```
### Events

Events are suitable for optional callbacks that delegate some functionality to other class
or function.

The 'event' works as a point to which one 'slot' could be connected. The event itself
acts as callable, that executes the connected slot (if assigned). Events may have parameters
and return values. Events could be defined only on classes using `eventsocket` decorator,
that works like builtin `property` (without deleter), where the 'getter' method is used only
to define the signature required for slot, and 'setter' is used to assign the callable.
To disconnect the callable from event, simply assign None to the event.

Each component has its own handler. Assigning a new handler replaces the old one.
If the handler has been collected, `is_set()` returns `False` and calling the event
returns `None`. A live handler can return any value allowed by the event signature,
including `False`. Exceptions pass through to the caller.

**Example:**

```python
from __future__ import annotations
from firebird.base.signal import eventsocket

class Component:
    def __init__(self, name: str):
        self.name = name
    @eventsocket
    def on_init(self, source: Component, arg: str) -> bool:
        "Documentation for event"
    @eventsocket
    def on_exit(self, source: Component) -> None:
        "Documentation for event"
    def showtime(self) -> None:
        print(f"{self.name}.on_init handler is {'SET' if self.on_init.is_set() else 'NOT SET'}")
        print(f"{self.name}.on_exit handler is {'SET' if self.on_exit.is_set() else 'NOT SET'}")
        print("Event handler returned", self.on_init(self, 'argument'))
        print(f"{self.name} does something...")
        self.on_exit(self)

class Container:
    def __init__(self):
        self.c1 = Component('C1')
        self.c1.on_init = self.event_init
        self.c2 = Component('C2')
        self.c2.on_init = self.event_init
        self.c2.on_exit = self.event_exit
        self.c3 = Component('C3')
        self.c3.on_exit = self.event_exit
    def event_init(self, source: Component, arg: str) -> bool:
        print(f"Handlig {source.name}.on_init({arg=})")
        return source is self.c2
    def event_exit(self, source: Component) -> None:
        print(f"Handlig {source.name}.on_exit()")
    def showtime(self) -> None:
        self.c1.showtime()
        self.c2.showtime()
        self.c3.showtime()

cn = Container()
cn.showtime()
```
**Output from sample code**:

```text
C1.on_init handler is SET
C1.on_exit handler is NOT SET
Handlig C1.on_init(arg='argument')
Event handler returned False
C1 does something...
C2.on_init handler is SET
C2.on_exit handler is SET
Handlig C2.on_init(arg='argument')
Event handler returned True
C2 does something...
Handlig C2.on_exit()
C3.on_init handler is NOT SET
C3.on_exit handler is SET
Event handler returned None
C3 does something...
Handlig C3.on_exit()
```

### Callback signatures and lifetime

Match the declared parameter names, order, kinds, defaults and annotations.
Defaults must match in both type and value, so `True` and `1` are distinct.
Signals ignore return annotations and return values. An eventsocket also checks
the return annotation. A callback can add optional keyword-capable parameters
when they preserve every existing argument binding. For example, a callback
`def handle(value, *, scale=1)` can receive a signal declared with `(value)`.
An extra positional parameter before `*args` can intercept an argument, and an
extra named parameter can capture a keyword intended for `**kwargs`.

Keep a reference to an ordinary function or method receiver for as long as it
should receive calls. Both mechanisms hold these weakly. For a bound method they
retain the underlying function, even when it was bound dynamically. They retain lambdas and
`functools.partial` objects strongly. If one captures the sender or component,
disconnect it explicitly, clear the signal, or assign `None` to the eventsocket
when tearing down the component.

## Classes

::: firebird.base.signal.Signal

::: firebird.base.signal._EventSocket

## Decorators

::: firebird.base.signal.signal

::: firebird.base.signal.eventsocket
