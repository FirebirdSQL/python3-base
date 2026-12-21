# The Firebird Base library for Python

The `firebird-base` package provides common Python 3 modules used by Firebird Project
in various development projects. However, these modules have general applicability outside
the scope of development for Firebird RDBMS.

## Installation

```console
pip install firebird-base
```

!!! note
    Driver development is sponsored by [IBPhoenix](http://www.ibphoenix.com).

    [![PyPI - Version](https://img.shields.io/pypi/v/firebird-base.svg)](https://pypi.org/project/firebird-base)
    [![PyPI - Python Version](https://img.shields.io/pypi/pyversions/firebird-base.svg)](https://pypi.org/project/firebird-base)
    [![Hatch project](https://img.shields.io/badge/%F0%9F%A5%9A-Hatch-4051b5.svg)](https://github.com/pypa/hatch)
    [![PyPI - Downloads](https://img.shields.io/pypi/dm/firebird-base)](https://pypi.org/project/firebird-base)
    [![Libraries.io SourceRank](https://img.shields.io/librariesio/sourcerank/pypi/firebird-base)](https://libraries.io/pypi/firebird-base)
    [![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/FirebirdSQL/python3-base)

    [Source repository](https://github.com/FirebirdSQL/python3-base)

!!! tip
    You can download docset for [Dash](https://kapeli.com/dash) (MacOS) or
    [Zeal](https://zealdocs.org/) (Windows / Linux) documentation
    readers from [releases](https://github.com/FirebirdSQL/python3-base/releases) at github.

## Agent skill

The `firebird-base` agent skill provides guidance for using individual modules.
Starting with 2.1.0, the skill is included in the Python wheel and source distribution.
With `firebird-base` installed as a dependency in your uv project, run

```sh
uvx library-skills scan --json
uvx library-skills install --skill firebird-base --yes
```

This installs a project-local skill link. Use `--copy` for a copied installation
or `--claude` for Claude Code. See the [Library Skills usage guide](https://library-skills.io/use/).

For manual installation, download `firebird-base-<version>-skill.zip` from
[GitHub releases](https://github.com/FirebirdSQL/python3-base/releases) and extract
its complete `firebird-base/` directory into your agent's skills directory.
Developers with a source checkout can link to
`src/firebird/base/.agents/skills/firebird-base/` directly.
Update older manual links pointing at `skills/firebird-base/`, and replace older
manual copies deliberately to avoid duplicate installations. See the
[repository installation instructions](https://github.com/FirebirdSQL/python3-base#agent-skill)
for details.
