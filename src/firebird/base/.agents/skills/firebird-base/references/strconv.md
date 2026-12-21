# Round-trip domain values through text

[Published guide and API](https://firebird-base.readthedocs.io/strconv/index.md)

Use `convert_to_str(value)` and `convert_from_str(cls, text)` for mixed
types. Built-ins include numbers, booleans, Decimal, UUID, enums and flags,
MIME and ZeroMQ addresses. For example `convert_from_str(bool, "no")`
parses a false value where `bool("no")` would be true.

## Extend configuration without writing an option parser

Register once before defining the consuming options. Supply a writer and a
reader taking the target class first. Reject invalid text with `ValueError`.

```python
from dataclasses import dataclass
from firebird.base.config import ListOption
from firebird.base.strconv import convert_from_str, convert_to_str, register_convertor

@dataclass(frozen=True)
class Delay:
    seconds: int

    def __post_init__(self):
        if self.seconds < 0:
            raise ValueError("Negative delay")

def parse_delay(cls, text):
    if not text.endswith("s") or not text[:-1].isdecimal():
        raise ValueError("Expected whole seconds, e.g. 5s")
    return cls(int(text[:-1]))

register_convertor(Delay, to_str=lambda d: f"{d.seconds}s", from_str=parse_delay)
delay = Delay(5)
assert convert_from_str(Delay, convert_to_str(delay)) == delay
retry = ListOption("retry", Delay, "Delays before retrying")
retry.set_as_str("1s, 5s")
assert retry.value == [Delay(1), Delay(5)]
```

Keep the encoded values within the [option format](config.md), including
its delimiter rules. Test invalid input and boundaries as well as a round
trip. For a type whose constructor already reverses `str(value)`, the
default pair `any2str` and `str2any` permits `register_convertor(MyType)`.

For a hot loop over one type, retain `get_convertor(cls)` and call its
`to_str(value)` and `from_str(cls, text)`. Class lookup follows the MRO.
An inherited reader receives the requested class. Prefer class objects
over case-sensitive names. Use `register_class(cls)` to enable inherited
lookup by name, and avoid ambiguous simple names. Probe optional support
with `has_convertor()`. Unknown types raise `TypeError` on lookup.
`update_convertor()` changes shared behavior for other callers too.
