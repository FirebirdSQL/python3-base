# `firebird.base.trace`

Source: `src/firebird/base/trace.py`. Tests: `tests/test_trace.py`.

The `traced` decorator logs before, after, or failed calls through `firebird.base.logging`;
it can include parameters, return values, elapsed time, and exceptions. `TraceFlag` controls
whether and when logging occurs. `TracedMixin` and `TracedMeta` support automatic class
participation. `TraceManager` registers classes and method trace definitions, can wrap an
object with `trace_object()`, and loads INI settings through the `Config` subclasses `TraceConfig`,
`TracedClassConfig`, and `TracedMethodConfig`.

The module-level `trace_manager` and aliases `add_trace`, `remove_trace`, and `trace_object`
share state. Trace definitions use `Registry`, and configuration may resolve names through
`types.load()` and values through `strconv`. When changing wrapper behavior, verify return
values, exceptions, signature-sensitive call paths, flags, message contents, and runtime
configuration. Clear manager state between tests.

Trace message templates evaluate Python expressions, and configuration may import
classes. Accept trace configuration and templates only from trusted sources.

Keep the decoration-time `FBASE_TRACE` check separate from runtime activation.
Each wrapper reads its manager's current flags and adds the explicit local flags
on each call. The top-level INI flags belong to the manager alone. A method
setting replaces the corresponding class setting. Validate the configuration
and resolve references before applying loader-requested registrations, flags and
method settings. Merge classes registered during imports before selecting the
current section's descendants. Earlier selections stay fixed. Arbitrary import
side effects, including mixin registration, are outside this guarantee.
Use the same effective agent for callback filtering and logging. Keep `extra`
in the interpolation parameters only.
