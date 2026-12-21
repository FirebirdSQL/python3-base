# SPDX-FileCopyrightText: 2026-present The Firebird Projects <www.firebirdsql.org>
#
# SPDX-License-Identifier: MIT
#
# PROGRAM/MODULE: firebird-base
# FILE:           tests/test_skills.py
# DESCRIPTION:    Tests for firebird.base.skills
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
#                 ______________________________________

"""Regression tests for embedded skill registration and installation."""

from __future__ import annotations

import dataclasses
import os
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from zipfile import ZipFile, ZipInfo
from zipfile import Path as ZipPath

import pytest

from firebird.base import skills


@pytest.fixture
def providers(tmp_path, monkeypatch):
    """Use actual importlib.metadata registrations in an isolated search path."""
    root = tmp_path / 'providers'
    root.mkdir()
    monkeypatch.syspath_prepend(str(root))
    monkeypatch.setattr(skills.metadata, 'entry_points',
                        lambda *, group: [ep for dist in metadata.distributions(path=[str(root)])
                                          for ep in dist.entry_points if ep.group == group])

    def provide(distribution, package, names):
        dist = root / f'{distribution}-1.2.dist-info'
        dist.mkdir()
        (dist / 'METADATA').write_text(f'Name: {distribution}\nVersion: 1.2\n')
        (dist / 'entry_points.txt').write_text('[firebird.base.skills]\n' + ''.join(
            f'{name} = {package}\n' for name in names))
        pkg = root / package
        pkg.mkdir()
        (pkg / '__init__.py').write_text('')
        for name in names:
            if '/' in name or '\\' in name:
                continue
            skill = pkg / '.agents' / 'skills' / name
            skill.mkdir(parents=True)
            (skill / 'SKILL.md').write_text(f'---\nname: {name}\ndescription: Test\n---\n')
            (skill / '.hidden').write_bytes(b'\x00\xff')
            (skill / 'references').mkdir()
            (skill / 'references' / 'guide.md').write_text('Guide')
            (skill / 'empty').mkdir()
        return pkg
    yield provide
    for package in ('provider_a', 'provider_b', 'provider_c'):
        sys.modules.pop(package, None)


def test_discover(providers):
    pkg = providers('provider-a', 'provider_a', ['zebra', 'alpha'])
    providers('provider-b', 'provider_b', ['beta'])
    (pkg / '__init__.py').write_text('raise RuntimeError("imported during discovery")')
    assert list(skills.iter_skills()) == [
        skills.SkillInfo('alpha', 'provider_a', 'provider-a', '1.2'),
        skills.SkillInfo('beta', 'provider_b', 'provider-b', '1.2'),
        skills.SkillInfo('zebra', 'provider_a', 'provider-a', '1.2'),
    ]
    assert skills.get_skill('zebra').name == 'zebra'
    assert 'provider_a' not in sys.modules and 'provider_b' not in sys.modules
    with pytest.raises(dataclasses.FrozenInstanceError):
        skills.get_skill('alpha').name = 'other'


def test_empty_and_unknown(providers):
    assert list(skills.iter_skills()) == []
    with pytest.raises(KeyError, match='not registered'):
        skills.get_skill('missing')


def test_duplicate(providers):
    providers('provider-a', 'provider_a', ['same'])
    providers('provider-b', 'provider_b', ['same'])
    with pytest.raises(ValueError, match='Conflicting.*provider-a, provider-b'):
        list(skills.iter_skills())


@pytest.mark.parametrize('name', ['../escape', '/absolute', 'x\\y', 'a:b', '.', '', 'A', 'con', 'a--b'])
def test_invalid_names(providers, name):
    with pytest.raises(ValueError, match='Invalid skill name'):
        skills.get_skill(name)


def test_bad_registration(providers, tmp_path):
    providers('provider-a', 'provider_a', ['test'])
    ep = tmp_path / 'providers' / 'provider-a-1.2.dist-info' / 'entry_points.txt'
    ep.write_text('[firebird.base.skills]\ntest = provider_a:factory\n')
    with pytest.raises(ValueError, match='package name'):
        list(skills.iter_skills())
    ep.write_text('[firebird.base.skills]\n../escape = provider_a\n')
    with pytest.raises(ValueError, match='Invalid skill name'):
        list(skills.iter_skills())


def test_missing_layout(providers, tmp_path):
    pkg = providers('provider-a', 'provider_a', ['alpha'])
    source = pkg / '.agents' / 'skills' / 'alpha'
    (source / 'SKILL.md').unlink()
    with pytest.raises(FileNotFoundError, match='SKILL.md'):
        skills.install_skill('alpha', tmp_path / 'output')
    (source / 'SKILL.md').mkdir()
    with pytest.raises(FileNotFoundError, match='SKILL.md'):
        skills.install_skill('alpha', tmp_path / 'output')
    assert not (tmp_path / 'output').exists()


def test_recursive_install_and_replace(providers, tmp_path):
    pkg = providers('provider-a', 'provider_a', ['alpha'])
    source = pkg / '.agents' / 'skills' / 'alpha'
    parent = tmp_path / 'new' / 'skills'
    target = skills.install_skill('alpha', parent)
    assert target == parent / 'alpha'
    assert {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()} == {
        p.relative_to(source): p.read_bytes() for p in source.rglob('*') if p.is_file()}
    assert (target / 'empty').is_dir()
    (target / 'obsolete').write_text('old')
    (parent / 'other').mkdir()
    with pytest.raises(FileExistsError):
        skills.install_skill('alpha', parent)
    assert (target / 'obsolete').is_file()
    assert skills.install_skill('alpha', parent, replace=True) == target
    assert not (target / 'obsolete').exists()
    assert (parent / 'other').is_dir()
    assert not target.is_symlink()


@pytest.mark.skipif(os.name != 'posix', reason='Requires POSIX executable permission bits')
def test_install_and_replace_preserve_executable_bits(providers, tmp_path):
    pkg = providers('provider-a', 'provider_a', ['alpha'])
    source = pkg / '.agents' / 'skills' / 'alpha'
    scripts = source / 'scripts'
    scripts.mkdir()
    run = scripts / 'run.sh'
    helper = scripts / 'helper.sh'
    run.write_bytes(b'#!/bin/sh\nexit 0\n')
    helper.write_bytes(b'#!/bin/sh\nexit 0\n')
    run.chmod(0o755)
    helper.chmod(0o644)
    (source / 'SKILL.md').chmod(0o644)

    parent = tmp_path / 'output'
    target = skills.install_skill('alpha', parent)
    assert (target / 'scripts' / 'run.sh').stat().st_mode & 0o111 == 0o111
    assert (target / 'scripts' / 'helper.sh').stat().st_mode & 0o111 == 0
    assert (target / 'SKILL.md').stat().st_mode & 0o111 == 0

    # Replacement applies the source's current executable bits, including
    # clearing previous bits and keeping distinct user/group/other combinations.
    run.chmod(0o644)
    helper.chmod(0o741)
    assert skills.install_skill('alpha', parent, replace=True) == target
    for path in (run, helper, source / 'SKILL.md'):
        copied = target / path.relative_to(source)
        assert copied.read_bytes() == path.read_bytes()
        assert copied.stat().st_mode & 0o111 == path.stat().st_mode & 0o111


def test_generic_traversable_copies_contents(providers, tmp_path, monkeypatch):
    providers('provider-a', 'provider_a', ['alpha'])
    archive_path = tmp_path / 'resources.zip'
    with ZipFile(archive_path, 'w') as archive:
        archive.writestr('alpha/SKILL.md', 'Test skill')
        executable = ZipInfo('alpha/scripts/run.sh')
        executable.create_system = 3  # Unix file attributes in ZIP metadata.
        executable.external_attr = 0o100755 << 16
        archive.writestr(executable, b'#!/bin/sh\nexit 0\n')

    with ZipFile(archive_path) as archive:
        resource = ZipPath(archive, 'alpha/')
        monkeypatch.setattr(skills, '_source', lambda info: resource)
        parent = tmp_path / 'output'
        for replace in (False, True):
            target = skills.install_skill('alpha', parent, replace=replace)
            copied = target / 'scripts' / 'run.sh'
            assert copied.read_bytes() == b'#!/bin/sh\nexit 0\n'
            assert (target / 'SKILL.md').read_text() == 'Test skill'
            if os.name == 'posix':
                assert copied.stat().st_mode & 0o111 == 0


def _symlink(link, target):
    try:
        link.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip('Symbolic links not available')


@pytest.mark.parametrize('dangling', [False, True])
def test_protect_destination_symlink(providers, tmp_path, dangling):
    providers('provider-a', 'provider_a', ['alpha'])
    parent = tmp_path / 'out'
    parent.mkdir()
    external = tmp_path / 'external'
    if not dangling:
        external.mkdir()
        (external / 'keep').write_text('keep')
    target = parent / 'alpha'
    _symlink(target, external)
    for replace in (False, True):
        with pytest.raises(FileExistsError, match='symbolic link'):
            skills.install_skill('alpha', parent, replace=replace)
    assert target.is_symlink()
    assert external.exists() != dangling
    if not dangling:
        assert (external / 'keep').read_text() == 'keep'


def test_protect_source_and_overlap(providers):
    pkg = providers('provider-a', 'provider_a', ['alpha'])
    parent = pkg / '.agents' / 'skills'
    for destination in (parent, parent / 'alpha' / 'child'):
        with pytest.raises(ValueError, match='canonical source'):
            skills.install_skill('alpha', destination, replace=True)
    assert (parent / 'alpha' / 'SKILL.md').is_file()


def test_source_parent_alias(providers, tmp_path):
    pkg = providers('provider-a', 'provider_a', ['alpha'])
    parent = pkg / '.agents' / 'skills'
    alias = tmp_path / 'alias'
    _symlink(alias, parent)
    with pytest.raises(ValueError, match='canonical source'):
        skills.install_skill('alpha', alias, replace=True)
    assert (parent / 'alpha' / 'SKILL.md').is_file()


def test_file_destination_and_invalid_parent(providers, tmp_path):
    providers('provider-a', 'provider_a', ['alpha'])
    parent = tmp_path / 'out'
    parent.mkdir()
    (parent / 'alpha').write_bytes(b'keep')
    with pytest.raises(FileExistsError):
        skills.install_skill('alpha', parent, replace=True)
    with pytest.raises(NotADirectoryError):
        skills.install_skill('alpha', parent / 'alpha' / 'deeper')
    assert (parent / 'alpha').read_bytes() == b'keep'


def test_copy_failure_preserves_existing(providers, tmp_path, monkeypatch):
    providers('provider-a', 'provider_a', ['alpha'])
    parent = tmp_path / 'output'
    target = skills.install_skill('alpha', parent)
    (target / 'keep').write_text('old')

    def fail(*args):
        raise OSError('simulated copy failure')
    monkeypatch.setattr(skills.shutil, 'copyfileobj', fail)
    with pytest.raises(OSError, match='simulated'):
        skills.install_skill('alpha', parent, replace=True)
    assert (target / 'keep').read_text() == 'old'
    assert list(parent.iterdir()) == [target]


def test_publish_failure_restores_old(providers, tmp_path, monkeypatch):
    providers('provider-a', 'provider_a', ['alpha'])
    parent = tmp_path / 'output'
    target = skills.install_skill('alpha', parent)
    (target / 'keep').write_text('old')
    rename = Path.rename

    def fail_candidate(self, destination):
        if self.name == 'new':
            raise OSError('simulated publication failure')
        return rename(self, destination)
    monkeypatch.setattr(Path, 'rename', fail_candidate)
    with pytest.raises(OSError, match='simulated'):
        skills.install_skill('alpha', parent, replace=True)
    assert (target / 'keep').read_text() == 'old'
    assert list(parent.iterdir()) == [target]


def test_restore_failure_retains_backup(providers, tmp_path, monkeypatch):
    providers('provider-a', 'provider_a', ['alpha'])
    parent = tmp_path / 'output'
    target = skills.install_skill('alpha', parent)
    (target / 'keep').write_text('old')
    rename = Path.rename

    def fail_publication_and_restore(self, destination):
        if self.name in ('new', 'previous'):
            raise OSError('simulated rename failure')
        return rename(self, destination)
    monkeypatch.setattr(Path, 'rename', fail_publication_and_restore)
    with pytest.raises(OSError, match='recover from') as exc:
        skills.install_skill('alpha', parent, replace=True)
    backup, = parent.glob('.alpha-*/previous')
    assert str(backup) in str(exc.value)
    assert (backup / 'keep').read_text() == 'old'


def test_source_link_preserves_existing(providers, tmp_path):
    pkg = providers('provider-a', 'provider_a', ['alpha'])
    parent = tmp_path / 'output'
    target = skills.install_skill('alpha', parent)
    source = pkg / '.agents' / 'skills' / 'alpha'
    _symlink(source / 'cycle', source)
    (target / 'keep').write_text('old')
    with pytest.raises(ValueError, match='Linked skill resources'):
        skills.install_skill('alpha', parent, replace=True)
    assert (target / 'keep').read_text() == 'old'


def test_missing_staged_manifest_preserves_existing(providers, tmp_path, monkeypatch):
    providers('provider-a', 'provider_a', ['alpha'])
    parent = tmp_path / 'output'
    target = skills.install_skill('alpha', parent)
    (target / 'keep').write_text('old')
    iterdir = Path.iterdir

    def omit_manifest(self):
        return (child for child in iterdir(self) if child.name != 'SKILL.md')
    monkeypatch.setattr(Path, 'iterdir', omit_manifest)
    with pytest.raises(FileNotFoundError, match='Copied skill.*SKILL.md'):
        skills.install_skill('alpha', parent, replace=True)
    assert (target / 'keep').read_text() == 'old'


def test_destination_link_loop(providers, tmp_path):
    providers('provider-a', 'provider_a', ['alpha'])
    loop = tmp_path / 'loop'
    _symlink(loop, loop)
    with pytest.raises((ValueError, OSError)):
        skills.install_skill('alpha', loop)
    assert loop.is_symlink()


def test_cli(providers, tmp_path, capsys):
    providers('provider-a', 'provider_a', ['alpha', 'beta'])
    assert skills._main(['list']) == 0
    assert capsys.readouterr().out.splitlines() == ['alpha\tprovider-a\t1.2', 'beta\tprovider-a\t1.2']
    assert skills._main(['show', 'beta']) == 0
    assert 'Package: provider_a' in capsys.readouterr().out
    assert skills._main(['show', 'missing']) == 1
    assert 'not registered' in capsys.readouterr().err
    for argv in ([], ['unknown'], ['install', 'out'], ['install', '--all', 'alpha', 'out']):
        with pytest.raises(SystemExit) as exc:
            skills._main(argv)
        assert exc.value.code == 2
    parent = tmp_path / 'out'
    assert skills._main(['install', 'beta', str(parent)]) == 0
    assert skills._main(['install', '--all', str(parent)]) == 1
    assert not (parent / 'alpha').exists()  # Collision checked before copying.
    assert skills._main(['install', '--all', str(parent), '--replace']) == 0
    assert {p.name for p in parent.iterdir()} == {'alpha', 'beta'}


def test_module_entry_point():
    result = subprocess.run([sys.executable, '-m', 'firebird.base.skills', '--help'],
                            capture_output=True, text=True, check=True)
    assert '{list,show,install}' in result.stdout
