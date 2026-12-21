# Agent guidance

This repository is the `firebird-base` Python library, a collection of modules under `src/firebird/base/`.
Work from the repository root when using the paths and commands below.

Read [development/README.md](development/README.md) for the package map, dependencies,
build and test workflow. Before changing a module, read its matching `development/<module>.md`
file and update that file when its architecture or maintenance contract changes. The module
files are the development reference; `docs/docs/` contains published user documentation.

## Working rules

- Keep changes scoped to the affected module and its tests. This library is shared by other
  Firebird Python projects, so preserve public signatures and serialization formats unless
  the task explicitly changes them.
- Add or adjust tests in `tests/test_<module>.py`; configuration option tests belong in
  `tests/config/`. Exercise both normal behavior and relevant failure paths.
- Do not hand edit generated `src/firebird/base/config_pb2.py`, `src/firebird/base/config_pb2.pyi`,
  or `tests/base_test_pb2.*`. Update the corresponding `.proto` source and regenerate the artifacts
  if the schema changes.
- Run focused tests first, then `hatch test` for the configured Python matrix when available.
  Run `hatch fmt --check --linter src/firebird/base` and `git diff --check` for code changes.
  Report any unavailable environment or pre-existing failure separately.
- Follow `pyproject.toml` for Python support, dependency versions, Ruff settings, and Hatch
  environments. Preserve the existing module style and license headers.

## Module references

- [types](development/types.md)
- [collections](development/collections.md)
- [strconv](development/strconv.md)
- [config](development/config.md)
- [buffer](development/buffer.md)
- [hooks](development/hooks.md)
- [logging](development/logging.md)
- [trace](development/trace.md)
- [protobuf](development/protobuf.md)
- [signal](development/signal.md)
- [skills](development/architecture/skills.md)

<!-- dev-workflow:begin -->
## Development workflow

Follow `development/workflow.md` once the Owner approves it. Personal automation
supplies no authority and is not required to follow project rules. If project instructions
conflict, stop the affected work and ask the Owner.

- Use `development/backlog.md` and `development/backlog_archive.md` as the development target
  registers. Use the host-side `python tools/backlog.py` (Python 3.11+) or the
  configured Hatch alias for queries and validation. Record authorized transitions
  through confirmed updates, not bypasses.
- Treat bug fixes, behavior-preserving refactoring and routine upkeep as direct
  maintenance: no backlog ID, tracked repair specification/report or formal
  status transition. Use bounded Owner authorization, regression verification,
  applicable review and acceptance. Keep any repair-specific notes only in
  Git-ignored scratchpad; code, tests and commit history are the durable record.
  Escalate ambiguous or changed contracts; do not alter existing target history.
- Work only on explicitly authorized scope. Specification approval, execution,
  independent acceptance, staging/commit and release are separate decisions.
- Leave work unstaged and uncommitted unless explicitly authorized. Review actual
  changes independently; do not fix issues in a review-only task. Report exact
  verification commands, results, tested source state and limitations. When
  explicitly requested, prepare a scoped, Git-ignored external review bundle;
  verify its identity before commit and share only under authorized policy.
- Keep approved contracts and historical evidence intact. Reconciliation Check
  does not authorize Apply. Prefer proportionate implementation and tests.
- Follow project-specific verification, environment and confidentiality rules.
- Create only allowlisted files directly in `development/`; classify other
  artifacts into the adopted subdirectories. Keep shared temporary work in
  Git-ignored `development/scratchpad/`, grouped by target/topic or release.
  Review retention at handoff, target closure and release review; archive/delete only a reviewed, Owner-authorized
  scope. Preserve enduring decisions and references.
- Context recovery, infrastructure diagnosis, next-target suggestions, release
  review, retrospective and retention review are advisory. Upgrades and
  retention actions require separately authorized migration or exact actions.
- In public projects keep tracked files independent of private maintainer
  tooling; write portable requirements and public procedures, not private
  commands or configuration.
<!-- dev-workflow:end -->
