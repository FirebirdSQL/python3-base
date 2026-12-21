# `firebird.base.config`

Source: `src/firebird/base/config.py`; wire schema: `proto/config.proto`; generated binding:
`src/firebird/base/config_pb2.py` and stub. Tests: `tests/config/`.

This module has two related parts. `DirectoryScheme` and its Windows, Linux, and macOS
implementations choose application directories through `get_directory_scheme()`. The
macOS directory scheme uses `TMPDIR` when set and `/tmp` when absent, with the
application name and optional version appended. The configuration
framework uses `Config` as a nested container and `Option[T]` as the base for typed values.
`Config` discovers child options and child configurations assigned as attributes. Options
carry defaults, required status, validation, string conversion, and serialization behavior.

For validation and reset, each option manages its own value. The parent recurses separately
into directly embedded configurations. A named section validates its required values even
when the INI section may be omitted. An unnamed optional child skips validation.
`ConfigOption.clear()` clears its existing child and restores the default name or an empty
string. `ConfigListOption.clear()` empties its list, leaving detached children alone.
For INI and protobuf exchange the parent uses `configs` to visit all three kinds of child.
Load options before discovering the children so that section references reflect the overlay.

Concrete options cover strings, integers, floats, decimals, booleans, ZMQ addresses, enums,
flags, UUIDs, MIME types, lists, Python expressions/code/callables, nested configurations
(`ConfigOption`, `ConfigListOption`), dataclasses, and paths. New options must implement
the same value, text, and protobuf paths as comparable options. `ListOption` and `DataclassOption`
rely on `strconv` convertors.

`PyCallableOption` compares parameters in declaration order, including names, kinds,
default types and values, and annotations. Compare evaluated annotations with their
deferred spelling, including qualified forms such as `typing.List[int]`, without
evaluating annotation strings during validation.
Loading Python callable options can execute Python code before signature validation.
Use trusted INI and protobuf sources for executable options.

`load_config()` reads `configparser` sections. `EnvExtendedInterpolation` adds `${env:VAR}`
interpolation. Treat substituted environment values as literal data. INI references
still expand recursively. Strings, code and callables share the vertical-bar margin
convention. Test generated text through the parser as well as hand-written blocks.
`get_config()` generates incomplete templates independently of validation. Skip unnamed
optional sections and unnamed `ConfigOption` targets while retaining their parent
assignments. Reject unnamed required direct sections and unnamed list items. Both
output modes include commented defaults, so select safe options before persisting text.
`get_config()` writes an INI representation. `load_proto()` and `save_proto()` exchange values
via `ConfigProto`; `proto/config.proto` defines its `Value` oneof and nested configuration
maps. Preserve field numbering and existing value meanings when changing this format.

For both list options, check the option map entry and the `as_string` oneof before
interpreting the value. Absence preserves the destination. An explicitly empty string
replaces the list with `[]` before child discovery. Keep that distinction in the protobuf
readers because blank INI input is ignored. A `ListOption` with value `None` skips
writing, while a `ConfigListOption` always writes its list of names. Test both fresh
and populated targets with legacy bytes. Lists and dataclass fields share unescaped
delimited text. Preserve the separator rules for existing payloads.

Tests are split by option type and feature, with common parser/protobuf fixtures in
`tests/config/conftest.py`. For a change to an option, verify defaults, required/invalid
values, string/INI round trips, and protobuf round trips where applicable. Directory behavior
varies by platform and environment, so keep tests isolated from the host's real directories.
