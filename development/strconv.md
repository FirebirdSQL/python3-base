# `firebird.base.strconv`

Source: `src/firebird/base/strconv.py`. Tests: `tests/test_strconv.py`.

The module provides symmetric conversion between Python values and strings. A `Convertor`
is keyed by type; `register_convertor()`, `register_class()`, and `update_convertor()` manage
the registry. `convert_to_str()` and `convert_from_str()` are the main operations; `has_convertor()`
and `get_convertor()` expose registration state. Resolution considers type inheritance, so
built-ins include separate registrations for `IntEnum`, `Flag` and `IntFlag` in addition to
`Enum` and `int`. Both flag types accept pipe-separated member names.

Built-in convertors are registered during module import for scalar, decimal, UUID, MIME,
ZMQ address, boolean, and enum types. `config.ListOption` and `config.DataclassOption` depend
on this registry for nested values. When adding a supported type, test both directions,
invalid input, and interaction with the configuration options that consume it. Registry
changes affect process-wide behavior.

Name lookup compares strings directly in registration order. A registered simple
class name takes precedence over convertor names. Qualified names first match
registered convertors, then explicitly registered classes. Resolve the target
class and its convertor together so inherited convertors receive the actual
target class. Tests that register classes or modify convertors should isolate both
registries, including mutable convertor entries.
