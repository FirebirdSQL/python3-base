# `firebird.base.buffer`

Source: `src/firebird/base/buffer.py`. Tests: `tests/test_buffer.py`.

`MemoryBuffer` is a cursor over mutable raw storage. `BufferFactory` defines allocation,
clearing, and raw access. With `BytesBufferFactory`, `get_raw()` returns the live
`bytearray`. With `CTypesBufferFactory`, it returns a `bytes` snapshot of the ctypes
array. Resizing replaces storage. Both `read()` and `read_bytes()` return copies
of the same type as the factory's `get_raw()` result.

The API handles raw bytes, fixed width integers, strings, Pascal strings, and sized strings;
reads and writes advance `pos`. Writes may resize the buffer unless `max_size` forbids it.
Pascal and sized strings prefix the encoded byte count with one and two bytes,
respectively. A missing NUL leaves `read_string()` one byte past capacity. A subsequent
`read()` must return an empty slice without rewinding. Exact reads check available space.
Only `is_eof()` honors the marker. When changing encoding or
length prefixes, test both factories, both byte orders where relevant, position movement,
truncation, and size limits. `ByteOrder` and `UNLIMITED` come from `types`.
