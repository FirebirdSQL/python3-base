# `firebird.base.protobuf`

Source: `src/firebird/base/protobuf.py`. Tests: `tests/test_protobuf.py`; test schema: `tests/base_test.proto`.

`ProtoMessageType` and `ProtoEnumType` wrap Google protobuf descriptors and live in process-wide
`Registry` instances keyed by fully qualified protobuf names. `create_message()`,
`get_message_factory()`, `get_enum_type()`, and enum helpers provide name-based access.
`struct2dict()` and `dict2struct()` handle `google.protobuf.Struct` conversion.

The public registration function is `register_descriptor()`. The former spelling
`register_decriptor()` remains available as a deprecated alias until version 3.0.
Resolve generated and dynamic classes with `GetMessageClass` on the supplied descriptor.
Walk declarations, including nested messages and enums, without following field references
or imports. Skip synthetic map entries. The first registration wins per fully qualified
name across pools. Continue into duplicate parents to discover new nested names.
`load_registered(group)` loads descriptor entry points, normally from `firebird.base.protobuf`.
Entry point loading imports installed Python modules and can execute their code.
Discovery assumes a trusted installed package environment and group selection.
The package's own `firebird.base.config` descriptor is registered in `pyproject.toml` through
that group. See [generation instructions](README.md#protobuf-generation).
Tests use copies of both registries to retain existing registrations, including
well-known types, and isolate additions.
