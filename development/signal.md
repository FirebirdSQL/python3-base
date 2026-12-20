# `firebird.base.signal`

Source: `src/firebird/base/signal.py`. Tests: `tests/test_signal.py`.

The module provides two callback models. `Signal` validates connected slot signatures against
an `inspect.Signature`, then emits to connected functions, methods, lambdas, or partials.
The `signal` descriptor creates a separate signal for each object instance from a decorated
method signature. `eventsocket` is an optional single-callback descriptor with signature
checking; callers can inspect whether a callback is set.

Descriptor state uses owner identity and a weak reference. Cleanup checks the stored
reference before deleting an entry so it can safely handle object ID reuse. Method
connections use both the receiver and function identities. Signals and eventsockets
hold a method's receiver weakly and its underlying function strongly, including
dynamically bound methods. Standalone functions are weakly held. Lambdas and
partials are retained until disconnection.

Functions run before methods, in connection order within each group. Function delivery
sees additions and suppresses repeat delivery on reconnection. Check the delivered
callback's weak reference before treating a reused ID as a duplicate. Method delivery takes a
snapshot of weak connections and skips removed or collected receivers. New connections
made during the method phase wait for the next emission. Blocking is checked at entry.
Exceptions propagate to the caller.

Both callback models compare parameters in declaration order, including the type
and value of each default. Extras must accept a
keyword, have a default and preserve all existing bindings, including variadic arguments.
Only eventsockets require matching return annotations and return the handler's result.
