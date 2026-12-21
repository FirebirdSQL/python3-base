# protobuf - Registry for Google Protocol Buffer messages and enums

## Overview

::: firebird.base.protobuf
    options:
        members: false

Pass a generated module's `DESCRIPTOR` or a file descriptor from a dynamic
descriptor pool to `register_descriptor()`. Use fully qualified names for nested
types, for example `package.Outer.Inner`. Register imported files separately.
If several files or pools define the same name, the first registered class or
enum remains in use.

Synthetic map entries such as `firebird.base.ConfigProto.OptionsEntry` are
implementation details. Access a map through its containing message, for example
`config.options["name"]`. The registry omits the synthetic entry type.

## Constants

::: firebird.base.protobuf.PROTO_EMPTY

::: firebird.base.protobuf.PROTO_ANY

::: firebird.base.protobuf.PROTO_DURATION

::: firebird.base.protobuf.PROTO_TIMESTAMP

::: firebird.base.protobuf.PROTO_STRUCT

::: firebird.base.protobuf.PROTO_VALUE

::: firebird.base.protobuf.PROTO_LISTVALUE

::: firebird.base.protobuf.PROTO_FIELDMASK

## Functions

::: firebird.base.protobuf.register_descriptor

The former name `register_decriptor()` remains available as a deprecated alias until version 3.0.

::: firebird.base.protobuf.load_registered

Entry point discovery loads Python objects from installed packages, which can run
module initialization code. Select entry point groups and installed providers
from sources you trust.

::: firebird.base.protobuf.is_msg_registered

::: firebird.base.protobuf.is_enum_registered

::: firebird.base.protobuf.get_enum_type

::: firebird.base.protobuf.get_enum_value_name

::: firebird.base.protobuf.create_message

::: firebird.base.protobuf.get_message_factory

::: firebird.base.protobuf.get_enum_field_type

::: firebird.base.protobuf.struct2dict

::: firebird.base.protobuf.dict2struct

## Data classes

::: firebird.base.protobuf.ProtoMessageType

::: firebird.base.protobuf.ProtoEnumType
