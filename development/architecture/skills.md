# Embedded agent skills

`firebird.base.skills` is standard-library-only. Its public API is `SkillInfo`,
`iter_skills()`, `get_skill()` and `install_skill()`. The module is executable
through `python -m firebird.base.skills` and reuses the same discovery and copy
implementation for the CLI.

Discovery scans `importlib.metadata` entry points in `firebird.base.skills`.
The entry name identifies a skill and the value identifies an importable
package, using standard entry-point semantics without callable suffixes or
extras. Sorted immutable metadata is returned without provider imports.
Duplicate registrations are errors. Only installation imports the selected
provider and accesses `importlib.resources.files(package)`.

Canonical resources live in `<package>/.agents/skills/<name>/` with required
`SKILL.md`. The metadata name is qualified through package tests and the skill
installer does not interpret YAML. Hatch wheel and source packages retain the
hidden tree. The old standalone ZIP route was superseded by I3.

First-party canonical `SKILL.md` files use the optional Agent Skills
`metadata.provider` and `metadata.provider-version` fields. The former names the
distribution from `[project].name`, while the latter is its exact version from
the existing Hatch source (`__about__.py`). All registered skills share that
distribution version. Skill name and importable provider package continue to
identify the canonical resource directory. The convention is compatible with
Library Skills and is recommended for other providers. Runtime discovery and
installation accept skills without these fields and copy the metadata unchanged.
Matching versions establish release alignment without guaranteeing identical
development worktrees. The [release procedure](../README.md#embedded-skill-release-preparation)
requires each registered canonical provider-version field to match resolved
Hatch metadata after authorized version changes and before the normal build. Keep the
accepted packaging and installation evidence while the mechanism is unchanged.
Repeat detailed qualification when packaging, layout or installation contracts change.

Installation validates the skill and destination, copies to a temporary directory
beside the destination, then publishes the new directory. For ordinary filesystem
resources on POSIX, the copy preserves the source's executable permission bits.
Generic `Traversable` resources without filesystem permission metadata retain
normal destination file permissions. Other metadata follows ordinary file creation.
A replacement first moves the existing directory to a private backup, restores it
if publication fails, and retains the backup for manual recovery if restoration fails. The
caller must serialize installations to a particular destination. Symlinks at the
skill destination and source overlap are rejected. The CLI preflights all targets
for `--all`, then uses the public installer; it does not implement a whole-stack
transaction. Ordinary filesystem failures are propagated and shown by the CLI.

Regression tests are in `tests/test_skills.py`. Use temporary providers and
consumers for package qualification and verify wheel, sdist and editable
resources. See [published API](../../docs/docs/skills.md) and Target 001 I3.
