# skills - Embedded agent skill discovery and installation

Use `firebird.base.skills` to distribute agent guidance with a Python library and
install skills from the Python environment that the application actually uses.
The module uses standard Python package metadata and resources, with no additional
dependencies or network access.

## Provide skills in a Python package

Register one entry point for each skill, using the `firebird.base.skills` group.
The entry point name is the skill name and its value is the importable package
that owns the skill resources. A package can provide several skills.

```toml
[project.entry-points."firebird.base.skills"]
my-library = "my_library"
my-library-operations = "my_library"
```

Place the complete skill trees inside the package as illustrated below.

```text
src/my_library/
    __init__.py
    .agents/
        skills/
            my-library/
                SKILL.md
                references/
                    api.md
            my-library-operations/
                SKILL.md
                scripts/
                    check.py
```

Use a lowercase skill name of at most 64 characters, consisting of ASCII letters
and digits with single hyphens between components. The directory, entry point and
`name` in `SKILL.md` front matter must agree. Avoid reserved Windows device names
such as `con`. Use ordinary files and directories, including hidden files if
needed. Symbolic links and directory junctions inside skill trees are rejected.
Include the hidden `.agents` directory and all supporting resources in
both wheels and sdists using your build backend's package-data configuration.
Verify metadata and resource names during packaging qualification.

### Provider version metadata

The optional `metadata` mapping in the [Agent Skills specification](https://agentskills.io/specification)
can identify the distribution that supplies a skill and the version that its
guidance describes. We recommend the following string-valued fields for Python
library providers.

```yaml
metadata:
  provider: my-library
  provider-version: "1.2.3"
```

| Field | Example | Meaning |
| --- | --- | --- |
| Skill name | `my-library-operations` | Entry point name, directory name and `SKILL.md` name |
| Provider package | `my_library` | Importable Python package containing the resources |
| Provider distribution | `my-library` | Python distribution name, stored in `metadata.provider` |
| Provider version | `1.2.3` | Exact installed distribution version, stored in `metadata.provider-version` |

All skills supplied by a distribution share its version. Keep the metadata in
each canonical `SKILL.md` and synchronize it with the package version source
during release preparation. Hatch projects can use `hatch project metadata version`
to resolve the distribution version and `hatch project metadata entry-points`
to identify the registered skills. Edit each canonical `metadata.provider-version`
as a string to match the resolved version before building. Inspect the source
diff and verify each registered manifest. When introducing embedded skills
or changing relevant packaging, layouts or installation contracts, qualify the
metadata and contents in the distributions and installed skills. The convention
also works with [Library Skills](https://library-skills.io/create/), which uses the Agent Skills
format. It is optional for third-party providers: the native discovery and
installation API neither requires these fields nor rewrites them.

Agents can compare the metadata with the installed provider's name and version
reported by `show NAME` or `get_skill(name)` in the target environment. Either an
older or a newer copied skill can be mismatched. With the user's authorization,
refresh a mismatched physical copy from that environment, or verify relevant API
contracts directly if refresh is unavailable. Matching versions establish release
alignment. Arbitrary development worktrees can still have different contents.

Each entry point value must be a dotted package name without a callable suffix or
extras. Discovery reads distribution metadata without importing the providers.
Installation imports the selected package to access its resources. Install skills
only from trusted packages, and review their instructions and supporting code
before use. The installer checks the layout and copies files without interpreting
SKILL.md metadata or executing its contents.

## Discover and install from the active environment

The module operates on registered packages available to the Python interpreter
that runs it, including installed wheels and editable installations. In a Linux
shell or Windows `cmd` session with a conventional virtual environment activated,
use the following commands.

```console
python -m firebird.base.skills list
python -m firebird.base.skills show firebird-base
python -m firebird.base.skills install firebird-base .agents/skills
python -m firebird.base.skills install --all .agents/skills --replace
```

For Hatch, use the selected environment with `firebird-base` installed.

```console
hatch run python -m firebird.base.skills install --all .agents/skills
```

For uv, declare the relevant packages as project dependencies.

```console
uv run python -m firebird.base.skills install --all .agents/skills
```

The following command copies a skill to a user-owned location on Linux.

```sh
python -m firebird.base.skills install firebird-base "$HOME/.codex/skills"
```

The equivalent Windows `cmd` command uses `%USERPROFILE%`.

```bat
python -m firebird.base.skills install firebird-base "%USERPROFILE%\.codex\skills"
```

Choose the interpreter and destination explicitly. For a conventional venv that
isn't activated, use `.venv/bin/python` on Linux or `.venv\Scripts\python.exe`
on Windows. The installer itself does not install or update packages.
`list` prints name, distribution and version in tab-separated columns, sorted by
name. `show` includes the provider package. Installation prints each installed
absolute path. Successful commands (including an empty list) exit 0, discovery or
installation errors exit 1, and argument errors exit 2.

## Installation and replacement

The destination is the parent directory. A new `firebird-base` child contains
`SKILL.md` and the complete resource tree. Missing parent directories are created.
On POSIX systems, ordinary filesystem resources retain their user, group and
other executable permission bits. For generic resources without accessible
filesystem permission metadata, installation copies the contents with the
destination's normal new-file permissions. Other file metadata and permissions
are governed by ordinary file creation on the destination platform.
Existing destinations are rejected by default. `--replace` allows replacing a
real directory in its entirety, removing stale files. A file, symbolic link
(including a dangling link) or directory junction at the skill destination is
always rejected. Source and destination trees must not overlap. The new directory is prepared before the
old one is removed, with rollback if the publication fails. If the filesystem
also prevents restoration, the error identifies the retained recovery directory.
Serialize concurrent installations to the same destination.

`install --all` checks all registered names, required resource layouts and destination collisions
before it installs any skill. Each skill is copied separately, so a later copy
failure can leave earlier skills installed. Local copies should be refreshed with
`--replace` after upgrading their provider packages. Back up any custom edits
before replacing the installation.

The embedded layout remains compatible with [Library Skills](https://library-skills.io/use/).
In a uv project with the skill provider declared as a dependency, run

```console
uvx library-skills scan --json
uvx library-skills install --skill firebird-base --yes
```

Use `--copy` for a physical copy or `--claude` for Claude Code.
A Library Skills link and a physical copy are alternative installation choices.
Remove an existing link explicitly before using the native installer at that
location. Library developers may link directly to the canonical resource source.
From a consumer project with the destination absent, Linux developers can run the
following commands.

```sh
mkdir -p .agents/skills
ln -s /absolute/path/to/firebird-base/src/firebird/base/.agents/skills/firebird-base .agents/skills/firebird-base
```

Windows `cmd` has equivalent commands when directory symbolic link permissions
are available.

```bat
mkdir .agents\skills
mklink /D .agents\skills\firebird-base C:\projects\firebird-base\src\firebird\base\.agents\skills\firebird-base
```

For older links to `skills/firebird-base/`, update the link to point to the
canonical package source. Prefer a single installation per agent/project.

## Python API

For an application with an explicitly chosen installation directory, use metadata
for a status display and then install by name. This example uses a disposable
location and the embedded `firebird-base` skill.

```python
from tempfile import TemporaryDirectory
from firebird.base.skills import get_skill, install_skill, iter_skills

for info in iter_skills():
    print(info.name, info.distribution, info.version)
info = get_skill("firebird-base")
assert info.package == "firebird.base"
with TemporaryDirectory() as destination:
    installed = install_skill(info.name, destination)
    assert (installed / "SKILL.md").is_file()
```

::: firebird.base.skills.SkillInfo

::: firebird.base.skills.iter_skills

::: firebird.base.skills.get_skill

::: firebird.base.skills.install_skill
