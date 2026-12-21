# Development map

All paths and commands here are relative to the repository root. `firebird-base` is a set
of reusable Python modules, not an application with a central startup path. The package
lives in `src/firebird/base/`; `src/firebird/base/__init__.py` has no public reexports.
Import the needed submodule directly. `__about__.py` holds the version read by Hatch.

## Module relationships

| Module | Role | Main dependencies within this package |
| --- | --- | --- |
| [types](types.md) | Errors, sentinels, identity bases, validated value types | Foundation |
| [collections](collections.md) | Queryable `DataList` and keyed `Registry` | `types` |
| [strconv](strconv.md) | Registry of bidirectional string convertors | `types`, `collections` |
| [protobuf](protobuf.md) | Descriptor and enum registry | `types`, `collections`, Google protobuf |
| [config](config.md) | Typed options, nested configurations, paths, INI and protobuf exchange | `types`, `strconv`, `config_pb2` |
| [buffer](buffer.md) | Binary buffer reads and writes | `types` |
| [hooks](hooks.md) | Event/source callback registry | `types`, `collections` |
| [logging](logging.md) | Context aware standard logging adapters | Standard library logging |
| [trace](trace.md) | Trace decorators, runtime trace configuration | `types`, `collections`, `strconv`, `config`, `logging` |
| [skills](architecture/skills.md) | Embedded skill discovery and installation | Standard library metadata and resources |
| [signal](signal.md) | Signature checked signals and event sockets | Standard library inspect and weakref |

## Protobuf generation

`proto/config.proto` is the authoritative configuration schema. To reproduce the checked-in
module and stub, install Hatch and Google `protoc` 25.1 (Python generator 4.25.1) on
`PATH`, including the compiler's standard imports `google/protobuf/any.proto` and
`google/protobuf/struct.proto`. From the checkout root run

```sh
protoc --version
hatch run build-config-proto
git diff --exit-code -- src/firebird/base/config_pb2.py src/firebird/base/config_pb2.pyi
```

The compiler mapping `-Ifirebird/base=proto` preserves the virtual filename
`firebird/base/config.proto` without a sibling checkout or symlink. Both generators
are built into `protoc`. The unused `struct.proto` import warning is expected.
Keeping the import preserves the file descriptor's dependency list.

The Python runtime dependency is `protobuf~=5.29`. The registry accepts installed
descriptors through the `firebird.base.protobuf` entry point group. The separate
`hatch run build-test-proto` command generates test fixtures from `tests/base_test.proto`.

## Development workflow

- `pyproject.toml` is the source for Python support (`>=3.11,<4`), Hatch build settings,
  the test matrix (3.11 through 3.15), and Ruff rules. The wheel packages `src/firebird`;
  the sdist includes `src`.
- Use `hatch test` from the repository root for the configured matrix, or `hatch run hatch-test.py3.11:pytest tests/test_buffer.py`
  for a focused module run when that environment exists. Run `hatch fmt --check --linter src/firebird/base`
  for production code and `git diff --check` before finishing.
- Published user documentation is in `docs/docs/`, configured by `docs/zensical.toml`;
  `hatch run doc:build` builds it. Command `hatch run doc:docset` generates Dash/Zeal docset
  distribution in `dist/` directory. `development/` is for architecture, module boundaries,
  and maintenance information.
- The canonical skill is `src/firebird/base/.agents/skills/firebird-base/`. The wheel and
  sdist include it. `python -m firebird.base.skills` discovers the registered skill
  and installs a complete physical copy.
  See the [installation instructions](../README.md#agent-skill).
- Tests mirror modules under `tests/test_*.py`; `config` has one file per option or feature
  under `tests/config/`. Some modules hold global registries or managers, so tests that mutate
  them must reset their state.
- Treat `proto/config.proto` and its generated outputs as one change. Preserve protobuf
  field numbers and meanings when evolving the format. Regenerate bindings with a compatible
  protobuf compiler rather than editing generated output by hand.

## Embedded skill release qualification

The existing Hatch version source `src/firebird/base/__about__.py` is authoritative.
After any authorized package version change, synchronize every registered
canonical skill's `metadata.provider-version` and inspect the resulting source
diff before building release artifacts.

```sh
hatch run release:sync-skill-versions
hatch build
```

Qualify the exact candidate wheel and source distribution that will be released.
Substitute their actual paths in the following command.

```sh
hatch run release:qualify-skills path/to/candidate.whl path/to/candidate.tar.gz
```

The qualification command checks all first-party canonical manifests against the project metadata,
checks both distributions, rebuilds a wheel from the sdist and installs the
candidate wheel in a disposable virtual environment. It compares all registered
skill file names and bytes with the canonical source and validates installed
provider metadata. A missing or stale field fails qualification. YAML parsing is
confined to the detached release environment; the runtime installer copies the
source unchanged. This check is a release prerequisite in addition to the usual
regression, documentation and Git checks.

The module documents below describe implementation boundaries and change points. For public
API usage, consult the source docstrings and `docs/docs/<module>.md`.
See the [roadmap](roadmap.md) for planned development.
