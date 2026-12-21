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

The Python runtime dependency is `protobuf~=7.37`. Keep the generated module importable
with the minimum runtime (7.37.0) when updating the compiler. The registry accepts installed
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

## Embedded skill release preparation

The existing Hatch version source `src/firebird/base/__about__.py` is authoritative.
After an authorized package version change, resolve the distribution name, version
and skill registrations from Hatch at the repository root.

```sh
hatch project metadata name
hatch project metadata version
hatch project metadata entry-points
```

For each entry in the `firebird.base.skills` group, locate
`src/<provider-package-path>/.agents/skills/<entry-name>/SKILL.md`, replacing dots
in the package name with path separators. The current registration resolves to
`src/firebird/base/.agents/skills/firebird-base/SKILL.md`. Check that its front
matter `name` matches the entry name and `metadata.provider` matches the distribution
name. Edit only `metadata.provider-version` to match the resolved Hatch version
exactly (as a quoted string). Leave already-current metadata intact. Missing or
mismatched metadata must be corrected before building. Review the diff and verify
all registered canonical manifests against the resolved metadata, then build.

```sh
git diff -- src/firebird/base/.agents/skills
hatch build
```

Perform detailed embedded skill packaging qualification when introducing the
mechanism or changing relevant packaging rules, resource layouts or installation
contracts. Compare the canonical tree with the distributions and qualify
installation in isolated consumers as appropriate to the change. The accepted
Target 001 I1–I3 evidence covers the established mechanism. Routine version
changes use version synchronization and the usual applicable release checks.

The module documents below describe implementation boundaries and change points. For public
API usage, consult the source docstrings and `docs/docs/<module>.md`.
See the [roadmap](roadmap.md) for planned development.
