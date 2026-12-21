# Route records and carry request context

[Published guide and API](https://firebird-base.readthedocs.io/logging/index.md)

Keep standard Python logging handlers, levels and formatters. Use
`get_logger(agent, topic=...)` to separate who produced the record
(agent), which subsystem owns it (domain), the stream (topic) and the
current unit of work (context). Keep request IDs out of logger names.

```python
import logging
from firebird.base.logging import DOMAIN, TOPIC, ContextFilter, get_logger, logging_manager

handler = logging.StreamHandler()
handler.addFilter(ContextFilter())
handler.setFormatter(logging.Formatter("%(name)s %(agent)s %(context)s %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[handler])
logging_manager.logger_fmt = ["app", DOMAIN, TOPIC]
logging_manager.set_domain_mapping("jobs", ["importer"])

class Importer:
    _agent_name_ = "importer"

    def start(self, batch_id):
        log = get_logger(self, topic="progress")
        log.extra["context"] = batch_id
        log.info("Starting import")

Importer().start("batch-7")
# app.jobs.progress importer batch-7 Starting import
```

Configure once at application startup. For an existing logging setup, add
`ContextFilter()` to each handler whose formatter expects context fields
on ordinary records too. The default empty `logger_fmt` routes to root.
With the format above, [trace](trace.md) for this agent can be filtered
independently via `app.jobs.trace`.

A string agent supplies its name directly. Objects default to the qualified
class name unless they define `_agent_name_`. `set_agent_mapping` applies
one alias before domain lookup. Unmapped agents use `default_domain`.

**Stale request ID?** When processing a record, the adapter reads
`agent.log_context` only if `extra["context"]` is absent. Get a fresh
adapter per request, assign the key explicitly, or remove it to refresh
on the next message. Avoid sharing mutable request context across tasks.

Use standard lazy `%s` arguments or pass `BraceMessage` or `DollarMessage`
as the message to defer formatting. `FStrMessage` evaluates Python, so
keep its template and interpolation context trusted.
