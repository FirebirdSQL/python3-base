# SPDX-FileCopyrightText: 2026-present The Firebird Projects <www.firebirdsql.org>
#
# SPDX-License-Identifier: MIT
#
# PROGRAM/MODULE: firebird-base
# FILE:           firebird/base/skills.py
# DESCRIPTION:    Embedded agent skill discovery and installation
# CREATED:        21.12.2026
#
# The contents of this file are subject to the MIT License
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# Copyright (c) 2026 Firebird Project (www.firebirdsql.org)
# All Rights Reserved.
#
# Contributor(s): Pavel Císař (original code)
#                 ______________________________________.

"""Discover and install agent skills embedded in installed Python packages.

Discovery reads the ``firebird.base.skills`` entry point group without importing
providers. Installation accesses the selected provider's package resources, so
install only from packages you trust.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import stat
import sys
import tempfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from importlib import import_module, metadata, resources
from importlib.resources.abc import Traversable
from os import PathLike
from pathlib import Path

__all__ = ['SkillInfo', 'get_skill', 'install_skill', 'iter_skills']

_GROUP = 'firebird.base.skills'
_MAX_NAME_LENGTH = 64


@dataclass(frozen=True)
class SkillInfo:
    """Metadata identifying a registered skill in the current environment.

    Attributes:
        name: Skill name (entry point name).
        package: Importable Python package containing the resources.
        distribution: Distribution name from package metadata.
        version: Installed distribution version.
    """

    name: str
    package: str
    distribution: str
    version: str


def _check_name(name: str) -> None:
    if (len(name) > _MAX_NAME_LENGTH or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name)
            or re.fullmatch(r'con|prn|aux|nul|com[1-9]|lpt[1-9]', name)):
        raise ValueError(f'Invalid skill name: {name!r}')


def iter_skills() -> Iterator[SkillInfo]:
    """Discover all registered skills, sorted by name.

    The registry is read afresh on each call. Providers are never imported and
    resource contents are not inspected during discovery.

    Returns:
        Iterator over immutable skill metadata (empty if no skills are registered).

    Raises:
        ValueError: Invalid registration or duplicate skill name. Discovery checks
            the entire registry before returning the iterator.
    """
    found = {}
    for entry in metadata.entry_points(group=_GROUP):
        _check_name(entry.name)
        if not all(part.isidentifier() for part in entry.value.split('.')):
            raise ValueError(f'Skill {entry.name!r} must register a package name: {entry.value!r}')
        if entry.dist is None or not entry.dist.name or not entry.dist.version:
            raise ValueError(f'Missing distribution metadata for skill {entry.name!r}')
        info = SkillInfo(entry.name, entry.value, entry.dist.name, entry.dist.version)
        if info.name in found:
            providers = sorted((found[info.name].distribution, info.distribution))
            raise ValueError(f'Conflicting registrations for skill {info.name!r}: {", ".join(providers)}')
        found[info.name] = info
    return iter(sorted(found.values(), key=lambda info: info.name))


def get_skill(name: str) -> SkillInfo:
    """Return metadata for a registered skill by exact name.

    Raises:
        KeyError: The skill is not registered.
        ValueError: Invalid name or invalid/conflicting registration.
    """
    _check_name(name)
    for info in iter_skills():
        if info.name == name:
            return info
    raise KeyError(f'Skill {name!r} is not registered')


def _source(info: SkillInfo) -> Traversable:
    package = import_module(info.package)
    if package.__spec__.submodule_search_locations is None:
        raise ValueError(f'Skill provider {info.package!r} is not a package')
    source = resources.files(package).joinpath('.agents').joinpath('skills').joinpath(info.name)
    if not source.is_dir() or not source.joinpath('SKILL.md').is_file():
        raise FileNotFoundError(f'Skill {info.name!r} in {info.package!r} requires a directory with SKILL.md')
    return source


def _is_link(path: Path) -> bool:
    """Detect symbolic links and Windows directory junctions without following them."""
    try:
        info = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return (stat.S_ISLNK(info.st_mode)
            or (sys.platform == 'win32' and info.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT))


def _overlaps_source(target: Path, source: Path) -> bool:
    canonical = source.resolve()
    if target.is_relative_to(canonical) or canonical.is_relative_to(target):
        return True
    # Filesystem identity also covers alternate path spellings on case-insensitive
    # filesystems and aliases that resolve() cannot remove.
    if any(path.exists() and path.samefile(canonical) for path in (target, *target.parents)):
        return True
    return target.exists() and any(target.samefile(path) for path in canonical.parents)


def _check_target(target: Path, source: Traversable, *, replace: bool) -> None:
    if _is_link(target):
        raise FileExistsError(f'Skill destination is a symbolic link or junction: {target}')
    if isinstance(source, Path) and _overlaps_source(target, source):
        raise ValueError(f'Skill destination overlaps its canonical source: {target}')
    if target.exists() and (not replace or not target.is_dir()):
        raise FileExistsError(f'Skill destination already exists: {target}')
    for ancestor in target.parents:
        if ancestor.exists() and not ancestor.is_dir():
            raise NotADirectoryError(f'Skill destination parent is not a directory: {ancestor}')


def _prepare(info: SkillInfo, destination: str | PathLike[str], *, replace: bool) -> tuple[Traversable, Path]:
    source = _source(info)
    try:
        target = Path(destination).resolve() / info.name
    except RuntimeError as exc:
        # Python 3.11 and 3.12 report symlink loops in resolve() as RuntimeError.
        raise ValueError(f'Cannot resolve skill destination {destination!r}: {exc}') from exc
    _check_target(target, source, replace=replace)
    return source, target


def _copy_tree(source: Traversable, destination: Path) -> None:
    if isinstance(source, Path) and _is_link(source):
        raise ValueError(f'Linked skill resources are not supported: {source}')
    if source.is_dir():
        destination.mkdir()
        for child in source.iterdir():
            name = child.name
            if (not name or name in ('.', '..') or '/' in name or '\\' in name
                    or (sys.platform == 'win32' and (':' in name or name.endswith(('.', ' '))))):
                raise ValueError(f'Unsafe skill resource name: {name!r}')
            _copy_tree(child, destination / name)
    elif source.is_file():
        with source.open('rb') as src, destination.open('xb') as dst:
            shutil.copyfileobj(src, dst)
        if os.name == 'posix' and isinstance(source, Path):
            executable = source.stat().st_mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            if executable:
                destination.chmod(stat.S_IMODE(destination.stat().st_mode) | executable)
    else:
        raise ValueError(f'Unsupported skill resource: {source}')


def install_skill(name: str, destination: str | PathLike[str], *, replace: bool = False) -> Path:
    """Copy the complete registered skill into the specified parent directory.

    The selected package may be imported. Missing parent directories are created.
    On POSIX, filesystem-backed files retain their executable permission bits.
    Other resource types are copied with the destination's normal file permissions.
    Replacement stages the new tree first and restores the old directory if
    publication fails. Installations to the same destination must be serialized
    by the caller. Filesystem failures may leave a recovery directory beside the
    destination if restoration also fails.

    Arguments:
        name: Exact registered skill name.
        destination: Parent directory for the installed skill.
        replace: Allow replacing an existing real directory in its entirety.

    Returns:
        Absolute path to the installed skill directory.

    Raises:
        KeyError: Skill is not registered.
        ValueError: Invalid/conflicting registration, malformed resource tree,
            unsafe name or source/destination overlap.
        ImportError: Provider package cannot be imported.
        FileNotFoundError: Required skill resource is missing.
        FileExistsError: Destination exists and replacement is disallowed, or
            destination is a symbolic link or a non-directory file.
        OSError: Other filesystem failure, including failure to copy or publish.
    """
    source, target = _prepare(get_skill(name), destination, replace=replace)
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f'.{name}-', dir=target.parent))
    candidate = staging / 'new'
    backup = staging / 'previous'
    try:
        _copy_tree(source, candidate)
        if not (candidate / 'SKILL.md').is_file():
            raise FileNotFoundError(f'Copied skill {name!r} is missing SKILL.md')
        _check_target(target, source, replace=replace)
        if target.exists():
            target.rename(backup)
        try:
            candidate.rename(target)
        except OSError:
            if backup.exists():
                try:
                    backup.rename(target)
                except OSError as exc:
                    raise OSError(f'Could not restore previous skill; recover from {backup}: {exc}') from exc
            raise
        if backup.exists():
            shutil.rmtree(backup)
    finally:
        # Preserve the old directory if publication and rollback both failed.
        if not backup.exists():
            shutil.rmtree(staging)
    return target


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Discover and install embedded agent skills.')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help='List registered skills')
    show = commands.add_parser('show', help='Show skill metadata')
    show.add_argument('name', metavar='NAME')
    install = commands.add_parser('install', help='Copy skills into a destination parent')
    install.add_argument('name', metavar='NAME', nargs='?')
    install.add_argument('destination', metavar='DEST')
    install.add_argument('--all', action='store_true', help='Install all registered skills')
    install.add_argument('--replace', action='store_true', help='Replace existing skill directories')
    args = parser.parse_args(argv)
    if args.command == 'install' and args.all == (args.name is not None):
        install.error('Specify either NAME or --all')
    try:
        if args.command == 'list':
            for info in iter_skills():
                print(f'{info.name}\t{info.distribution}\t{info.version}')  # noqa: T201
        elif args.command == 'show':
            info = get_skill(args.name)
            print(f'Name: {info.name}\nPackage: {info.package}\n'  # noqa: T201
                  f'Distribution: {info.distribution}\nVersion: {info.version}')
        else:
            if args.all:
                infos = list(iter_skills())
                for info in infos:
                    _prepare(info, args.destination, replace=args.replace)
                names = [info.name for info in infos]
            else:
                names = [args.name]
            for name in names:
                print(install_skill(name, args.destination, replace=args.replace))  # noqa: T201
    except (ValueError, KeyError, ImportError, OSError) as exc:
        print(f'{parser.prog}: error: {exc}', file=sys.stderr)  # noqa: T201
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(_main())
