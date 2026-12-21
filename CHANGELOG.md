# Change Log
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/)
and this project adheres to [Semantic Versioning](http://semver.org/).

## [2.1.0] - Unreleased

### Added

- Embedded agent skills in the Python wheel and source distribution, with updated
  application guidance and matching provider-version metadata. The new
  `firebird.base.skills` API provides discovery, inspection and installation of
  skills registered by installed Python packages. The
  `python -m firebird.base.skills` command supports listing, showing and installing
  skills without additional runtime dependencies. The layout remains compatible
  with Library Skills. Install the supplied skill with
  `python -m firebird.base.skills install firebird-base .agents/skills`.

### Changed

- Raised the Google protobuf dependency from `protobuf~=5.29` to `protobuf~=7.37`.
  Applications with their own protobuf constraints must allow a version from 7.37
  up to, but excluding, 8. Python 3.11 remains supported. The configuration schema
  and existing generated bindings are unchanged. Applications using Google protobuf
  APIs directly should also review the 7.x API changes, including removal of
  `FieldDescriptor.label` and rejection of booleans assigned to integer or enum fields.
- The packaged skill supersedes the standalone skill ZIP. Install the skill from
  the target Python environment and use `--replace` to refresh existing physical
  copies after upgrading. Back up custom edits before replacement. Existing
  symbolic links must be removed explicitly before native installation at that
  destination.
- Configuration documentation explains hierarchy and section ownership, template
  generation, effective values and application-controlled persistence. Neither
  `get_config()` (including `plain=True`) nor protobuf snapshots filter secrets.
  Templates can contain commented defaults derived from the environment, and
  executable options require trusted input.
- Clarified the existing unescaped delimited format for list and dataclass values
  in INI and protobuf. Choose a safe explicit separator when item text contains
  the default separator, and use the same format at both ends.
- Clarified `Registry` value iteration and mapping-view limitations, callback
  ordering and lifetimes, and buffer framing, cursor and storage contracts.
  Documented trust requirements for Python expressions, trace templates and
  protobuf entry-point discovery.

### Fixed

- `DataList` keeps frozen keyed lookup consistent after sorting and reversing,
  even after a partially failed sort. Construction validates item types, slice
  assignment preserves iterator inputs, and self-extension duplicates the original
  items once. Inherited mutations such as `pop()`, `+=` and `*=` respect freezing and
  applicable type checks. Duplicate-key lookup retains first-match behavior in
  mutable lists and last-match behavior in frozen lists, in current list order.
- `Config` validates directly embedded sections as well as option-owned sections
  and resets them through their respective owners. Named optional sections still
  validate required values. Unnamed optional sections and unnamed section-reference
  targets are omitted from INI templates, while unnamed required direct sections
  and unnamed section-list items are rejected.
- Corrected multiline INI string, Python code and callable round trips to preserve
  content indentation and marked continuation lines within the usual
  `ConfigParser` whitespace rules. Environment interpolation inserts literal
  environment values, preserving characters such as dollar signs.
- Configuration snapshots distinguish absent list options from explicit empty
  lists. Loading an empty list replaces the existing list, including section
  lists, while absent options preserve existing values. Blank INI input continues
  to leave lists unchanged. Single-type `ListOption` declarations also resolve
  their converter consistently.
- `FlagOption` recognizes named zero members by default, and flag string conversion
  handles pipe-separated member names. MIME parameters retain equals signs within
  their values. Boolean-valued integer and flag options retain their existing
  integer serialization under protobuf 7, and flag validation avoids deprecated
  boolean inversion.
- Converter lookup compares registered names literally and resolves inherited
  converters using the actual target class. Simple class names take precedence
  when explicitly registered, and fully qualified names can resolve classes that
  use inherited converters.
- Existing trace wrappers respond to current manager flags on each call.
  Class and method settings retain their local overrides, and configuration
  validates references before applying pending settings. Descendant selection
  includes classes registered during import, callbacks receive the effective
  logging agent, and deferred `None` return annotations omit result logging.
- Signals and eventsockets isolate equal but distinct owners and receivers,
  preserve separate methods on one receiver and handle callback removal,
  reconnection and collection during delivery. Signature checks respect parameter
  order, kinds, default values and types, annotations and variadic bindings.
  `PyCallableOption` also validates ordered signatures and supports matching
  deferred and evaluated annotations. Previously accepted incompatible
  signatures can now be rejected.
- `HookManager` distinguishes instances by identity, including named and unhashable
  sources. Registry keys retain their assigned source ownership, removing the last
  callback releases its hook, and registration and removal preserve the intended
  callback order and lifetimes.
- Logging domain mappings accept one-shot iterables and stay consistent when
  agents move or mappings are removed, including empty domain names. Agent aliases
  resolve once and consistently determine the logger and record context.
- `MemoryBuffer.read()` preserves the cursor when reading the remainder at or
  beyond capacity. Documented that Pascal and sized string prefixes count encoded
  bytes, and that raw bytearray access is live while ctypes raw access returns
  a snapshot. Existing framing remains unchanged.
- Protobuf registration includes nested messages and enums from generated and
  dynamic descriptors, excludes synthetic map entries, and retains the first
  registration of each fully qualified name across descriptor pools. The
  configuration binding and stub can be regenerated from the repository schema
  with protoc 25.1 while preserving the descriptor filename.
- Singleton instances are cached by class identity, avoiding collisions between
  distinct classes with the same name. The macOS directory scheme uses `TMPDIR`
  or `/tmp` without creating temporary files merely to select a path.

## [2.0.4] - 2026-10-23

### Added

- Support for hooks registered with `ANY` as the source, including a specific event or `ANY`
  event, with regression tests for callback delivery and removal.
- Generated `llms.txt` for the published documentation.
- Hatch scripts for regenerating the configuration and test protobuf bindings.
- `AGENTS.md` and per-module development guides.
- A modular coding-agent skill for using `firebird-base`.
- A development roadmap.
- A Hatch command to package the agent skill as a ZIP archive.

### Changed

- Migrated the documentation from Sphinx and reStructuredText to Zensical and Markdown,
  including the Read the Docs and docset build workflows.
- Linked the published changelog to this file and expanded the configuration, collections,
  buffer, logging, trace, and protobuf documentation.
- Updated the protobuf tests and regenerated the test protobuf binding.
- Added Python 3.14 and 3.15 package classifiers and Python 3.15 to the Hatch test matrix.
- Added light and dark themes to the published documentation.

### Fixed

- Corrected the public protobuf descriptor registration name to `register_descriptor()`;
  the previous `register_decriptor()` spelling remains as a deprecated alias until 3.0.
- Corrected configuration, trace, and signal documentation examples.
- Corrected attribute and signature rendering in the generated API reference.

## [2.0.3] - 2026-04-17

### Fixed

- Problem with `entry_points` in `protobuf` module under Python 3.14

## [2.0.2] - 2025-06-02

### Fixed

- "quick fingers" issue with `_decompose` fix.

## [2.0.1] - 2025-06-02

### Fixed

- Issue with trace configuration.
- Issues with `_decompose`.
- Signature match in `eventsocket`.

## [2.0.0] - 2025-04-30

### Added

- `firebird.base.buffer.MemoryBuffer.get_raw` method.
- `get_raw` method to `BufferFactory`, `BytesBufferFactory` and `CTypesBufferFactory`.
- `__repr__` method for `PyCode` and `PyCallable` that will limit output to 50 characters.
- Optional `encoding` parameter for `ZMQAddress` constructor.

### Changed

- Tests changed from `unittest` to `pytest`, 96% code coverage.
- Minimal Python version raised to 3.11.
- The `firebird.base.logging` module was completelly reworked.
- Function `firebird.base.types.Conjunctive` renamed to `conjunctive`.
- `firebird.base.collections.DataList.__init__` parameter `frozen` is now keyword-only.
- `firebird.base.collections.DataList.extract` parameter `copy` is now keyword-only.
- `firebird.base.collections.DataList.sort` parameter `reverse` is now keyword-only.
- `firebird.base.collections.DataList.split` parameter `frozen` is now keyword-only.
- `firebird.base.collections.Registry.popitem` parameter `last` is now keyword-only.
- `firebird.base.collections.BaseObjectCollection.contains` parameter `expr` now does not have default value.
- Deprecated `firebird.base.config.create_config` function was removed.
- `firebird.base.config.DirectoryScheme` parameter `force_home` is now keyword only.
- `firebird.base.config.Option` parameters `required` and `default` are now keyword only.
- Parameter `context` was removed from `firebird.base.trace.traced` decorator.
- Option `context` was removed from `firebird.base.trace.BaseTraceConfig`.
- Log function return value as `repr` rather than `str`.
- Sentinel objects completely reworked. Individual sentinels are now classes derived from `Sentinel`.

### Fixed

- Broken `firebird.base.types.Distinct` support for dataclasses and hash function.
- Raise `BufferError` istead `IOError` in `firebird.base.buffer.MemoryBuffer` methods `resize`,
  `read` and `read_number`
- Problem with `firebird.base.collections.Registry.pop` that did not raised `KeyError` when
  `default` was not specified.
- Bug in `firebird.base.collections.Registry.popitem` with `last` = True.
- Problem with name handling in `firebird.base.config.ConfigOption.clear` and `set_value`.
- Problem with `firebird.base.config.WindowsDirectoryScheme` and `firebird.base.config.MacOSDirectoryScheme` constructors.
- Problem with `firebird.base.config.ListOption.item_types` value.
- Problem with internal `.Convertor` initialization in `firebird.base.config.ListOption`.
- Use copy of `default` list stead direct use in `firebird.base.config.ListOption`.
- `firebird.base.config.ListOption.get_formatted` and `firebird.base.config.ListOption.get_as_str`
  should return typed values for multitype lists.
- `firebird.base.config.ConfigOption.validate` should validate the `Config` as well if defined.
- `firebird.base.config.ConfigListOption.validate` should report error for empty list when `required`.
- Problem with conversion of flags from string in `firebird.base.strconv`.

## [1.8.0] - 2024-05-03

### Added

- New `EnvExtendedInterpolation` class in `cnfig` module that extends `configparser.ExtendedInterpolation`
  with special handling for "env" section that returns value of specified environment
  variable, or empty string if such variable is not defined.

## [1.7.2] - 2024-02-20

### Fixed

- `Error.getattr()` should not mask the absence of `__notes__` attribute.

## [1.7.1] - 2023-10-08

### Fixed

- Log record values `module` and `filename` were not assigned properly under Python 3.11
- Failed tests due to subtle changes in Python 3.11

### Changed

- Downgrade dependency to protobuf>=4.23.4

## [1.7.0] - 2023-10-03

### Changed

- Update dependency to protobuf >=4.24.3
- Build system changed from setuptools to hatch
- Package version is now defined in firebird.base.__about__.py (__version__)

### Added

- .pyi file for config protobuf

## [1.6.1] - 2023-03-03

### Fixed

- Bug with Config.get_config() and `plain` bool argument.

### Changed

- firebird.base.config.StrOption now supports preservation of significant leading whitespace
  for multiline values (like PyCodeOption).

## [1.6.0] - 2023-02-15

### Fixed

- Bug in TraceManager.load_config().

### Changed

- Registration of already registered protobuf objects is now ignored instead
  raising exception.
- Module firebird.base.config:

  - Config.get_config() and Option.get_config() now provides  `plain` bool argument to
    return configuration text without comments. Deafult is False.
  - create_config is now deprecated, will be removed in version 2.0.

## [1.5.0] - 2022-11-14

### Changed

- Move away from setup.cfg to pyproject.toml, new source tree layout.

## [1.4.3] - 2022-10-27

### Added

- Added internal functions firebird.base.types._decompose and firebird.base.types._power_of_two
  from stdlib enum module, because they were removed in Python 3.11.

### Changed

- Module firebird.base.protobuf now uses importlib.metadata.entry_points <entry-points>
  instead pkg_resources.iter_entry_points.
- Improved documentation.

## [1.4.2] - 2022-10-05

### Fixed

- Signature in firebird.base.config.IntOption.clear().
- Signature in firebird.base.trace.TraceManager.add_trace(). Keyword argument `decorator`
  (with default) could not be used with args/kwargs, so it was removed. New
  firebird.base.trace.TraceManager.decorator attribute was added to
  firebird.base.trace.TraceManager that could be used to change trace decorator used
  for intrumentation.

### Changed

- Optimizations.
- Cleanup of pylint warnings.
- Updated documentation.

## [1.4.1] - 2022-09-28

### Added

- Documentation is now also provided as Dash / Zeal docset, downloadable from releases
  at github.

### Fixed

- Uregistered bug in trace.TraceConfig - redundant `flags` definition.

## [1.4.0] - 2022-06-13

### Changed

- Upgrade to protobuf 4.21.1. As this upgrade has consequences, please read
  https://developers.google.com/protocol-buffers/docs/news/2022-05-06#python-updates

## [1.3.1] - 2022-01-11

### Added

* `~firebird.base.buffer` module:

- Added firebird.base.buffer.MemoryBuffer.write_sized_string() for symetry with read_sized_string().
- Now firebird.base.buffer.MemoryBuffer string functions has also `errors` parameter in
  addition to `encoding`.

### Changed

- Direct assignment to firebird.base.config.Config option raises a `ValueError` exception
  with message "Cannot assign values to option itself, use `option.value` instead".

## [1.3.0] - 2021-06-03

### Added

- firebird.base.config.Config has new constructor keyword-only argument `description`.

### Fixed

- Uregistered bug in config.ListOption - value and default was the same instance

### Changed

- Layout produced by firebird.base.config.get_config() was changed.

## [1.2.0] - 2021-03-04

### Added

- New function firebird.base.protobuf.get_message_factory.
- Module firebird.base.trace: Added: `apply_to_descendants` boolean configuration option to
  apply configuration also to all registered descendant classes. The default value is `True`.

### Fixed

- Bug in firebird.base.signal.eventsocket signature handling.

### Changed

- Build scheme changed to `PEP 517`.
- Various changes to documentation and type hint adjustments.
- firebird.base.config module:

  - **BREAKING CHANGE**: ApplicationDirectoryScheme was replaced by
    DirectoryScheme class, and get_directory_scheme() has changed signature.
  - Directory scheme was reworked and now also supports concept of HOME directory.
  - New MacOS directory scheme support. As I don't have access to MacOS, this support
    should be considered EXPERIMENTAL. Any feedback about it's correctness is welcome.
  - Added: New Config constructor keyword-only `bool` argument `optional` and
    associated Config.optional read-only property.
  - Added: Config.has_value() function.
  - New class: PathOption for Configuration options with `pathlib.Path` value.

## [1.1.0] - 2020-11-30

### Added

- New module: signal - Callback system based on Signals and Slots, and "Delphi events"
- New class: firebird.base.config.ApplicationDirectoryScheme
- Introduced firebird.base.config.PROTO_CONFIG constant with fully qualified name for
  ConfigProto protobuf.
- Module firebird.base.protobuf: Added direct support for key well-known data types
  `Empty`, `Any`, `Duration`, `Timestamp`, `Struct`, `Value`, `ListValue` and `FieldMask`.
  They are automatically registered. New constants 'PROTO_<type>' with fully qualified names.
- firebird.base.protobuf.create_message()` has new optional `serialized` argument with
  `bytes` that should be parsed into newly created message instance.
- New functions firebird.base.protobuf.struct2dict() and firebird.base.protobuf.dict2struct()
- Modules firebird.base.trace: Added support for trace configuration based on firebird.base.config,
  using new classes BaseTraceConfig, TracedMethodConfig, TracedClassConfig and TraceConfig.
- New methods in firebird.base.trace.TraceManager:

  - load_config() to update trace from configuration.
  - set_flag() and clear_flag().
- New function firebird.base.types.load().

### Changed

- firebird.base.types.load() function now supports `object_name[.object_name...]`
  specifications instead single `object_name`.
- firebird.base.config.Config.load_config(): raises error when section is missing,
  better error handling when exception is raised while loading options
- firebird.base.config.PyCallableOption signature argument could be inspect.Signature
  or Callable
- Optional argument `to_default` in `~firebird.base.config.Option.clear()` is now keyword-only.
- firebird.base.logging.get_logging_id() uses __qualname__ instead __name__
- firebird.base.trace.TraceFlag value `DISABLED` was renamed to `NONE`.
- firebird.base.types.MIME now handles access to properties more efficiently and faster.
- Changes in documentation.

## [1.0.0] - 2020-10-13

### Added

- Documentation: new examples for trace, logging and hooks
- Documentation: adjustments to css

### Changed

- DataList is now generic class.
- DataList.extract() has new 'copy' argument.

## [0.6.1] - 2020-09-15

- Promoted to stable
- More documentation

## [0.6.0] - 2020-06-30

### Added

- New module: firebird.base.strconv - Data conversion from/to string
- New module: firebird.base.trace - Trace/audit for class instances

### Changed

- Changed module: firebird.base.types, New classes: MIME - MIME type specification,
  PyExpr - Source code for Python expression, PyCode - Python source code and PyCallable -
  Source code for Python callable. Removed function: str2bool
- Reworked module: firebird.base.config - Classes for configuration definitions
  with new classes: ConfigOption - Configuration option with Config value,
  ConfigListOption - Configuration option with list of Config values, and
  DataclassOption - Configuration option with a dataclass value.
- Changed module: firebird.base.logging - Trace/audit functionality removed (into new
  module firebird.base.trace)

## [0.5.0] - 2020-05-28

Initial release.

