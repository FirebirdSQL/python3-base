# Development workflow

- **Status:** Approved
- **Scope:** This repository and explicitly authorized dependency work
- **Related:** `../AGENTS.md`, `backlog.md`, `backlog_archive.md`

## 1. Purpose and authority

This workflow governs specification-driven, agent-assisted development and direct maintenance, not application architecture. The Owner selects and authorizes bounded work. Specification approval, execution authorization, acceptance, commit authorization and release are distinct decisions. A passing test run, recommendation or document status does not authorize the next step. This workflow becomes operative upon explicit Owner approval and integration.

## 2. Roles

| Actor | Responsibilities and limits |
| --- | --- |
| Owner | Determines objectives, priority, scope and architecture; approves specifications, execution, acceptance, commits and release. |
| Architect | Researches, proposes contracts, specifications, backlog entries and prompts; evaluates evidence and tradeoffs. Does not grant approval or assume reference copies reflect the live checkout. |
| Coding Agent | Inspects the actual repository, plans, implements, verifies or reviews explicitly assigned work. Does not expand scope, accept results, stage, commit or release without authorization. |

Roles attach to activities, not particular tools. The Owner transfers prompts and reports between architectural and coding sessions. Independent review requires independent judgment and a separate assignment, not necessarily a different model. A review by the implementation session is preparation or self-review, not independent evidence.

## 3. Artifacts and authority

Git, the actual worktree, code, tests and installed behavior supply implementation evidence. Approved architecture and bounded feature/task specifications govern intended behavior. Current-state inventories, if established, describe facts at a recorded baseline, not architectural authority. Resolve conflicting instructions with the Owner rather than silently reinterpreting a contract.

- `development/backlog.md` and `backlog_archive.md` plan product/engineering evolution, not individual defects or routine upkeep. They own permanent development target IDs, scope summaries, classification, priority, release assignment, hard dependencies and planning/execution state. Use the existing backlog tool for targeted extraction and validation.
- `development/features/` and `development/tasks/` hold bounded specifications, decisions, exclusions, acceptance criteria and final acceptance summaries. Use one Markdown list item per header field. Follow the filename and specification path rules in `backlog.md`.
- `development/archive/features/` and `development/archive/tasks/` retain accepted specifications only after explicitly authorized archival. Backlog archival is independent.
- Architecture documents, roadmap, release plans and current-state inventories are established as needed; do not assume they exist. Release plans reference backlog IDs rather than duplicating mutable metadata.
- `development/research/` holds revision-scoped research and complexity reviews with lasting value; use `development/scratchpad/` for release-scoped or otherwise temporary investigations. Record unresolved development obligations in the relevant specification or backlog rather than introducing duplicate registers prematurely. Defect-specific research/repair documents, if needed, belong only in the Git-ignored scratchpad.
- `AGENTS.md` defines enforceable agent and environment constraints; this document defines workflow gates. Contributors can follow these rules using the project’s documented tooling. Personal automation grants no authority.

## 4. State model

The state models below apply to development targets, not maintenance. See
section 8 for direct maintenance without backlog or specification transitions.

Backlog planning maturity: `Identified → Researching → Defined → Specified → Approved`. Informational stages may be skipped. `Specified` requires an existing linked specification (possibly Draft). `Approved` requires Owner approval of collective scope and at least one linked specification in Approved, In progress, Implemented or Accepted status; other constituent paths may still be proposed. `NOT REQUIRED` is an exceptional Owner-controlled path, not implicit permission.

Backlog execution: `Not started → In progress → Implemented → Accepted → Released`. `Cancelled` and `Superseded` are explicit terminal dispositions. Start requires approved planning and Not started execution. In progress, Implemented and Accepted require approved planning. Accept requires Implemented execution and all linked specifications to be Accepted unless NOT REQUIRED. Release requires actual publication, active Accepted status and the actual SemVer identifier in Released in; retain Target release separately. Dates belong in release plans/records. Keep accepted but unreleased items active. Preserve IDs and dependencies when archiving.

Specification status: `Draft → Approved → [In progress →] Implemented → Accepted` (or Superseded where appropriate). In progress is optional for multi-increment work after at least one implemented increment with work outstanding. Implemented means complete scoped implementation awaiting final acceptance. Each increment has distinct criteria; checked criteria do not independently grant Owner acceptance. Final Accepted requires all in-scope criteria supported and explicit Owner approval.

Use the confirmed backlog update actions (`Approve`, `Start`, `Accept`, `Release`) for corresponding Owner decisions. Do not bypass confirmations. Planning maturity and execution status remain independent. Consult `backlog.md` for exact field semantics.

## 5. Development lifecycle

### A. Discover and prioritize

Create or revise a bounded backlog target, identify source and unresolved questions, and record only hard prerequisites. Avoid duplicate tracking. A target may be researched ahead of its intended release.

### B. Research and specify

Inspect applicable approved documents and actual evidence. Draft a feature/task specification with baseline, exact scope, exclusions, decisions, constraints and testable acceptance criteria. Separate future evolution. Request bounded research where evidence is missing. Identify dependency ownership; do not conceal defects in permanent application workarounds. The Owner approves constituent specifications independently and approves collective target scope. Material changes to approved contracts or criteria require renewed approval.

### C. Plan execution

For complex work, request a planning-only phase with increments, concrete changes, risks, prerequisites and verification strategy. The Owner explicitly authorizes implementation. Small well-specified tasks may be directly authorized without a separate plan. Scale deliverables and checks to the cost, uncertainty and risk; use lightweight task records when sufficient rather than creating duplicate documents. Revising a plan is not execution permission.

### D. Implement one bounded increment

Read applicable contracts, inspect the worktree and implement only the authorized scope. Update necessary documentation, run project-defined checks and report exact outcomes and evidence. Leave changes unstaged and uncommitted unless explicitly authorized. Do not check acceptance boxes during implementation. Record In progress or Implemented as appropriate to the authorized handoff. Raise invalidated assumptions, new public contracts or scope changes for Owner decisions. Report unrelated findings separately.

### E. Independent acceptance

A separate request establishes the review boundary. Application code and tests remain read-only during review. Inspect actual changes and evaluate each applicable criterion against specific evidence; review only the requested increment. Check boxes only when instructed and supported. Report failures, gaps and unrelated failures separately. Do not fix findings during review.

The implementing agent and reviewer must establish the same source baseline and bounded task scope. They may use different physical checkouts when source identity and limits of independent verification are clear. Capture pre-existing work separately. The implementing agent reports exact verification commands, outcomes and tested source state (HEAD plus staged, unstaged and untracked changes). Provide a diff/manifest fingerprint or equivalent provenance when reusing results. The reviewer independently assesses implementation, coverage and evidence; credible tests of the same unchanged source state may be reused without mechanically rerunning the full suite. Distinguish reused from newly executed checks. Run targeted checks for gaps, questionable evidence or changed code, plus any required full-suite gate. Corrections require a new bounded implementation instruction and follow-up review.

When an external reviewer lacks the checkout, optionally prepare a scoped review
bundle in Git-ignored scratchpad on explicit request or adopted project policy.
Include the complete binary Git patch covering the authorized paths, including
untracked additions and deletions, together with the base revision, exact path
selection, SHA-256 patch fingerprint and per-path before/after Git-content hashes
and modes. Report tested state, environment, exclusions and limitations.
Prepare the bundle using Git and standard file hashing tools. The reviewer
verifies source identity and reports what could be inspected or rerun. Prepare a
new bundle after corrections when external review continues. Before an authorized
commit, compare the actual staged reviewed paths with the reviewed base and
patch, and separately identify and authorize acceptance bookkeeping.
Review patches and their preimages for secrets, unrelated work and disclosure
limits before authorized sharing. Share scratchpad contents only under explicit authorization. Bundle preparation is an evidence preparation step only and
leaves application code and the real index intact. Independent review, Owner
acceptance, staging, commit and disclosure follow their existing authorization
rules. Ordinary local reviews proceed without a bundle.

The Owner grants final acceptance. When authorized, record Accepted status consistently and add a concise final acceptance summary (decision date, accepted scope, reviewed source state and lasting qualifications). An accepted increment does not complete an unfinished specification. Accepted specifications remain in place until explicit archival authorization; preserve identity, evidence and links when moving them. Backlog entries remain active until release or explicit cancellation/supersession.

### F. Commit

Acceptance does not authorize staging or committing. Explicit Owner authorization is required. Commit only reviewed changes and authorized status/documentation updates; report hash, included paths and remaining worktree state. An accepted increment may be committed independently when authorized.

### G. Release

A commit is not a release. Obtain separate Owner authorization after applicable regression, compatibility, packaging, documentation and delivery gates. Record actual shipped IDs, if any, and accepted limitations. Maintenance-only releases need no backlog entries; include relevant user-facing changes in normal release records. Archive released backlog items only after actual publication/delivery designated by the Owner; retain their final metadata and references.

After an authorized package version change and before building distributions,
ensure each registered canonical skill’s provider-version metadata matches the
resolved distribution version using the [embedded skill release procedure](README.md#embedded-skill-release-preparation).
Inspect the resulting source diff and build from that source with `hatch build`. Detailed skill packaging and installation qualification is
required when embedded skills are introduced or the relevant packaging rules,
resource layout or installation contracts change. Reuse accepted qualification
evidence for the unchanged mechanism. The version synchronization step belongs
to authorized release preparation.

## 6. Handoffs and evidence

Report scope, relevant paths, findings, uncertainty, decisions and next action proportionately. For implementation include exact checks, outcomes and uncommitted source state. For review include criterion-by-criterion evidence and verification limitations. For commits include hash and scope. For architecture/reconciliation include checkout, HEAD, baseline, dirty state, included/excluded paths, governing contracts and classified findings. Do not claim a repository-wide audit for a bounded review. Detailed execution reports belong in the coding conversation. Preserve lasting qualifications and final acceptance in development target records when applicable; for maintenance use code, tests, commit history and optional temporary scratchpad notes, not a tracked acceptance report.

## 7. Project profile

The primary component is `firebird-base`. The library's development constraints
and verification rules are defined in [AGENTS.md](../AGENTS.md) and the
[development map](README.md). Consult the [architecture index](architecture/README.md)
and the applicable module reference before changing a module. Public API usage
is documented in the source docstrings and `docs/docs/`.

Run focused module tests first, then `hatch test` for the configured Python
matrix when available. Run `hatch fmt --check --linter src/firebird/base` and
`git diff --check` for code changes. Report unavailable environments and
pre-existing failures separately. Use the documentation build command
`hatch run doc:build` as appropriate for changes to published documentation.
`pyproject.toml` governs Python support and Hatch environments.

Backlog commands use `python3.11 tools/backlog.py` (or another Python 3.11+
interpreter), or `hatch run workflow:backlog` in the detached Python 3.14 workflow
environment. The helper is independent of the application runtime.

This project uses the Public installation profile. Its documented procedures
use project-local or independently available public tooling. Review the intended
disclosure of development artifacts before staging.

## 8. Direct maintenance and proportionate exceptions

Development deliberately changes the intended product or engineering capability
(new features, enhancements, architectural changes and strategic investigations).
Maintenance restores or preserves an existing intended contract, including bug
fixes, behavior-preserving refactoring, routine upkeep and factual documentation
or test corrections. The backlog is not an issue tracker. Maintenance requires
no backlog ID, task specification or formal status transitions, regardless of
effort. Do not create tracked defect reports, repair plans, checklists,
acceptance documents or archive entries.

For maintenance:
- Obtain a direct bounded Owner assignment; establish checkout, baseline,
  affected contract and scope. If intended behavior is ambiguous or compatibility
  is at risk, obtain the Owner decision. A new capability or deliberate contract
  change is development, not a disguised repair.
- Reproduce the defect or establish the invariant, implement the authorized
  correction, add proportionate regression coverage and run relevant checks.
  Complex repairs may use temporary scratchpad working plans and independently
  authorized increments; straightforward repairs need no separate document.
- Report evidence, limitations and compatibility impact, review under the
  applicable independent review rules and obtain Owner acceptance. No formal
  backlog or specification update is needed. Stage/commit and release still
  need explicit authorization.
- Code, tests and commit history are the durable record. Update enduring
  architecture/API/user documentation only as needed for its own contract,
  not to document the defect. Keep any necessary repair-specific notes solely
  in Git-ignored scratchpad and propose their removal once no longer needed,
  subject to the retention procedure in section 10.
- Defects found within a development target's authorized scope can be corrected
  as part of that target, without a new ID. Report unrelated defects separately;
  obtain authorization before fixing them.

Do not retroactively erase existing backlog history, change IDs or move tracked
documents without a separately reviewed Owner decision. A maintenance-only
release does not require inventing a development target.

### Parallel work

Parallel research, planning and independent changes are permitted with clear ownership and dependencies. Avoid conflicting edits to contracts, schemas or specifications. Dependency changes require their own appropriate authorization, compatibility review and evidence. Investigations deliver evidence, not implicit production implementation. Urgent work may use an explicitly authorized expedited path. Documentation-only tasks use relevant factual/link/build checks, not mechanical application tests. Unrelated failures must be distinguished from introduced failures.

## 9. Architecture, reconciliation and complexity

Perform architecture, reconciliation, complexity and acceptance reviews as applicable. Architecture Check and Reconciliation Check are separate read-only judgments: compare implementation against approved contracts, and assess current-state documents and active assumptions against actual facts. Material changes to responsibilities, boundaries or public contracts require Owner approval. Update authorized current-state documentation when significant recorded facts change; do not rewrite approved contracts or historical evidence to match HEAD. Reconciliation Apply requires separate authorization and identified reviewed paths; stop on conflicts. Where architecture is not yet established, report missing authority rather than inventing it.

Periodic complexity reviews are advisory, not mandatory per increment. Retain revision-scoped reports with lasting value in `development/research/`; use `development/scratchpad/` for temporary reviews. Establish an initial methodological baseline when requested before claiming cumulative comparison. Assess production/test growth, module fragmentation, representative implementation paths, coupling, duplication and maintenance costs proportionately. Keep application code, tests, contracts, specifications and backlog untouched during a complexity review. Corrective implementation requires separate authorization. Retire temporary documents only with Owner authorization after preserving lasting decisions and checking references.

## 10. Development artifacts and retention

The development root is reserved for `workflow.md`, `backlog.md`,
`backlog_archive.md`, `backlog.toml`, `workflow-version.toml`, and the optional
`product-vision.md`, `story-map.md`, `story-context.toml`, `roadmap.md`.
The project also retains its existing development map `README.md` and the
module references `types.md`, `collections.md`, `strconv.md`, `config.md`,
`buffer.md`, `hooks.md`, `logging.md`, `trace.md`, `protobuf.md` and `signal.md`
as permanent root files. Their established paths and maintenance rules are
preserved. Document any other permanent root files or directories as an
explicit Owner-approved project exception; do not create ad hoc root artifacts.

Use `architecture/` for enduring contracts, `features/` and `tasks/` for
specifications, `research/` for retained investigations/audits, `releases/`
for release plans/records, `evidence/` for lasting verification and acceptance
evidence, and `scratchpad/` for shared temporary work (group by target/topic
or release). Retain inactive but useful material under `archive/<category>/`.
Existing nonconforming files require review, not automatic cleanup. Scratchpad
contents are Git-ignored by default; temporary sharing does not require
committing them. Defect-specific documents stay in scratchpad, including
post-repair review material; do not promote the defect report itself. Promote
only enduring contracts, decisions and appropriate non-defect evidence. Project confidentiality rules
apply to all locations. In a public project review intended disclosure of artifacts
before staging: never include private business, environment, customer or personal data.
Public project files must be independently usable with the project’s documented
public tooling. Keep private maintainer commands, installation paths, tool
configurations and internal operational procedures in the maintainer’s own
environment or ignored local instructions. Review tracked files and proposed
additions, including historical records, before staging.

Optional external review bundles belong in a new Git-ignored scratchpad topic or
review directory for each reviewed snapshot. Keep them while review and commit
identity remain unresolved. Propose their deletion, including any mirror
consequences, at closure under the normal retention rules. Never stage the
bundles or preserve them as permanent maintenance dossiers.

Prefer reusing relevant artifacts and recording lasting decisions in the owning
contract/specification rather than writing another summary. Temporary artifacts
need a purpose/target and review trigger; durable evidence needs a revision
baseline, scope, provenance and relevant limitations. Do not introduce duplicate
tracking registers. Review temporary artifacts at increment handoff and
target acceptance/cancellation/supersession, maintenance closure, release and periodic retrospective.
Release review includes release-scoped scratchpad and proposes disposition
of material no longer needed.
Classify Keep active, Consolidate/promote, Archive, Delete candidate or Defer
with reason and review condition. No fixed TTL or implicit cleanup authority.

Prepare a read-only scoped retention proposal. Apply only after explicit Owner authorization of exact actions,
paths and reference updates. Verify linked dependencies across active and archived
backlog, specifications, plans, docs and tooling; preserve IDs, approved
contracts, historical evidence and enduring decisions. Don't overwrite archive
paths or discard untracked files without review. Report actual actions,
validation and outstanding reference updates. Archive and
delete are separate from implementation, acceptance, commit and release.

## 11. Workflow infrastructure

Inspect infrastructure and policy gaps, reconstruct session context, recommend
next targets, review release readiness and conduct retrospectives as needed.
These are read-only unless a specifically authorized report is requested.
Infrastructure upgrades are reviewed migrations that preserve project policy and records.
The tracked `development/workflow-version.toml` records the installed
infrastructure distribution and helper digest, not Owner adoption or proof of
project policy compliance.
