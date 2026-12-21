"""Synchronize and qualify the first-party embedded skills for a package release.

This developer tool uses YAML only for canonical skill front matter. The runtime
installer is independent of it.
"""

from __future__ import annotations

import argparse
import configparser
import json
import re
import runpy
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import venv
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile

import yaml
from yaml.nodes import MappingNode, Node, ScalarNode

GROUP = 'firebird.base.skills'
ROOT = Path(__file__).resolve().parents[1]


def project(root: Path) -> tuple[str, str, dict[str, str]]:
    config = tomllib.loads((root / 'pyproject.toml').read_text(encoding='utf-8'))
    provider = config['project']['name']
    version = runpy.run_path(str(root / config['tool']['hatch']['version']['path']))['__version__']
    entries = config['project']['entry-points'][GROUP]
    if not entries:
        raise ValueError('No embedded skills registered')
    return provider, version, entries


def skill_prefix(name: str, package: str) -> str:
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
        raise ValueError(f'Invalid skill name {name!r}')
    if not all(part.isidentifier() for part in package.split('.')):
        raise ValueError(f'Invalid skill provider package {package!r}')
    return f'{package.replace(".", "/")}/.agents/skills/{name}/'


def field(node: Node | None, key: str, label: str) -> Node:
    if not isinstance(node, MappingNode):
        raise ValueError(f'{label}: expected a mapping containing {key!r}')
    values = [value for k, value in node.value if isinstance(k, ScalarNode) and k.value == key]
    if len(values) != 1:
        raise ValueError(f'{label}: expected exactly one {key!r} field')
    return values[0]


def text_field(node: Node | None, key: str, label: str) -> ScalarNode:
    value = field(node, key, label)
    if not isinstance(value, ScalarNode) or value.tag != 'tag:yaml.org,2002:str':
        raise ValueError(f'{label}: {key!r} must be a YAML string')
    return value


def version_field(body: str, name: str, provider: str, label: str) -> tuple[int, ScalarNode]:
    lines = body.splitlines(keepends=True)
    if not lines or lines[0].strip() != '---':
        raise ValueError(f'{label}: missing front matter')
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == '---'), None)
    if end is None:
        raise ValueError(f'{label}: missing closing front matter delimiter')
    node = yaml.compose(''.join(lines[1:end]), Loader=yaml.SafeLoader)
    actual_name = text_field(node, 'name', label).value
    if actual_name != name:
        raise ValueError(f'{label}: expected skill name {name!r}, found {actual_name!r}')
    metadata = field(node, 'metadata', label)
    actual_provider = text_field(metadata, 'provider', label).value
    if actual_provider != provider:
        raise ValueError(f'{label}: expected metadata.provider {provider!r}, found {actual_provider!r}')
    return len(lines[0]), text_field(metadata, 'provider-version', label)


def source_skills(root: Path, *, sync: bool = False) -> tuple[str, str, dict[str, str], dict[str, bytes]]:
    provider, version, entries = project(root)
    expected = {}
    updates = []
    src = root / 'src'
    for name, package in sorted(entries.items()):
        prefix = skill_prefix(name, package)
        directory = src / prefix
        manifest = directory / 'SKILL.md'
        if not directory.resolve().is_relative_to(src.resolve()):
            raise ValueError(f'Skill escapes source directory: {directory}')
        if directory.name != name or directory.is_symlink() or manifest.is_symlink() or not manifest.is_file():
            raise ValueError(f'{name}: missing canonical SKILL.md at {manifest}')
        data = manifest.read_bytes()
        body = data.decode('utf-8')
        offset, node = version_field(body, name, provider, str(manifest))
        if node.value != version:
            if not sync:
                raise ValueError(f'{manifest}: stale metadata.provider-version {node.value!r}; expected {version!r}')
            start = offset + node.start_mark.index
            end = offset + node.end_mark.index
            # Replace only the declared scalar, leaving the rest of SKILL.md intact.
            updated = body[:start] + json.dumps(version) + body[end:]
            _, verified = version_field(updated, name, provider, str(manifest))
            if verified.value != version:
                raise ValueError(f'{manifest}: could not synchronize provider-version')
            data = updated.encode('utf-8')
            updates.append((manifest, data))
        expected.update({path.relative_to(src).as_posix(): path.read_bytes()
                         for path in directory.rglob('*') if path.is_file()})
        expected[manifest.relative_to(src).as_posix()] = data
    for manifest, body in updates:
        manifest.write_bytes(body)
        print(f'Updated {manifest.relative_to(root)} to {version}')  # noqa: T201
    if sync:
        print(f'Canonical skill metadata aligned with {provider} {version}')  # noqa: T201
    return provider, version, entries, expected


def compare(expected: dict[str, bytes], actual: dict[str, bytes], label: str) -> None:
    if actual != expected:
        missing = sorted(expected.keys() - actual.keys())
        extra = sorted(actual.keys() - expected.keys())
        changed = sorted(name for name in expected.keys() & actual.keys() if expected[name] != actual[name])
        raise ValueError(f'{label}: skill contents differ (missing={missing}, extra={extra}, changed={changed})')


def check_distribution(data: bytes, provider: str, version: str, label: str) -> None:
    info = BytesParser().parsebytes(data)
    if info['Name'] != provider or info['Version'] != version:
        raise ValueError(f'{label}: expected {provider} {version}, found {info["Name"]} {info["Version"]}')


def check_wheel(wheel: Path, provider: str, version: str, entries: dict[str, str],
                expected: dict[str, bytes]) -> None:
    prefixes = tuple(skill_prefix(name, package) for name, package in entries.items())
    with ZipFile(wheel) as archive:
        names = archive.namelist()
        metadata, = [name for name in names if name.endswith('.dist-info/METADATA')]
        check_distribution(archive.read(metadata), provider, version, str(wheel))
        config = configparser.ConfigParser(interpolation=None)
        config.optionxform = str
        config.read_string(archive.read(metadata.removesuffix('METADATA') + 'entry_points.txt').decode('utf-8'))
        if GROUP not in config or dict(config[GROUP]) != entries:
            raise ValueError(f'{wheel}: embedded skill registrations differ from pyproject.toml')
        compare(expected, {name: archive.read(name) for name in names
                           if name.startswith(prefixes) and not name.endswith('/')}, str(wheel))
    print(f'Qualified {wheel.name}: {len(expected)} skill files')  # noqa: T201


def extract_sdist(sdist: Path, destination: Path, provider: str, version: str,
                  entries: dict[str, str], expected: dict[str, bytes]) -> Path:
    with tarfile.open(sdist) as archive:
        names = archive.getnames()
        base, = {name.split('/', 1)[0] for name in names}
        check_distribution(archive.extractfile(f'{base}/PKG-INFO').read(), provider, version, str(sdist))
        src = f'{base}/src/'
        prefixes = tuple(src + skill_prefix(name, package) for name, package in entries.items())
        compare(expected, {name.removeprefix(src): archive.extractfile(name).read() for name in names
                           if name.startswith(prefixes) and archive.getmember(name).isfile()}, str(sdist))
        archive.extractall(destination, filter='data')
    extracted = destination / base
    if project(extracted) != (provider, version, entries):
        raise ValueError(f'{sdist}: release metadata or registrations differ from canonical source')
    print(f'Qualified {sdist.name}: {len(expected)} skill files')  # noqa: T201
    return extracted


def check_installation(wheel: Path, destination: Path, provider: str, version: str,
                       entries: dict[str, str], expected: dict[str, bytes]) -> None:
    environment = destination / 'consumer'
    venv.EnvBuilder(with_pip=True).create(environment)
    python = environment / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
    # The skill subsystem is standard-library-only. Install the candidate without
    # resolving its unrelated application dependency, and keep qualification offline.
    subprocess.run([str(python), '-I', '-m', 'pip', 'install', '--no-index', '--no-deps', str(wheel)],  # noqa: S603
                   cwd=destination, check=True)
    installed = destination / 'installed'
    code = """import json, sys
from dataclasses import asdict
from firebird.base.skills import iter_skills, install_skill
infos = list(iter_skills())
for info in infos:
    install_skill(info.name, sys.argv[1])
print(json.dumps([asdict(info) for info in infos]))
"""
    result = subprocess.run([str(python), '-I', '-c', code, str(installed)], cwd=destination,  # noqa: S603
                            check=True, capture_output=True, text=True)
    infos = [{'name': name, 'package': package, 'distribution': provider, 'version': version}
             for name, package in sorted(entries.items())]
    if json.loads(result.stdout) != infos:
        raise ValueError('Installed wheel discovery metadata differs from release metadata')
    files = {}
    for name, package in entries.items():
        directory = installed / name
        prefix = skill_prefix(name, package)
        files.update({prefix + path.relative_to(directory).as_posix(): path.read_bytes()
                      for path in directory.rglob('*') if path.is_file()})
    compare(expected, files, 'Installed wheel skill copies')
    print(f'Qualified installed copies: {len(expected)} skill files from {provider} {version}')  # noqa: T201


def qualify(root: Path, wheel: Path, sdist: Path) -> None:
    provider, version, entries, expected = source_skills(root)
    check_wheel(wheel, provider, version, entries, expected)
    with tempfile.TemporaryDirectory(prefix='skill-release-') as temp:
        work = Path(temp)
        extracted = extract_sdist(sdist, work, provider, version, entries, expected)
        rebuilt = work / 'rebuilt'
        subprocess.run([sys.executable, '-m', 'hatchling', 'build', '-t', 'wheel', '-d', str(rebuilt)],  # noqa: S603
                       cwd=extracted, check=True)
        rebuilt_wheel, = rebuilt.glob('*.whl')
        check_wheel(rebuilt_wheel, provider, version, entries, expected)
        check_installation(wheel, work, provider, version, entries, expected)
    print(f'Skill release qualification passed for {provider} {version}')  # noqa: T201


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('sync', help='Update canonical provider-version fields from the package version')
    check = commands.add_parser('check', help='Qualify a candidate wheel and source distribution')
    check.add_argument('wheel', type=Path)
    check.add_argument('sdist', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'sync':
            source_skills(ROOT, sync=True)
        else:
            qualify(ROOT, args.wheel.resolve(), args.sdist.resolve())
    except (ValueError, KeyError, OSError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        print(f'Skill release {args.command} failed: {exc}', file=sys.stderr)  # noqa: T201
        if isinstance(exc, subprocess.CalledProcessError) and exc.stderr:
            print(exc.stderr, file=sys.stderr)  # noqa: T201
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
