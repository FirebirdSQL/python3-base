# Build and validate application settings

[Published guide and API](https://firebird-base.readthedocs.io/config/index.md)

Use `get_directory_scheme("myapp")` for platform paths on Linux, Windows
and macOS. Look under `.config` for site settings and `.user_config` for
user overrides. `ConfigParser.read()` can skip unavailable files, so open
mandatory files explicitly and use `read_file()`.

## Define the schema once, layer input, then validate

Give every option an instance attribute matching its name. Read and assign
`option.value` to preserve the option object. Embed a child `Config` directly
for a fixed section. Use `ConfigOption` with a child instance to select a
section by name, or `ConfigListOption` when the deployment sets the count.
For `ConfigOption`, assign a section name and read back the child object
through `.value`. Use `get_as_str()` to retrieve its name.

```python
from configparser import ConfigParser
from firebird.base.config import (
    Config, ConfigListOption, ConfigProto, EnvExtendedInterpolation,
    IntOption, StrOption,
)

class Worker(Config):
    def __init__(self, name):
        super().__init__(name)
        self.queue = StrOption("queue", "Queue name", required=True)

class Service(Config):
    def __init__(self):
        super().__init__("service")
        self.parallelism = IntOption("parallelism", "Concurrent jobs", default=1)
        self.workers = ConfigListOption("workers", Worker, "Consumers", required=True)

    def validate(self):
        super().validate()
        if self.parallelism.value < 1:
            raise ValueError("At least one concurrent job is required")

parser = ConfigParser(interpolation=EnvExtendedInterpolation())
parser.read_string("""
[service]
workers = east, west
[east]
queue = urgent
[west]
queue = batch
""")
parser.read_dict({"service": {"parallelism": "4"}})
settings = Service()
settings.load_config(parser)
settings.validate()
assert settings.parallelism.value == 4
assert [w.queue.value for w in settings.workers.value] == ["urgent", "batch"]
```

Apply overrides in increasing priority. On reload, validate a fresh candidate
before replacing active settings. `super().validate()` checks required
options and active children. Add domain checks such as nonblank names
and cross-field limits.

- Prefer `PathOption`, `DecimalOption`, `UUIDOption`, `BoolOption`,
  `EnumOption` or `FlagOption` over parsing in business code. Use
  `ListOption` for sequences of values, `DataclassOption` for compact
  `name:value` fields. Register custom [convertors](strconv.md) first.
- List, dataclass and section-list text has no quoting or escaping, even
  inside protobuf. By default the reader splits on newlines if present,
  otherwise commas. Empty tokens disappear and outer whitespace is stripped.
  Agree on an explicit `separator` absent from all items on both ends,
  or choose another representation for arbitrary strings.
- With `EnvExtendedInterpolation`, `${env:APP_TOKEN}` inserts the environment
  value literally. Missing variables become empty strings. Check for empty
  credentials explicitly. Use `$$` for a literal dollar in the INI source.
  Allow environment expansion only for trusted inputs.

## Choose the output by its recipient

**Installer.** Generate a template with `Service().get_config()`. Defaults
appear as commented assignments even with `plain=True`. Review defaults
for secrets. Rendering does not validate. Give each active section a name.

**Editor.** Preserve the original document. Effective values lose comments,
layer provenance and interpolation expressions, and may expose resolved
secrets. Edit the intended source separately with interpolation disabled
if normalized INI is acceptable. Export only approved fields.

**Worker.** Continue the example with a fresh message and a receiver with
matching definitions and defaults. Save the parent to include child contents.
Direct `ConfigProto` use needs no [registry](protobuf.md).

```python
message = ConfigProto()
settings.save_proto(message)
payload = message.SerializeToString()
restored = Service()
restored.load_proto(ConfigProto.FromString(payload))
restored.validate()
assert restored.workers.value[1].queue.value == "batch"
```

Loading protobuf overlays existing state. An absent list entry preserves
the destination list. An explicit empty string clears it. For `ListOption`,
assign `[]` to send a clear and `None` on an optional option to omit it.
An optional `ConfigListOption` normalizes `None` to an empty list.
Assigning `None` to a required `ConfigListOption` raises `ValueError`
immediately, while an empty list is rejected during validation.
Blank INI values leave lists unchanged.

Protect the payload like the settings themselves. Both INI and protobuf
can supply executable options. `PyCallableOption` can run code during
loading before signature checks. Restrict it, `PyExprOption` and
`PyCodeOption` to trusted sources.
