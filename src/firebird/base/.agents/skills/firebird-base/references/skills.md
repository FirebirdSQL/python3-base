# Discover or install embedded agent skills

[Published guide and API](https://firebird-base.readthedocs.io/skills/index.md)

When distributing agent guidance alongside a Python library, keep the skill in
one canonical package resource tree. Register each skill in Python package
metadata and package all resources, including hidden directories.

```toml
[project.entry-points."firebird.base.skills"]
my-library = "my_library"
my-library-operations = "my_library"
```

Place each complete tree under `my_library/.agents/skills/<entry-point-name>/`.
The lowercase hyphen-separated name in `SKILL.md` metadata must match both the
entry point and directory name. Use ordinary files and directories and test the
contents of built distributions. Existing Library Skills-compatible trees use
the same layout.

For distribution-provided skills, use the optional string-valued `metadata`
mapping in the [Agent Skills specification](https://agentskills.io/specification).

```yaml
metadata:
  provider: my-library
  provider-version: "1.2.3"
```

The skill name selects a resource directory. The entry point value
(`my_library`) selects the importable package, while `provider` is the Python
distribution name (`my-library`). `provider-version` is that distribution's
exact version. All skills it provides share the same version. Update the
canonical `SKILL.md` metadata when releasing a new distribution and verify
the built artifacts and installed copies. Matching versions establish release
alignment. Development worktrees can differ even with the same version.
The convention works with Library Skills and is recommended for providers.
Discovery and installation also support skills that omit these fields.

## Choose discovery or installation

Use `iter_skills()` and `get_skill()` to display or select available skills from
the current Python environment without importing provider packages. Duplicate
names and invalid registrations raise `ValueError`. A missing name raises
`KeyError` from `get_skill()`.

Use `install_skill()` for a physical copy when an application or user chooses a
parent directory. The selected package is imported, so trust the provider first.
The example uses a disposable destination and the embedded skill.

```python
from tempfile import TemporaryDirectory
from firebird.base.skills import get_skill, install_skill

info = get_skill("firebird-base")
with TemporaryDirectory() as parent:
    installed = install_skill(info.name, parent)
    assert installed.name == info.name
    assert (installed / "SKILL.md").is_file()
```

For user-directed installation from the active environment use
`python -m firebird.base.skills list`, `show NAME` or `install NAME DEST`.
Use `install --all DEST` for the whole environment. Run the same module through
`hatch run python` or `uv run python` in those project environments. `DEST` is the
parent, not the skill directory itself.

Default installation rejects existing paths. `replace=True` or `--replace`
replaces a complete directory, including removing obsolete files. Existing links,
even dangling ones, and the canonical source directory are protected. Keep any
local edits before replacement. `--all` checks destination collisions first, but
individual copies may succeed before a later installation fails. Choose a
separate destination or explicitly remove a former Library Skills link before
installing a physical copy there.
