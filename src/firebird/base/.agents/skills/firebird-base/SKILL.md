---
name: firebird-base
description: Use firebird-base in Python applications. Consult when designing typed INI settings, reversible text formats, keyed object collections, plugin hooks, signals, contextual logs, call tracing, binary protocols, dynamic protobuf handling or embedded agent skills, even outside Firebird database projects.
metadata:
  provider: firebird-base
  provider-version: "2.1.0"
---

# Choose a firebird-base facility

When activating this skill, check the installed provider version in the target
application's Python environment. Run `python -m firebird.base.skills show firebird-base`
using that interpreter (for example with `hatch run` or `uv run`), or inspect
`get_skill("firebird-base").version`. Compare it with `metadata.provider-version` above.
For older libraries without this API, use `importlib.metadata.version("firebird-base")`.
A mismatch in either direction means the guidance and library may differ.
With the user's authorization, refresh a mismatched project-local physical copy
using `python -m firebird.base.skills install firebird-base .agents/skills --replace`
in the target environment. Obtain explicit authorization before replacing any
global, linked, customized or otherwise user-managed skill. The native installer
refuses symbolic links. If refresh is unavailable, verify relevant API contracts
against the installed library. Equal versions establish release alignment.
Development worktrees may still differ.

Look for application code that would otherwise maintain its own option parsers,
callback lists, identity indexes or logging wrappers. Import from the relevant
`firebird.base.<module>` directly. The package root has no API reexports.
These utilities work independently of a database connection.

Read the reference for the problem at hand. Each includes a working example
and a link to the published module guide.

| Application decision | Start here |
| --- | --- |
| Distinguish an omitted value from `None`, attach error details, define identity or parse a MIME type or ZeroMQ address | [types](references/types.md) |
| Query or partition objects in order, or enforce unique keys in a catalog | [collections](references/collections.md) |
| Round-trip typed values through text or teach configuration about a domain type | [strconv](references/strconv.md) |
| Locate application files, layer INI and environment settings, validate sections or send settings to workers | [config](references/config.md) |
| Notify several listeners on one object or delegate a decision to one handler | [signal](references/signal.md) |
| Let plugins subscribe across instances by class, name or event | [hooks](references/hooks.md) |
| Route records by subsystem and stream while carrying a request ID | [logging](references/logging.md) |
| Observe calls, timings and failures, or enable selected methods from INI | [trace](references/trace.md) |
| Read or assemble a binary frame with explicit byte order and string lengths | [buffer](references/buffer.md) |
| Resolve message and enum names from installed schemas at runtime | [protobuf](references/protobuf.md) |
| Register, discover or install embedded agent skills from Python packages | [skills](references/skills.md) |

Follow a second reference when the design crosses a boundary. For example,
register a text convertor before constructing typed list options. For worker
settings, start with `Config.save_proto()`. Add registry discovery only when
the message type itself varies. Set up logging before enabling trace.

Register process-wide convertors, descriptors, hooks and logging or tracing
policy during startup. Isolate tests that change shared state. Keep user data
out of Python expressions, executable options, imports and evaluated templates.

For exact signatures, compare the installed `firebird-base` version with the
[published documentation index](https://firebird-base.readthedocs.io/llms.txt).
Check version differences before adopting examples from a newer guide.
