# The Firebird Base library for Python

The `firebird-base` package provides common Python 3 modules used by Firebird Project
in various development projects. However, these modules have general applicability outside
the scope of development for Firebird RDBMS.

## Installation

```console
pip install firebird-base
```

Version 2.1.0 requires Google `protobuf~=7.37` (at least 7.37 and below 8).
If your application declares its own protobuf dependency, make sure the two ranges
overlap. For example, `protobuf~=5.29` prevents installation of `firebird-base` 2.1.0.
Existing serialized configurations need no conversion.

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
With `firebird-base` installed in your Python environment, run

```console
python -m firebird.base.skills list
python -m firebird.base.skills install firebird-base .agents/skills
```

For Hatch or uv projects, prefix the command with `hatch run` or `uv run`.
The layout remains compatible with Library Skills, and developers can link directly
to the canonical source tree. Consult [skills](skills.md) for all installation
options, replacement semantics and embedding skills in your own packages.
