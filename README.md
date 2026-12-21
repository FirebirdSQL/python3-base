# firebird-base

## Firebird base modules for Python

[![PyPI - Version](https://img.shields.io/pypi/v/firebird-base.svg)](https://pypi.org/project/firebird-base)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/firebird-base.svg)](https://pypi.org/project/firebird-base)
[![Hatch project](https://img.shields.io/badge/%F0%9F%A5%9A-Hatch-4051b5.svg)](https://github.com/pypa/hatch)
[![PyPI - Downloads](https://img.shields.io/pypi/dm/firebird-base)](https://pypi.org/project/firebird-base)
[![Libraries.io SourceRank](https://img.shields.io/librariesio/sourcerank/pypi/firebird-base)](https://libraries.io/pypi/firebird-base)
[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/FirebirdSQL/python3-base)

`firebird-base` provides reusable Python modules used by the [Firebird Project](https://github.com/FirebirdSQL)
and other applications. The modules can be used independently of the Firebird database.

## Installation

Requires Python `>=3.11,<4`. Starting with 2.1.0, `firebird-base` requires
`protobuf~=7.37`. Applications that pin protobuf must allow a compatible 7.x release.

```console
pip install firebird-base
```

Import the submodules you need, for example `import firebird.base.config`.

## Documentation

For module guides and API details, see the [firebird-base documentation](https://firebird-base.readthedocs.io/).

## Agent skill

The [firebird-base skill](src/firebird/base/.agents/skills/firebird-base/SKILL.md) provides
guidance for using individual modules. Starting with 2.1.0, it is included in the Python
distributions. With the package installed in the current Python environment, use

```console
python -m firebird.base.skills list
python -m firebird.base.skills install firebird-base .agents/skills
```

Use `hatch run python -m firebird.base.skills` or `uv run python -m firebird.base.skills`
in those project environments. The destination is the parent directory. Add `--replace`
to replace an existing copied skill. Existing symbolic links are protected.

For a user-level copy on Linux, run

```sh
python -m firebird.base.skills install firebird-base "$HOME/.codex/skills"
```

The Windows `cmd` equivalent uses `%USERPROFILE%`.

```bat
python -m firebird.base.skills install firebird-base "%USERPROFILE%\.codex\skills"
```

The layout also supports [Library Skills](https://library-skills.io/use/).
In a uv project that declares and has installed `firebird-base`, run

```console
uvx library-skills scan --json
uvx library-skills install --skill firebird-base --yes
```

Use `--copy` for a physical copy or `--claude` for Claude Code.
Developers can link directly to the canonical source directory. See the
[embedded skill guide](https://firebird-base.readthedocs.io/skills/) for registering
other packages, installing all skills, replacement semantics and source links.
Refresh copied installations when upgrading the library.

For user-level manual installations, typical locations are

| Agent | User skill directory |
| --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `~/.codex/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/using-agent-skills/) | `~/.agents/skills/` (also supports `~/.gemini/skills/`) |

## Development

For the package map, dependencies, build and test workflow, and module maintenance notes,
see [development/README.md](development/README.md) and the other files in [`development/`](development/).

## License

`firebird-base` is distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
