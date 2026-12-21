# `firebird.base.collections`

Source: `src/firebird/base/collections.py`. Tests: `tests/test_collections.py`.

`BaseObjectCollection` supplies `filter`, `filterfalse`, `find`, `contains`, `report`, `occurrence`,
`all`, and `any`. Predicates can be callables or string expressions. `make_lambda()` compiles
the latter using `eval`, so expressions must come from trusted input.

`DataList` extends `list` with optional element `type_spec`, a key expression, keyed `get()`,
sort, split, extract, and a frozen state. Construction checks the materialized items against
`type_spec` using `isinstance()`, like the mutation methods. Freezing prevents structural
mutations and builds a lookup map when a key expression exists. Sorting and reversing remain
available on frozen lists and rebuild that map, including after a partially failed sort.
Item keys must remain stable while indexed. For duplicate keys, `get()` returns the first
match in a mutable list and the last match in a frozen list, in current list order.
A `Distinct` element type supplies `item.get_key()` as the default key expression. Keep ordinary
list behavior, type checking, frozen behavior, and the lookup map aligned when changing
mutation or retrieval logic.

`Registry` stores `Distinct` objects by their `get_key()` values and exposes mapping style
lookup alongside collection query methods. Its iteration yields stored objects, so the
inherited Mapping views do not provide conventional key iteration or key/value pairs.
Generic Mapping consumers may assume different semantics. Other modules use it for convertors, protobuf
types, hooks, and trace metadata.
