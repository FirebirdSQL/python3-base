# Resolve message types at runtime

[Published guide and API](https://firebird-base.readthedocs.io/protobuf/index.md)

Import a generated class directly when the schema is fixed. For a plugin
or envelope carrying a type name, register the allowed schemas once and
dispatch by fully qualified protobuf name. For example, discover the
library's own configuration descriptor through installed entry points.

```python
from firebird.base.protobuf import create_message, get_message_factory, load_registered

load_registered("firebird.base.protobuf")
name = "firebird.base.ConfigProto"
make_config = get_message_factory(name)
message = make_config()
message.options["queue"].as_string = "urgent"
decoded = create_message(name, message.SerializeToString())
assert decoded.options["queue"].as_string == "urgent"
```

Use the factory for repeated construction, `create_message(name)` for a
single empty message and `is_msg_registered(name)` to probe availability.
For typed application settings use the [configuration hierarchy](config.md)
to populate and restore the whole message.

- Entry points can execute Python imports. Trust the providers and select
  the group in application code. For explicit control call
  `register_descriptor(module.DESCRIPTOR)` for each file, including imports.
  Avoid the deprecated spelling `register_decriptor`.
- Nested names include their container (`package.Outer.Inner`). First
  registration wins across files and pools. Allowlist incoming names for
  the protocol even if other types are registered. Use map fields directly,
  as above, since synthetic map entries are omitted.
- For an enum field, `get_enum_field_type(message, field_name)` gives the
  name to pass to `get_enum_type(name)` for symbolic values or
  `get_enum_value_name(name, number)` for display. Use `dict2struct()`
  and `struct2dict()` for JSON-like data in `google.protobuf.Struct`.
