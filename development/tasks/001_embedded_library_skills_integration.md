# 001 — Embedded Library Skills Integration

- **Status:** Accepted
- **Backlog target:** 001
- **Baseline:** cacd0e360fdfa8879dfe4f71e826443cc54cca3a
- **Owner decision:** 2.1.0 integration design approved; I1, I2 and I3 accepted.
  Target 001 accepted for the planned 2.1.0 release, subject to separate release authorization.

## Scope

Distribute the existing `firebird-base` agent skill alongside the Python library,
with Library Skills discovery and standalone ZIP distribution (I1). Review and
modernize application guidance (I2), then add general-purpose embedded skill
discovery and installation and supersede standalone ZIP distribution (I3).

## Baseline and contracts

At the baseline, the skill lives in `skills/firebird-base/`, and
`scripts/build_skill.py` creates a versioned standalone ZIP. Neither Python
distribution intentionally embeds the skill. The published documentation and
repository README describe manual installation.

Follow [Library Skills creation](https://library-skills.io/create/) and
[installation](https://library-skills.io/use/) guidance and the existing
`dev-workflow` package implementation at revision
`577a18dbba013b9f4903a2f0af170d69de8b1e72`.

## I1 — Embedded skill distribution and installation infrastructure

- **Status:** Accepted

Move the complete skill to `src/firebird/base/.agents/skills/firebird-base/`
as its sole canonical source. Preserve its name, contents and relative resources.
Include it in wheels and source distributions. Retain the ZIP containing a
top-level `firebird-base/` directory, generated from the same source.

Update the existing ZIP builder and Hatch command. Place the builder under
`tools/` so the existing development and tools synchronization domains cover
both relocated resources and tooling. Include the builder in the sdist so the
standalone ZIP can also be generated from that source distribution. Document
Library Skills installation, copy installation, direct source links for
developers, ZIP installation and migration of existing manual installations.

Preserve Python 3.11 support, all runtime dependencies, entry points and application
code. Qualify against temporary consumer projects only. Existing Owner-global
skills and downstream repositories are outside the scope.

### I1 acceptance criteria

- [x] Wheel and sdist include every file in the canonical skill, including the hidden package directory and supporting resources.
- [x] A wheel built from the sdist preserves the same skill.
- [x] With the candidate wheel installed as a declared dependency in a clean uv consumer, `uvx library-skills scan --json` discovers `firebird-base`.
- [x] `uvx library-skills install --skill firebird-base --yes` creates a working project-local skill link.
- [x] Copy-based installation works as an alternative to links.
- [x] The standalone ZIP contains equivalent skill content.
- [x] Relative references resolve in the source, distributions and installed forms.
- [x] There is one canonical skill directory, with existing content preserved except necessary path corrections.
- [x] Complete Hatch Python 3.11–3.15 regression matrix passes.
- [x] Documentation build and Git checks pass.
- [x] Synchronization coverage and migration of prior paths are documented.

The Owner accepted I1 on 2026-12-21 after independent review of the baseline
plus changed-path manifest `536f0dd546a7653df62d226fce8805c37bf2556055d3edeabf3b6d99d0f6a1eb`.
All 11 files matched across archives and local installations (Library Skills
0.0.22, Python 3.11). The candidate used existing 2.0.4 metadata. This decision
covers distribution and installation only.

## I2 — Critical review and modernization of skill content

- **Status:** Accepted

Review all ten module references and the entry point against the published
guides in `docs/docs/`. Verify ambiguous contracts against the current library.
Preserve the accepted I1 distribution infrastructure and keep runtime code,
dependencies, public APIs and downstream checkouts unchanged.

### I2 acceptance criteria

- [x] The entry point helps Python application agents recognize tasks, select facilities and load only relevant references.
- [x] Guidance covers all ten modules with practical patterns, combinations, important constraints, security considerations and published documentation links.
- [x] Examples run against the current public API and demonstrate the intended outcomes.
- [x] Metadata, references, archive contents, discovery and both installation modes pass the I1 checks above.
- [x] The complete Python 3.11–3.15 Hatch matrix, documentation build and Git checks pass.

The Owner accepted I2 on 2026-12-21 following independent review and two
documentation corrections concerning required `ConfigListOption` values and
class subscriptions through `hook_manager.add_hook()`. The I2 skill diff against
I1 commit `7edc8acd22904801b10f06216fe9e66fa1506fe0` has SHA-256
`ffa520b581f11e078a5efc87fab20ba4f430bc9572454e487c48aaf4c8c1416d`
(`git diff --binary HEAD -- src/firebird/base/.agents/skills/firebird-base`
before the I2 commit). All examples and both corrected contracts passed on
Python 3.11–3.15. The Hatch matrix passed with 630 tests and five skips per
interpreter. All 11 skill files matched across archives and local installations
(Library Skills 0.0.22, Python 3.11, existing 2.0.4 package metadata).
The five Ruff findings reproduced against I1 remain outside this increment.

## I3 — Embedded Skill Discovery and Installation API

- **Status:** Accepted
- **Baseline:** `993e58e50ef3925774be85884365d40af1e1eedd`

Implement general-purpose embedded skill discovery and installation via
`firebird.base.skills` and `python -m firebird.base.skills`, independent of the
environment manager. Register skills through `firebird.base.skills` entry points
whose names identify skills and values identify importable packages. Canonical
resources are `<package>/.agents/skills/<name>/SKILL.md` and supporting files.
The entry point, directory and metadata names agree. Preserve wheel/sdist
inclusion and Library Skills layout. Qualify metadata in tests without adding a
runtime YAML parser or other runtime dependencies.

The immutable `SkillInfo` dataclass provides `name`, `package`, `distribution`
and `version`. `iter_skills()` yields a sorted registry without importing
providers; `get_skill(name)` retrieves metadata. Invalid or duplicate
registrations raise `ValueError` and unknown names raise `KeyError`.
`install_skill(name, destination, *, replace=False)` uses `importlib.resources`
to copy the selected package's entire skill tree into the named parent and
returns the absolute installed `Path`. Names are lowercase ASCII letter/digit
components separated by single hyphens, at most 64 characters, excluding reserved
Windows device names. Filesystem-backed resources on POSIX retain their executable
permission bits. Generic resources without permission metadata use normal
destination file permissions. Installation rejects unsafe paths, existing targets
unless replacing a real directory, symlinks including dangling links, and overlap with
the canonical source. Prepare replacement before moving an existing directory and
restore it on failed publication; preserve recovery data if restoration fails.
Serialize concurrent installations to the same target. CLI commands `list`,
`show NAME`, `install NAME DEST` and `install --all DEST` use the shared API;
both install forms accept `--replace`. Preflight all destinations for `--all`
without promising whole-stack atomicity. Successful commands exit 0, operational
errors exit 1 and argument errors exit 2.

The Owner-approved provider metadata extension records `metadata.provider`
(distribution name) and `metadata.provider-version` (exact distribution version)
in each first-party canonical `SKILL.md`. All skills from the distribution share
its authoritative Hatch package version. Agent activation guidance checks the
target environment for mismatches in either direction and permits refresh of a
physical copy with user authorization. If refresh is unavailable, verify relevant
installed API contracts. Matching versions establish release alignment and do
not establish identity between development worktrees. Third-party metadata is
optional at runtime, and installation copies it unchanged. The developer-only
release procedure synchronizes metadata after version changes and qualifies the
actual wheel, sdist, rebuilt wheel and a skill installed from the candidate wheel.
Missing or mismatched first-party metadata fails qualification.

I3 supersedes I1 and I2 standalone ZIP requirements prospectively. Retire the
ZIP builder, Hatch script, special packaging rules and active instructions.
Preserve the accepted I1 and I2 records and existing published releases. No
package installation, network access, symlink installation, automatic update or
uninstall, installation state, skill dependency resolution, agent destination
discovery or downstream changes are included.

### I3 acceptance criteria

- [x] Standard-library API discovers current-environment registrations deterministically without provider imports, handles multiple skills/providers, empty discovery, malformed registrations and duplicate names.
- [x] Installation validates names, layout and destination; recursively copies complete resources including nested/hidden files and preserves filesystem executable bits on POSIX in both initial installation and replacement; creates parents, replaces entire directories only on request, protects existing files, symlinks, source and unrelated paths; stages and recovers on filesystem failure. Generic resources retain normal destination file permissions.
- [x] CLI provides the specified commands, diagnostics and exit codes, reuses the API, and preflights `--all` before copying.
- [x] The firebird-base skill is registered; wheel, sdist and rebuilt wheel contain the identical canonical resource tree; native installations are byte-identical and Library Skills discovery/link/copy remain compatible.
- [x] Isolated wheel, editable, real Hatch and uv consumers with synthetic providers demonstrate the supported discovery and installation paths without modifying downstream projects or global skills.
- [x] Standalone ZIP build tooling, packaging and active instructions are retired; published historical artifacts and accepted I1/I2 records are preserved.
- [x] Published module guide/API, navigation, README, architecture references and new skill reference cover provider registration, usage, replacement, environments, source links and Linux/Windows cmd examples. Existing skill references are preserved, and new examples execute.
- [x] Canonical skills declare the providing distribution and its exact project version using optional Agent Skills metadata. Activation guidance covers mismatches in both directions, authorized refresh and API verification fallback. Provider documentation distinguishes skill name, package, distribution and version, and runtime discovery and copying continue to support providers without this metadata.
- [x] Release preparation synchronizes all canonical provider versions from the existing package version source. Automated qualification checks registrations, metadata and byte-equivalent resource trees in the candidate wheel, sdist, rebuilt wheel and native installed copies. Deliberately stale or missing first-party version metadata fails qualification.
- [x] Focused regression tests, complete Python 3.11–3.15 Hatch matrix, documentation build, Ruff, backlog validation and Git checks are reported, with baseline limitations identified.

The Owner accepted I3 and Target 001 on 2026-12-21 following independent
review of all 20 manifest entries in the external review bundle against
baseline `5006f0a76393ac4dfbb318d92036ec300bd8fbce`. The approved binary
patch SHA-256 is
`203208c7c37298c8db0a1ae98bbdcdee788293bd365e92d636f400172f2e2905`.
The reviewer independently established the before-state hashes, successfully
applied the patch in both directions, and verified provider metadata synchronization,
stale and missing metadata rejection, provider identity validation and synthetic
wheel qualification. The previously accepted runtime implementation, including
executable-permission preservation, remains unchanged. The staged content was
verified byte-for-byte against the approved patch before the separately authorized
acceptance bookkeeping.

Final implementation verification of that source state on Linux passed all 30
focused tests and the Hatch Python 3.11–3.15 matrix (660 passed, 5 skipped per
interpreter). The release qualification matched all 12 canonical skill files in
the wheel, sdist, rebuilt wheel and installed copy using existing 2.0.4 package
metadata. The synthetic two-skill qualification, negative metadata checks,
Hatch and uv wheel/editable consumers, Library Skills 0.0.22 link/copy,
POSIX executable-bit checks, examples, documentation build, backlog and Git
checks passed. The release checker passes Ruff. The five previously documented
library Ruff findings remain outside the approved scope. Native Windows and macOS
runtime verification remains outstanding. This evidence qualifies the reviewed
implementation; publication and release-version preparation require separate authorization.

## Verification and documentation impact

For I3 compare manifests and bytes across direct wheel, sdist, wheel built from
sdist and installed physical copies. Verify Library Skills compatibility and
native discovery/install in isolated consumers. Record the selected tool
versions and actual operating systems qualified. The I1 and I2 verification
records above describe the accepted historical ZIP distribution.

I1, I2 and I3 are accepted. Target 001 remains active in the backlog until
actual release. Release requires a separate decision. Keep packaging and consumer
qualification in disposable directories and follow the authorized local handoff.
