# Expose extension points to plugins

[Published guide and API](https://firebird-base.readthedocs.io/hooks/index.md)

Use `hook_manager` when a plugin should observe all instances of a class,
a particular live object or a role that survives object replacement.
For a signature-checked callback on a component see [signal](signal.md).

Document the event identifier, callback arguments, failure policy and
treatment of results. The provider retrieves callbacks and calls them.
Here a callback failure propagates and stops dispatch.

```python
from enum import Enum, auto
from firebird.base.hooks import hook_manager

class Event(Enum):
    FINISHED = auto()

class Worker:
    def finish(self, count):
        for callback in hook_manager.get_callbacks(Event.FINISHED, self):
            callback(self, count)

hook_manager.register_class(Worker, Event)
totals = []

def collect(worker, count):
    totals.append(count)

hook_manager.add_hook(Event.FINISHED, "primary", collect)
try:
    worker = Worker()
    hook_manager.register_name(worker, "primary")
    worker.finish(7)
    Worker().finish(2)
    assert totals == [7]
finally:
    hook_manager.remove_hook(Event.FINISHED, "primary", collect)
```

Subscribe once at plugin setup. The manager does no signature checking.
For instance lookup the returned list follows this order.

1. The exact instance, held strongly by an instance hook. Remove with
   the same object even if other objects compare equal.
2. Its registered name. The association holds the instance weakly and the
   subscription can serve a replacement assigned that name.
3. Matching classes in registration order. Pass `Worker` as the source to
   `hook_manager.add_hook()` to subscribe to events from every `Worker` instance.
4. Global subscriptions using `ANY` from `firebird.base.types` as source.

Within each group, event-specific callbacks precede `ANY` event callbacks.
Use a consistent argument convention for wildcards. The provider must
pass the event itself if handlers need to identify it. Remove only your
subscriptions. `remove_all_hooks()` affects every plugin and `reset()`
also clears class and name registrations.
