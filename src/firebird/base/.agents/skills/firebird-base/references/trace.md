# Diagnose calls without scattering log statements

[Published guide and API](https://firebird-base.readthedocs.io/trace/index.md)

Use `@traced(...)` for a known function. Use `TracedMixin` when the
application chooses which methods to instrument at startup. Both use
[context logging](logging.md) with topic `trace` by default.

```python
import logging
from firebird.base.trace import TraceFlag, TracedMixin, add_trace, trace_manager, traced

logging.basicConfig(level=logging.DEBUG)
trace_manager.flags = TraceFlag.ACTIVE | TraceFlag.AFTER | TraceFlag.FAIL

@traced(with_args=False, has_result=False, msg_failed="Batch rejected")
def count_rows(rows):
    return len(rows)

class Batch(TracedMixin):
    def run(self, rows):
        return count_rows(rows)

add_trace(Batch, "run", with_args=False, has_result=False, msg_failed="Run failed")
batch = Batch()
assert batch.run(["a", "b"]) == 2
```

In a fresh interpreter with tracing enabled this logs two successes with
elapsed times. `FAIL` logs an escaping exception and re-raises it. Use
`BEFORE` to see where a slow call started. For business events with their
own significance, log explicitly.

## If records are missing

1. Check `FBASE_TRACE` **before** imports and instance construction.
   It defaults to `__debug__`. Enabling flags later cannot activate a
   wrapper that was never installed. Configure methods before constructing
   instances. For a class you cannot
   modify, call `trace_manager.register(cls)`, add method settings, then
   call `trace_manager.trace_object(instance)` on each instance to wrap.
2. Installed wrappers combine current manager flags and local flags by
   bitwise OR. They need `ACTIVE` plus a phase. A local `ACTIVE` can keep
   a method tracing after `trace_manager.trace_active = False`.
3. Check logger and handler levels (default trace level is DEBUG), topic
   routing and any `callback` predicate. It receives the logging agent
   and can suppress that call.

## Let operators select methods

Pass a trusted `ConfigParser` to `trace_manager.load_config(parser)`.
In `[trace]`, set `flags` and list class section names in `classes`.
Each class section gives `source` (fully qualified class) and `methods`.
Use `special` to name sections with a single `method` and overrides.
Unreferenced sections are ignored. Special flags replace class flags
before combination with manager flags.

Configuration can import Python modules and message templates evaluate
expressions. Restrict both to trusted authors. `extra` adds interpolation
names only. For sensitive calls suppress arguments and results, replace
failure text that could include exception details, and check agent context.
`max_param_length` limits output length without redacting secrets.
