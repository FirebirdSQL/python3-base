# Encode and parse binary frames

[Published guide and API](https://firebird-base.readthedocs.io/buffer/index.md)

Use `MemoryBuffer` when a protocol mixes numbers, byte slices and strings
at a moving cursor. Set byte order from the protocol and choose the
matching read/write pair. Here a one-byte tag precedes a UTF-8 string
with a two-byte big-endian length.

```python
from firebird.base.buffer import MemoryBuffer
from firebird.base.types import ByteOrder

out = MemoryBuffer(32, byteorder=ByteOrder.BIG, max_size=1024)
out.write_byte(1)
out.write_sized_string("é", encoding="utf-8")
frame = bytes(out.get_raw()[:out.pos])
assert frame == b"\x01\x00\x02\xc3\xa9"

incoming = MemoryBuffer(frame, byteorder=ByteOrder.BIG)
assert incoming.read_byte() == 1
assert incoming.read_sized_string(encoding="utf-8") == "é"
assert incoming.pos == len(frame)
```

- Capacity includes unwritten bytes. Save the end position before rewinding
  `pos` to zero. Parse only received bytes. Bound input length before
  allocating and use `max_size` to cap growth on writes.
- Use `write_number(value, size, signed=True)` and matching `read_number`
  for signed fields. Pascal strings count encoded bytes in one byte,
  sized strings in two. The default encoding is ASCII.
- For NUL-terminated fields require a terminator within the frame.
  Without one `read_string()` consumes the remainder and leaves `pos`
  one past capacity. An EOF marker affects `is_eof()` only. A fixed-size
  `read(n)` raises `BufferError` on truncation.
- Default `get_raw()` exposes a live bytearray. Growth can replace storage,
  so reacquire it after resizing. `CTypesBufferFactory` provides a bytes
  snapshot via `get_raw()`. Use `bytes(...)` for a portable snapshot.
