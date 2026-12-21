# Query records or enforce unique identity

[Published guide and API](https://firebird-base.readthedocs.io/collections/index.md)

Keep a `DataList` when ordering, sorting or duplicates matter. Use a
`Registry` when a second object with the same key should trigger a decision.
Both support the same queries. This example rejects duplicate codes at
registration and takes an ordered snapshot for reporting.

```python
from dataclasses import dataclass
from firebird.base.collections import DataList, Registry
from firebird.base.types import Distinct

@dataclass(frozen=True, eq=False)
class Route(Distinct):
    code: str
    enabled: bool

    def get_key(self):
        return self.code

routes = Registry()
routes.store(Route("local", True))
routes.store(Route("remote", False))
assert routes["local"].enabled

snapshot = DataList(routes, type_spec=Route)
active, inactive = snapshot.split(lambda route: route.enabled)
assert list(active.report(lambda route: route.code)) == ["local"]
snapshot.freeze()
assert snapshot.get("remote") is routes["remote"]
```

`eq=False` preserves key-based equality from `Distinct`. Use `store()` to
reject duplicates with `ValueError`, `update()` to allow replacement, and
`get(key, fallback)` for an optional lookup. Iterate directly for objects.
Even inherited `keys()` and `items()` can yield objects and object/object
pairs. Build a conventional mapping with `{r.get_key(): r for r in routes}`.

## Choose a query by its effect

- Use `find(predicate, default)` for the first match, `occurrence()` for a
  count and `any()` or `all()` for a condition. `filter()`, `filterfalse()`
  and `report()` yield lazily. Consume them before mutating the source.
- `split()` leaves the list intact. `extract()` removes matches by default.
  Use `copy=True` to keep them in the source.
- For ordinary records use a fixed `key_expr="item.code"`. A declared
  `Distinct` subclass supplies the key automatically. `freeze()` builds
  an index and blocks membership changes, but allows sorting and reversal.
  It does not freeze the objects. Keep keys stable and unique for lookup.

String expressions execute Python through `make_lambda()`. For external
criteria capture the input as data in a callable such as
`lambda route: route.code.startswith(prefix)`. Never splice it into source.
