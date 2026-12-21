# SPDX-FileCopyrightText: 2020-present The Firebird Projects <www.firebirdsql.org>
#
# SPDX-License-Identifier: MIT
#
# PROGRAM/MODULE: firebird-base
# FILE:           tests/test_protobuf.py
# DESCRIPTION:    Tests for firebird.base.protobuf
# CREATED:        21.5.2020
#
# The contents of this file are subject to the MIT License
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# Copyright (c) 2020 Firebird Project (www.firebirdsql.org)
# All Rights Reserved.
#
# Contributor(s): Pavel Císař (original code)
#                 ______________________________________

from __future__ import annotations

from enum import IntEnum

import pytest
from google.protobuf import descriptor_pb2, descriptor_pool, struct_pb2

from firebird.base import config_pb2, protobuf
from firebird.base.protobuf import (
    ProtoEnumType,
    create_message,
    get_enum_field_type,
    get_enum_type,
    get_enum_value_name,
    get_message_factory,
    is_enum_registered,
    is_msg_registered,
    register_descriptor,
)

from .base_test_pb2 import DESCRIPTOR, TestState as StateMessage

ENUM_TYPE_NAME: str = "firebird.base.TestEnum"
STATE_MSG_TYPE_NAME: str = "firebird.base.TestState"
COLLECTION_MSG_TYPE_NAME: str = "firebird.base.TestCollection"

@pytest.fixture(autouse=True)
def isolated_registries(monkeypatch):
    monkeypatch.setattr(protobuf, "_msgreg", protobuf._msgreg.copy())
    monkeypatch.setattr(protobuf, "_enumreg", protobuf._enumreg.copy())

def test_register():
    assert protobuf.register_decriptor is register_descriptor
    register_descriptor(DESCRIPTOR)
    protobuf.register_decriptor(DESCRIPTOR)
    assert is_enum_registered(ENUM_TYPE_NAME)
    assert get_message_factory(STATE_MSG_TYPE_NAME) is StateMessage
    assert is_msg_registered(COLLECTION_MSG_TYPE_NAME)

def test_generated_nested_types():
    register_descriptor(descriptor_pb2.DESCRIPTOR)
    assert get_message_factory("google.protobuf.DescriptorProto.ExtensionRange") is (
        descriptor_pb2.DescriptorProto.ExtensionRange
    )
    assert get_enum_type("google.protobuf.FieldDescriptorProto.Type").TYPE_STRING == (
        descriptor_pb2.FieldDescriptorProto.TYPE_STRING
    )

def test_dynamic_nested_types_and_pool_precedence():
    schema = descriptor_pb2.FileDescriptorProto(name="nested.proto", package="sample", syntax="proto3")
    outer = schema.message_type.add(name="Outer")
    inner = outer.nested_type.add(name="Inner")
    leaf = inner.nested_type.add(name="Leaf")
    leaf.enum_type.add(name="Status").value.add(name="READY", number=0)
    name = "sample.Outer.Inner.Leaf"
    first = descriptor_pool.DescriptorPool()
    file = first.AddSerializedFile(schema.SerializeToString())
    register_descriptor(file)
    register_descriptor(file)
    inner.nested_type.add(name="Later")
    second = descriptor_pool.DescriptorPool()
    register_descriptor(second.AddSerializedFile(schema.SerializeToString()))
    assert create_message("sample.Outer").DESCRIPTOR is first.FindMessageTypeByName("sample.Outer")
    assert create_message(name).DESCRIPTOR is first.FindMessageTypeByName(name)
    assert get_enum_type(name + ".Status").descriptor is first.FindEnumTypeByName(name + ".Status")
    later = "sample.Outer.Inner.Later"
    assert create_message(later).DESCRIPTOR is second.FindMessageTypeByName(later)

def test_config_maps_and_legacy_payload():
    register_descriptor(config_pb2.DESCRIPTOR)
    assert config_pb2.DESCRIPTOR.name == "firebird/base/config.proto"
    for entry in ("OptionsEntry", "ConfigsEntry"):
        assert not is_msg_registered("firebird.base.ConfigProto." + entry)
    payload = bytes.fromhex("0a0a0a017812051203312c32")
    msg = create_message("firebird.base.ConfigProto", payload)
    assert type(msg) is config_pb2.ConfigProto
    assert msg.options["x"].as_string == "1,2"
    assert msg.SerializeToString() == payload

def test_well_known_types_and_empty_group():
    protobuf.load_registered("firebird.base.tests.empty")
    assert get_message_factory(protobuf.PROTO_STRUCT) is struct_pb2.Struct
    assert not is_msg_registered("google.protobuf.Struct.FieldsEntry")
    assert get_enum_type("google.protobuf.NullValue").NULL_VALUE == 0
    data = {"nested": {"value": True}}
    assert protobuf.struct2dict(protobuf.dict2struct(data)) == data

def test_enums():
    class TestEnum(IntEnum):
        UNKNOWN = 0
        READY = 1
        RUNNING = 2
        WAITING = 3
        SUSPENDED = 4
        FINISHED = 5
        ABORTED = 6
        # Aliases
        CREATED = 1
        BLOCKED = 3
        STOPPED = 4
        TERMINATED = 6

    enum_spec = [("TEST_UNKNOWN", 0),
                 ("TEST_READY", 1),
                 ("TEST_RUNNING", 2),
                 ("TEST_WAITING", 3),
                 ("TEST_SUSPENDED", 4),
                 ("TEST_FINISHED", 5),
                 ("TEST_ABORTED", 6),
                 ("TEST_CREATED", 1),
                 ("TEST_BLOCKED", 3),
                 ("TEST_STOPPED", 4),
                 ("TEST_TERMINATED", 6),
                 ]
    register_descriptor(DESCRIPTOR)
    # Value name
    assert get_enum_value_name(ENUM_TYPE_NAME, TestEnum.SUSPENDED) == f"TEST_{TestEnum.SUSPENDED.name}"
    # Errors
    with pytest.raises(KeyError) as cm:
        get_enum_value_name("BAD.TYPE", TestEnum.SUSPENDED)
    assert cm.value.args == ("Unregistered protobuf enum type 'BAD.TYPE'",)
    with pytest.raises(KeyError) as cm:
        get_enum_value_name(ENUM_TYPE_NAME, 9999)
    assert cm.value.args == (f"Enum {ENUM_TYPE_NAME} has no name defined for value 9999",)
    # Type specification
    enum: ProtoEnumType = get_enum_type(ENUM_TYPE_NAME)
    assert enum.name == ENUM_TYPE_NAME
    assert enum.get_value_name(TestEnum.SUSPENDED) ==  f"TEST_{TestEnum.SUSPENDED.name}"
    assert enum.items() == enum_spec
    assert enum.keys() == [k for k, v in enum_spec]
    assert enum.values() == [v for k, v in enum_spec]
    # attribute access to enum values
    for name, value in enum_spec:
        assert getattr(enum, name) == value
    with pytest.raises(AttributeError) as cm:
        enum.TEST_BAD_VALUE
    assert cm.value.args == (f"Enum {ENUM_TYPE_NAME} has no value with name 'TEST_BAD_VALUE'",)

def test_messages():
    register_descriptor(DESCRIPTOR)
    #
    msg = create_message(STATE_MSG_TYPE_NAME)
    assert msg is not None
    assert get_enum_field_type(msg, "test") == ENUM_TYPE_NAME
    #
    msg.name = "State.NAME"
    msg.test = 1
    # Errors
    with pytest.raises(KeyError) as cm:
        create_message("NOT_REGISTERED")
    assert cm.value.args == ("Unregistered protobuf message 'NOT_REGISTERED'",)
    with pytest.raises(KeyError) as cm:
        get_enum_field_type(msg, "BAD_FIELD")
    assert cm.value.args == ("Message does not have field 'BAD_FIELD'",)
