# buffer - Memory buffer manager

## Overview

::: firebird.base.buffer
    options:
        members: false

`MemoryBuffer` starts with a capacity and a position of zero. Writes advance `pos`;
set it back to zero before reading the data you wrote. Number reads and writes use
the selected byte order:

```python
from firebird.base.buffer import MemoryBuffer
from firebird.base.types import ByteOrder

buffer = MemoryBuffer(4, byteorder=ByteOrder.BIG)
buffer.write_short(0x1234)
buffer.write(b"OK")
assert buffer.pos == 4
assert bytes(buffer.get_raw()) == b"\x12\x34OK"

buffer.pos = 0
assert buffer.read_short() == 0x1234
assert bytes(buffer.read(2)) == b"OK"
assert buffer.pos == 4
```

### Storage and copies

`get_raw()` exposes the full capacity, including any unwritten space.

| Factory | `get_raw()` | `read()` and `read_bytes()` |
| --- | --- | --- |
| `BytesBufferFactory` (default) | Live `bytearray` | `bytearray` copy |
| `CTypesBufferFactory` | Immutable `bytes` snapshot | `bytes` copy |

With the default factory, changes to the returned array affect the buffer and
vice versa. Use `bytes(buffer.get_raw())` for a snapshot with either factory.
Resizing replaces the underlying storage, including when a write grows the
buffer. Reacquire `buffer.raw` or the live array after resizing. Old references
still point to the previous allocation.

### String lengths and end of data

Pascal strings use a one-byte length prefix. Sized strings use two bytes in
the buffer's byte order. Both lengths count encoded bytes, so UTF-8 `"é"`
has length two in either format.

`read_string()` consumes a terminating NUL if present. If none is found, it
decodes the remaining bytes and leaves `pos` at `buffer_size + 1`. At or past
capacity, `read()` returns an empty slice without moving `pos`. An explicit
nonnegative size still requires the entire range to fit or raises `BufferError`.
An optional EOF marker affects `is_eof()` and does not limit raw reads.

## MemoryBuffer

::: firebird.base.buffer.MemoryBuffer

## Buffer factories

::: firebird.base.buffer.BufferFactory

::: firebird.base.buffer.BytesBufferFactory

::: firebird.base.buffer.CTypesBufferFactory

## Functions

::: firebird.base.buffer.safe_ord
