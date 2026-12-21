# Notify listeners or delegate a decision

[Published guide and API](https://firebird-base.readthedocs.io/signal/index.md)

Use `@signal` for per-instance notifications. Use `@eventsocket` when
one optional handler supplies a result. The decorated methods declare
signatures. Put the fallback policy in the caller.

```python
from firebird.base.signal import eventsocket, signal

class Importer:
    @eventsocket
    def allow(self, name: str) -> bool:
        """Decide whether to accept this file."""

    @signal
    def accepted(self, name: str) -> None:
        """Announce an accepted file."""

    def submit(self, name):
        if self.allow.is_set() and not self.allow(name):
            return False
        self.accepted(name)
        return True

seen = []

def record(name: str) -> None:
    seen.append(name)

def csv_only(name: str) -> bool:
    return name.endswith(".csv")

job = Importer()
job.accepted.connect(record)
job.allow = csv_only
assert not job.submit("notes.txt")
assert job.submit("prices.csv")
assert seen == ["prices.csv"]
job.allow = None
job.accepted.disconnect(record)
```

Calling an unset socket returns `None`. Test `is_set()` separately when
`False` is meaningful. Assigning another handler replaces the previous one.
Signal results are discarded. For a standalone notification point construct
`Signal` with an `inspect.Signature`. For class-wide subscriptions see
[hooks](hooks.md).

- Copy parameter names, order, kinds, defaults and annotations. Match the
  socket's return annotation too. Include the sender explicitly in the
  signature and call if handlers need it.
- Retain ordinary functions and method receivers while connected. They are
  weakly held. Lambdas and partials are strongly held, so disconnect them
  if they capture the component.
- Functions, lambdas and partials run before methods, in connection order
  within each group. Exceptions propagate and stop delivery.
