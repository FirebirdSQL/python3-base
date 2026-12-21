# Development backlog

**Authority:** This file is the authoritative register of active development targets. Its
companion `backlog_archive.md` holds released, cancelled, and superseded targets. Both files
form one ID namespace.

## Usage and ownership

The backlog is for planned development, not issue tracking. Do not create
entries for defect correction, behavior-preserving refactoring or routine
upkeep, even if a repair is complex. Use the direct maintenance procedure in
[workflow.md](workflow.md); any necessary repair-specific working notes belong
in Git-ignored scratchpad. Development targets can cover new or extended
capabilities, strategic engineering and investigations. Preserve existing
entries and IDs; do not silently reclassify or remove historical records.

- Each target represents one bounded feature, engineering task, or investigation. Detailed
  behavior and acceptance criteria belong in its individual feature or task specification,
  not here. New specifications start under `development/features/` or `development/tasks/`;
  accepted specifications move to the corresponding `development/archive/` directory only
  after Owner-authorized archival.
- Assign a permanent, unique numeric ID (`001`, `002`, …), regardless of release, ordering,
  renaming, or archival. Never reuse an ID. Keep entries in ascending ID order to avoid
  reorder-only diffs.
- The register owns the target's name, one-paragraph scope, intended release, priorities,
  classification, planning/execution state, and hard dependencies. Release files reference
  IDs and own only release-specific selection, sequencing, decision gates, and accepted
  deferrals. The roadmap remains strategic, not a duplicate backlog.
- `Component` identifies the primary implementation repository or component. The tool
  reads a case-sensitive allowlist from `development/backlog.toml`, or the legacy
  `[tool.dev-workflow.backlog]` table in `pyproject.toml`. Do not define both.
  Keep component identifiers stable; dependency work requires its own authorization.
- `Dependencies` lists only **hard prerequisites** by ID (comma-separated, or `None`).
  Dependencies may refer to either file. Prefer explanatory text in the scope or feature
  specification for softer sequencing preferences. The `deps` command resolves prerequisites
  across both files.
- Do not invent prerequisites merely to impose a desired schedule. An item's priority measures
  its own importance; the `list` command puts prerequisites before dependents and uses the
  highest priority of an item or any selected dependent to break ties, without changing stored priorities.
- A target can progress through research and specification for a later release while nearer-release
  targets are being implemented. The register tracks planning maturity and execution status separately.
- Keep implemented/accepted but **unreleased** targets active. Archive only after an actual
  release, or after an explicit cancelled/superseded decision. Retain final metadata, dependency
  references, and historical identity in the archive.
- Feature/task specifications follow `Draft → Approved → [In progress →] Implemented → Accepted`
  (`In progress` only for multi-increment work). The backlog's execution `Implemented` means
  delivery awaiting final acceptance; `Accepted` requires explicit Owner approval after
  evidence-based review. The backlog does not authorize work or replace the acceptance process.
  See [the development workflow](workflow.md).
- Use `python tools/backlog.py update Approve <ID>`, `python tools/backlog.py update Start <ID>`,
  `python tools/backlog.py update Accept <ID>`, or `python tools/backlog.py update Release <ID> --release 3.0.1`
  to record the corresponding Owner decision. `Start` moves execution from
  `Not started` to `In progress`; `Release` moves an `Accepted` entry to the
  archive with status `Released` after the actual release is published, preserving
  the original `Target release` and recording the actual version in `Released in`.
  The command shows the proposed field change and requires explicit confirmation;
  it does not perform a review.
- Review priorities and release assignments when release scope changes. Avoid editing unrelated
  entries. Use `python tools/backlog.py validate` for cross-file checks and
  `python tools/backlog.py index` for an overview without loading full entries.

## Query and creation helpers

- `ready`: Approved, Not started and all transitive hard dependencies Accepted/Released.
- `blocked`: unfinished active targets with unmet hard prerequisites, including
  Cancelled/Superseded prerequisites until the Owner resolves the dependency.
- `summary`: counts by active execution, planning, planned version and readiness.
- `list --release VERSION`: planned release for active/non-Released entries, actual for Released archives.
  Use `--target-release` or `--released-in` to distinguish them; include history with `--include-archive`.
- `impact ID`: transitive reverse dependencies (active by default; use
  `--include-archive` to include history).
- `next-id`: next unused numeric ID from active and archived entries, not a reservation.
- `new`: interactive confirmed creation of an Identified, Not started development entry;
  optionally creates its linked Draft specification. Does not approve or start work.
- Add `--json` to read-only commands for structured data; do not parse human tables.
  Queries are advisory only, and readiness is not execution permission.
- Run mutating commands serially from the intended checkout; do not concurrently
  edit the two backlog registers or reserve IDs based solely on a query.

## Fields and interpretation

| Field | Meaning |
| --- | --- |
| Type | `Feature`, `Task`, or `Investigation` |
| Component | Primary implementing repository (from the configured allowlist) |
| Specification | One repository-relative path, or an ordered list of paths separated by semicolons, under `development/features/`, `development/tasks/`, `development/archive/features/`, or `development/archive/tasks/`. Paths must be unique within and across entries. Proposed paths may refer to files not yet written. Use the exact standalone literal `NOT REQUIRED` when no separate specification is needed; do not mix it with paths. The field remains mandatory. |
| Target release | SemVer (e.g. `3.0.0`, `3.0.0-rc.1`) or `Unscheduled`; an intention, not a public commitment |
| Released in | Actual SemVer version; mandatory only for archived Released targets, forbidden otherwise |
| Release role | `Required`, `Target`, or `Optional`; subject to approval in the corresponding release plan |
| Strategic priority | Integer `1`–`100`, higher means greater product/commercial/architectural value, not automatic execution order |
| Planning maturity | `Identified`, `Researching`, `Defined`, `Specified`, `Approved` |
| Execution status | `Not started`, `In progress`, `Implemented`, `Accepted`, `Released`, `Cancelled`, `Superseded` |
| Dependencies | Hard prerequisite IDs, or `None` |
| Effort | `XS`, `S`, `M`, `L`, `XL`, or `Unknown`; rough relative size, not a duration commitment |
| Architectural impact | `None`, `Local`, `Core`, or `Public contract` |
| Source | Concise references to the documents or decisions motivating the target; semicolon-separated if necessary |

Planning and execution are separate dimensions: for example, a 3.0.0 target may have an approved
specification while remaining `Not started`. A blocked item retains its state and records
the blocker in its individual specification; `Blocked` is not a substitute for the underlying
status. A task may skip planning stages when its scope is straightforward.

Planning maturity means: `Identified` records the need; `Researching` investigates it;
`Defined` establishes a bounded scope; `Specified` requires at least one existing linked
specification, including one still in `Draft`; and `Approved` records the Owner's approval
of the target's collective scope. For a target with specification paths, `Approved` requires
at least one existing linked specification with status `Approved`, `In progress`, `Implemented`,
or `Accepted`; other constituent paths may still be proposed. `NOT REQUIRED` bypasses file
prerequisites, and its approval remains an exceptional Owner decision through confirmed
`update Approve`. Constituent specifications retain independent lifecycles; the backlog
entry owns their collective scope and status.

Execution `Start` requires planning `Approved` and execution `Not started`. Execution
`In progress`, `Implemented`, and `Accepted` require planning `Approved`. `update Accept`
requires execution `Implemented` and every linked specification to exist with status `Accepted`, unless the field is
`NOT REQUIRED`; this does not replace the Owner's acceptance decision. `update Release`
requires an active `Accepted` target and records `Released in` only after publication.
The planned version is retained even when different. Dates belong in release plans/records,
not in either version field. Use the confirmed
update actions to record these decisions.

For new specifications, use `010_description.md` for an ordinary single-specification target
and `010.0_description.md`, `010.1_description.md`, and so on for independently managed
constituents. Existing filenames remain valid; the tool does not enforce ID prefixes or this convention.

The register uses an intentionally restricted Markdown format for reliable extraction:
one level-two heading per entry, `## NNN — Name` (em dash), followed by the fields below,
then `Scope:` and one or more prose lines. Do not put additional `##` headings inside an entry.
Keep the scope short; put longer details in the specification.

## Entry format (example; do not copy this section into the active entries)

The following is **illustrative text only**, not an active item:

```markdown
## 010 — Database schema dependency tree

- Type: Task
- Component: example
- Specification: development/tasks/database_schema_dependency_tree.md
- Target release: 3.0.0
- Release role: Required
- Strategic priority: 85
- Planning maturity: Researching
- Execution status: Not started
- Dependencies: 012
- Effort: M
- Architectural impact: Public contract
- Source: development/roadmap.md; development/releases/3.0.0.md

Scope:
Establish machinery to work with database schema dependencies.
```

## Active entries

<!-- Add entries here using `## NNN — Name`, in ascending ID order. -->

## 001 — Embedded Library Skills Integration

- Type: Task
- Component: firebird-base
- Specification: development/tasks/001_embedded_library_skills_integration.md
- Target release: 2.1.0
- Release role: Target
- Strategic priority: 50
- Planning maturity: Approved
- Execution status: Accepted
- Dependencies: None
- Effort: M
- Architectural impact: Local
- Source: Owner-approved 2.1.0 Embedded Library Skills Integration design

Scope:
Integrate the firebird-base skill into Python distributions (I1), critically review and modernize its content (I2), and provide general-purpose embedded skill discovery and installation via `firebird.base.skills`, superseding standalone ZIP distribution (I3).
