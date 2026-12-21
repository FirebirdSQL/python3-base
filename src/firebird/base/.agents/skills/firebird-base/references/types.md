# Model missing values, errors and identity

[Published guide and API](https://firebird-base.readthedocs.io/types/index.md)

Use `UNDEFINED` for an omitted argument, `NOT_FOUND` for a failed lookup
and `DEFAULT` to request a default. Test identity with `is`. Truth tests
would also match legitimate values like zero or an empty string.

```python
from firebird.base.types import Error, UNDEFINED

class InvalidPatch(Error):
    pass

def rename(record, *, label=UNDEFINED):
    if label is UNDEFINED:
        return
    if label is not None and not isinstance(label, str):
        raise InvalidPatch("Expected text or null", field="label")
    record["label"] = label

row = {"label": "draft"}
rename(row)
assert row["label"] == "draft"
rename(row, label=None)
assert row["label"] is None
```

Catch `InvalidPatch` and read `exc.field` to highlight the input without
parsing the message. Define a domain-specific `Sentinel("INHERIT")` once
at module scope if no predefined value fits.

## Decide what should be shared

- For logical equality across separately constructed records, implement
  `Distinct.get_key()` with a stable hashable key. Preserve its equality and
  hashing when using dataclasses. See the [registry example](collections.md).
- To reuse a live instance by constructor arguments, subclass `CachedDistinct`.
  Make `extract_key()` agree with `get_key()`. The cache uses weak references,
  so it cannot serve as persistent storage.
- For one strongly retained coordinator per class, subclass `Singleton`.
  Coordinate concurrent first construction and keep request state elsewhere.

Use `MIME` for fields such as `mime_type` and `params`, and `ZMQAddress`
to inspect transport and domain. Reconstruct the type after string operations
that return plain `str`. Use [conversion](strconv.md) at text boundaries.

For a configurable plugin factory, `load("myapp.plugins:Factory")` imports
and resolves the object. Allow only trusted targets. `PyExpr` and `PyCode`
compile Python for later use. `PyCallable` executes source during construction.
