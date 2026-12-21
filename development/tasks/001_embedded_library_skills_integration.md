# 001 — Embedded Library Skills Integration

- **Status:** In progress
- **Backlog target:** 001
- **Baseline:** cacd0e360fdfa8879dfe4f71e826443cc54cca3a
- **Owner decision:** 2.1.0 integration design approved; I1 and I2 accepted.
  I3 is planned for native skill installation and ZIP retirement; execution deferred.

## Scope

Distribute the existing `firebird-base` agent skill alongside the Python library,
with Library Skills discovery and standalone ZIP distribution. Review and modernize
its application guidance in a separate increment.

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

## I3 — Native skill installation (deferred)

The Owner intends to introduce native skill installation through
`python -m firebird.base` and retire standalone ZIP distribution in a subsequent
increment. Detailed specification and execution remain deferred.

## Verification and documentation impact

Use the repository's Hatch matrix, documentation build and Git checks. Compare
file manifests and bytes across direct wheel, sdist, wheel built from sdist, ZIP
and both consumer installations. Verify Library Skills discovery and installation
in isolated uv projects with selected tool versions recorded in the handoff.
Check relative references and preserve the applicable build and installation
instructions in README, documentation landing page and development map.

I1 and I2 are accepted. Target 001 remains open for I3.
Release requires a separate decision. Keep packaging and consumer qualification
in disposable directories and follow the authorized local handoff procedure.
