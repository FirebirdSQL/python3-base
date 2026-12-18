#!/usr/bin/env python3
"""Inspect and validate a project's Markdown development backlog.

Requires Python 3.11 or later and uses only the standard library. Read the
backlog and component configuration from the repository containing this script, or from
the repository selected with --root.
"""

# ruff: noqa: T201 - This command-line tool prints results and diagnostics.

from __future__ import annotations

import argparse
import heapq
import json
import os
import posixpath
import re
import sys
import tempfile
import tomllib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ENTRY = re.compile(r"^## ([0-9]{3,}) — (\S.*)$", re.MULTILINE)
FIELD = re.compile(r"^- ([A-Za-z][A-Za-z ]+): (.+)$")
REQUIRED = (
    'Type', 'Component', 'Specification', 'Target release', 'Release role',
    'Strategic priority', 'Planning maturity', 'Execution status',
    'Dependencies', 'Effort', 'Architectural impact', 'Source',
)
CHOICES = {
    'Type': {'Feature', 'Task', 'Investigation'},
    'Release role': {'Required', 'Target', 'Optional'},
    'Planning maturity': {'Identified', 'Researching', 'Defined', 'Specified', 'Approved'},
    'Execution status': {'Not started', 'In progress', 'Implemented', 'Accepted',
                         'Released', 'Cancelled', 'Superseded'},
    'Effort': {'XS', 'S', 'M', 'L', 'XL', 'Unknown'},
    'Architectural impact': {'None', 'Local', 'Core', 'Public contract'},
}
CLOSED = {'Released', 'Cancelled', 'Superseded'}
MAX_PRIORITY = 100
# SemVer 2.0.0, ASCII digits; prerelease numeric identifiers cannot have leading zeroes.
VERSION_NUMBER = r'(?:0|[1-9][0-9]*)'
PRERELEASE_ID = rf'(?:{VERSION_NUMBER}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)'
SEMVER = re.compile(
    rf'{VERSION_NUMBER}\.{VERSION_NUMBER}\.{VERSION_NUMBER}'
    rf'(?:-{PRERELEASE_ID}(?:\.{PRERELEASE_ID})*)?'
    r'(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?'
)
LEGACY_RELEASE = re.compile(r'[0-9]{4}-(?:0[1-9]|1[0-2])')


def valid_target(value: str) -> bool:
    return value == 'Unscheduled' or SEMVER.fullmatch(value) is not None

SPEC = re.compile(
    r'^development/(?:archive/)?(?:features|tasks)/'
    r'[a-z0-9][a-z0-9_-]*(?:\.[a-z0-9][a-z0-9_-]*)*\.md$'
)
SPEC_STATUS = re.compile(r'^- \*\*Status:\*\* (.+)$')
SPEC_LIFECYCLE = {'Draft', 'Approved', 'In progress', 'Implemented', 'Accepted', 'Superseded'}
APPROVAL_EVIDENCE = {'Approved', 'In progress', 'Implemented', 'Accepted'}


@dataclass(frozen=True)
class Item:
    identifier: str
    name: str
    fields: dict[str, str]
    scope: str
    original: str
    file: Path
    line: int
    archived: bool

    @property
    def dependencies(self) -> tuple[str, ...]:
        raw = self.fields.get('Dependencies', 'None')
        return () if raw == 'None' else tuple(v.strip() for v in raw.split(','))

    @property
    def priority(self) -> int:
        try:
            return int(self.fields.get('Strategic priority', '0'))
        except ValueError:
            return 0


class BacklogError(Exception):
    pass


def load_components(root: Path) -> set[str]:
    path = root / 'development/backlog.toml'
    legacy = root / 'pyproject.toml'
    setting = 'components'
    try:
        if path.exists():
            config = tomllib.loads(path.read_text(encoding='utf-8'))
            if legacy.exists():
                old = tomllib.loads(legacy.read_text(encoding='utf-8'))
                if 'backlog' in old.get('tool', {}).get('dev-workflow', {}):
                    raise BacklogError('Conflicting component configuration in backlog.toml and pyproject.toml')
            components = config['components']
        else:
            path = legacy
            setting = 'tool.dev-workflow.backlog.components'
            config = tomllib.loads(path.read_text(encoding='utf-8'))
            components = config['tool']['dev-workflow']['backlog']['components']
    except (OSError, UnicodeError, tomllib.TOMLDecodeError, KeyError, TypeError) as error:
        raise BacklogError(f'Cannot load {setting} from {path}: {error}') from error

    if not isinstance(components, list) or not components or any(
        not isinstance(name, str) or name != name.strip() or len(name.splitlines()) != 1
        for name in components
    ):
        raise BacklogError(f'{path}: {setting} must be a nonempty array of nonblank, '
                           'single-line strings without surrounding whitespace')
    allowed = set(components)
    if len(allowed) != len(components):
        raise BacklogError(f'{path}: {setting} contains duplicate component names')
    return allowed


def specification_paths(raw: str) -> tuple[str, ...]:
    """Return paths in field order, rejecting malformed list syntax."""
    if raw == 'NOT REQUIRED':
        return ()
    paths = tuple(part.strip() for part in raw.split(';'))
    if raw != raw.strip() or not all(paths):
        raise BacklogError('Specification must contain nonempty paths separated by semicolons')
    if 'NOT REQUIRED' in paths:
        raise BacklogError('NOT REQUIRED must be the entire Specification field')
    return paths


def specification_status(path: Path) -> str:
    """Read the single Status item in a task/feature header."""
    statuses: list[str] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if re.match(r'^##(?:\s|$)', line):
            break
        if line.startswith('- **Status'):
            match = SPEC_STATUS.fullmatch(line)
            if match is None:
                raise BacklogError('malformed Status header (expected - **Status:** Value)')
            statuses.append(match.group(1))
    if not statuses:
        raise BacklogError('missing Status header before first section')
    if len(statuses) != 1:
        raise BacklogError('duplicate Status headers before first section')
    if statuses[0] not in SPEC_LIFECYCLE:
        raise BacklogError(f'invalid Status {statuses[0]!r}')
    return statuses[0]


def linked_specifications(root: Path, item: Item) -> tuple[tuple[str, ...], dict[str, str], list[str]]:
    """Inspect linked files without requiring proposed paths to exist."""
    raw = item.fields.get('Specification', '')
    if raw == 'NOT REQUIRED':
        return (), {}, []
    try:
        paths = specification_paths(raw)
    except BacklogError as error:
        return (), {}, [str(error)]
    statuses: dict[str, str] = {}
    errors: list[str] = []
    for spec in paths:
        if not SPEC.fullmatch(spec):
            errors.append(f'invalid Specification path: {spec!r}')
            continue
        path = root / spec
        if path.is_file():
            try:
                statuses[spec] = specification_status(path)
            except (BacklogError, OSError, UnicodeError) as error:
                errors.append(f'{spec}: {error}')
    return paths, statuses, errors


def read_backlog(root: Path, replacement: str | None = None,
                 archive_replacement: str | None = None) -> tuple[dict[str, Item], list[str]]:
    records: dict[str, Item] = {}
    errors: list[str] = []
    for archived, rel in ((False, 'development/backlog.md'),
                          (True, 'development/backlog_archive.md')):
        path = root / rel
        if not path.is_file():
            errors.append(f'Missing file: {rel}')
            continue
        proposed = archive_replacement if archived else replacement
        data = proposed.replace('\r\n', '\n') if proposed is not None else path.read_text(encoding='utf-8')
        # Fenced example entries are not real records. Mask fenced blocks while
        # preserving character offsets and line count for slicing and diagnostics.
        visible = []
        fenced = False
        for line in data.splitlines(keepends=True):
            fence_line = line.lstrip().startswith('```')
            if fence_line:
                fenced = not fenced
            visible.append(''.join('\n' if char == '\n' else ' ' for char in line)
                           if fence_line or fenced else line)
        masked = ''.join(visible)
        matches = list(ENTRY.finditer(masked))
        previous_id: str | None = None
        for i, match in enumerate(matches):
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(data)
            # An item continues to the end of its file; no headings other than
            # entry headings are allowed below the first actual entry.
            raw = data[start:end].rstrip() + '\n'
            identifier, name = match.groups()
            line_no = data.count('\n', 0, start) + 1
            location = f'{rel}:{line_no}'
            if previous_id is not None and int(identifier) <= int(previous_id):
                errors.append(f'{location}: ID {identifier} must follow {previous_id} in ascending numerical order')
            previous_id = identifier
            if identifier in records:
                errors.append(f'{location}: duplicate ID {identifier} (first: {records[identifier].file})')
                continue
            fields: dict[str, str] = {}
            lines = raw.splitlines()
            scope_start = None
            for n, line in enumerate(lines[1:], 1):
                if line == 'Scope:':
                    scope_start = n + 1
                    break
                if line.startswith('- '):
                    field_match = FIELD.fullmatch(line)
                    if not field_match:
                        errors.append(f'{location}: malformed field {line!r}')
                        continue
                    key, value = field_match.groups()
                    if key in fields:
                        errors.append(f'{location}: duplicate field {key}')
                    fields[key] = value if key == 'Specification' else value.strip()
                elif line.strip() and not line.startswith('<!--'):
                    errors.append(f'{location}: unexpected content before Scope: {line!r}')
            if scope_start is None:
                errors.append(f'{location}: missing Scope:')
                scope = ''
            else:
                scope = '\n'.join(lines[scope_start:]).strip()
            records[identifier] = Item(identifier, name, fields, scope, raw, path, line_no, archived)
    return records, errors


def validate(root: Path, records: dict[str, Item], errors: list[str],
             choices: dict[str, set[str]]) -> list[str]:
    errors = list(errors)
    specifications: dict[str, Item] = {}
    numeric_ids: dict[int, str] = {}
    for key, item in records.items():
        loc = f'{item.file.relative_to(root)}:{item.line} ({key})'
        number = int(key)
        if number in numeric_ids:
            errors.append(f'{loc}: numeric ID duplicates {numeric_ids[number]}')
        numeric_ids[number] = key
        for field in REQUIRED:
            if field not in item.fields:
                errors.append(f'{loc}: missing {field}')
        for field in item.fields:
            if field not in REQUIRED and field != 'Released in':
                errors.append(f'{loc}: unknown field {field}')
        for field, accepted in choices.items():
            if field in item.fields and item.fields[field] not in accepted:
                errors.append(f'{loc}: invalid {field}: {item.fields[field]!r}')
        target = item.fields.get('Target release', '')
        if not valid_target(target):
            errors.append(f'{loc}: invalid Target release {target!r}; use SemVer or Unscheduled')
        released = item.fields.get('Released in')
        if item.archived and item.fields.get('Execution status') == 'Released':
            if released is None or not SEMVER.fullmatch(released):
                errors.append(f'{loc}: Released requires Released in (actual SemVer version)')
        elif released is not None:
            errors.append(f'{loc}: Released in is allowed only for archived Released entries')
        spec = item.fields.get('Specification', '')
        paths, statuses, spec_errors = linked_specifications(root, item)
        errors.extend(f'{loc}: {error}' for error in spec_errors)
        # Check duplicates even for an otherwise invalid path, as with the
        # previous single-path validator. Valid paths cannot contain traversal.
        for path in paths:
            normalized_spec = posixpath.normpath(path)
            if normalized_spec in specifications:
                first = specifications[normalized_spec]
                errors.append(f'{loc}: duplicate Specification path {path!r} '
                              f'(first: {first.file.relative_to(root)}:{first.line} ({first.identifier}))')
            else:
                specifications[normalized_spec] = item
            if item.fields.get('Type') == 'Feature' and path.startswith(
                ('development/tasks/', 'development/archive/tasks/')
            ):
                errors.append(f'{loc}: Feature must use development/features/ or development/archive/features/')
            if item.fields.get('Type') == 'Task' and path.startswith(
                ('development/features/', 'development/archive/features/')
            ):
                errors.append(f'{loc}: Task must use development/tasks/ or development/archive/tasks/')
        planning = item.fields.get('Planning maturity')
        status = item.fields.get('Execution status')
        if not item.archived:
            if spec != 'NOT REQUIRED' and planning == 'Specified' and not statuses:
                errors.append(f'{loc}: Planning maturity: Specified requires at least one existing '
                              'linked specification with valid Status metadata')
            if spec != 'NOT REQUIRED' and planning == 'Approved' and not (
                APPROVAL_EVIDENCE & set(statuses.values())
            ):
                errors.append(f'{loc}: Planning maturity: Approved requires at least one existing '
                              'linked specification with Status: Approved or later (excluding Superseded)')
            if status in {'In progress', 'Implemented', 'Accepted'} and planning != 'Approved':
                errors.append(f'{loc}: Execution status: {status} requires Planning maturity: Approved')
            if status == 'Accepted' and spec != 'NOT REQUIRED':
                unaccepted = [path for path in paths if statuses.get(path) != 'Accepted']
                if unaccepted:
                    errors.append(f'{loc}: Execution status: Accepted requires every linked specification '
                                  f'to exist with Status: Accepted: {", ".join(unaccepted)}')
        try:
            priority = int(item.fields.get('Strategic priority', ''))
            if not 1 <= priority <= MAX_PRIORITY:
                raise ValueError
        except ValueError:
            errors.append(f'{loc}: Strategic priority must be 1..100')
        if not item.fields.get('Source', '').strip():
            errors.append(f'{loc}: empty Source')
        if not item.scope:
            errors.append(f'{loc}: empty Scope')
        if item.archived and status not in CLOSED:
            errors.append(f'{loc}: archive item must be Released, Cancelled, or Superseded')
        if not item.archived and status in CLOSED:
            errors.append(f'{loc}: closed item belongs in backlog_archive.md')
        if len(set(item.dependencies)) != len(item.dependencies):
            errors.append(f'{loc}: duplicate dependency')
        for dependency in item.dependencies:
            if not re.fullmatch(r'[0-9]{3,}', dependency):
                errors.append(f'{loc}: malformed dependency ID {dependency!r}')
            elif dependency == key:
                errors.append(f'{loc}: self dependency')
            elif dependency not in records:
                errors.append(f'{loc}: missing dependency {dependency}')

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(key: str, path: list[str]) -> None:
        if key in visited:
            return
        if key in visiting:
            errors.append('Dependency cycle: ' + ' -> '.join([*path, key]))
            return
        visiting.add(key)
        for dep in records[key].dependencies:
            if dep in records:
                visit(dep, [*path, key])
        visiting.remove(key)
        visited.add(key)

    for key in records:
        visit(key, [])
    return errors


def ordered(ids: set[str], records: dict[str, Item]) -> list[str]:
    # Topological priority ordering within the selected subset. Dependencies
    # outside the subset do not become output rows.
    indegree = dict.fromkeys(ids, 0)
    children: dict[str, list[str]] = {key: [] for key in ids}
    for key in ids:
        for dep in records[key].dependencies:
            if dep in ids:
                indegree[key] += 1
                children[dep].append(key)
    # A prerequisite inherits the highest priority of selected items it unlocks.
    # This avoids scheduling unrelated medium-priority work before a low-priority
    # prerequisite of a high-priority target. The stored priority is unchanged.
    effective: dict[str, int] = {}

    def priority_for(key: str) -> int:
        if key not in effective:
            effective[key] = max([records[key].priority] + [priority_for(child) for child in children[key]])
        return effective[key]

    for key in ids:
        priority_for(key)
    ready = [(-effective[key], int(key), key) for key in ids if indegree[key] == 0]
    heapq.heapify(ready)
    result: list[str] = []
    while ready:
        _, _, key = heapq.heappop(ready)
        result.append(key)
        for child in children[key]:
            indegree[child] -= 1
            if indegree[child] == 0:
                heapq.heappush(ready, (-effective[child], int(child), child))
    if len(result) != len(ids):
        raise BacklogError('dependency cycle prevents ordering')
    return result


def get_dependencies(ids: list[str], records: dict[str, Item]) -> set[str]:
    found: set[str] = set()
    def visit(key: str) -> None:
        if key in found:
            return
        found.add(key)
        for dep in records[key].dependencies:
            visit(dep)
    for key in ids:
        visit(key)
    return found


def print_table(ids: list[str], records: dict[str, Item]) -> None:
    print('| ID | Target | Target release | Released in | Priority | Planning | Execution | Dependencies |')
    print('| --- | --- | --- | --- | ---: | --- | --- | --- |')
    for key in ids:
        item = records[key]
        fields = item.fields
        print('| ' + ' | '.join((key, item.name.replace('|', '\\|'),
             fields.get('Target release', ''), fields.get('Released in', '—'), str(item.priority),
             fields.get('Planning maturity', ''), fields.get('Execution status', ''),
             ', '.join(item.dependencies) or '—')) + ' |')


def update(root: Path, records: dict[str, Item], action: str, identifier: str,
           choices: dict[str, set[str]], release: str | None = None) -> int:
    if action == 'Release':
        if release is None or not SEMVER.fullmatch(release):
            print('ERROR: Release requires --release MAJOR.MINOR.PATCH (actual SemVer version)', file=sys.stderr)
            return 1
    elif release is not None:
        print('ERROR: --release is only valid for Release', file=sys.stderr)
        return 1
    item = records.get(identifier)
    if item is None:
        print(f'ERROR: Unknown ID: {identifier}', file=sys.stderr)
        return 2
    if item.archived:
        if action == 'Release' and item.fields.get('Execution status') == 'Released':
            if release != item.fields.get('Released in'):
                print('ERROR: Archived actual release differs; no change.', file=sys.stderr)
                return 1
            errors = validate(root, records, [], choices)
            if errors:
                for error in errors:
                    print(f'ERROR: {error}', file=sys.stderr)
                return 1
            print(f'{identifier} — {item.name}\nAction: Release\nExecution status: Released -> Released')
            print('Already applied; no change.')
            return 0
        print(f'ERROR: {identifier} is archived', file=sys.stderr)
        return 2
    field = 'Planning maturity' if action == 'Approve' else 'Execution status'
    old = item.fields[field]
    new = {'Approve': 'Approved', 'Start': 'In progress', 'Accept': 'Accepted',
           'Release': 'Released'}[action]
    print(f'{identifier} — {item.name}\nAction: {action}\n{field}: {old} -> {new}')
    if old == new:
        errors = validate(root, records, [], choices)
        if errors:
            for error in errors:
                print(f'ERROR: {error}', file=sys.stderr)
            print('Stored backlog state is invalid; no change.', file=sys.stderr)
            return 1
        print('Already applied; no change.')
        return 0
    if action == 'Start' and old != 'Not started':
        print('ERROR: Start requires Execution status: Not started', file=sys.stderr)
        return 1
    if action == 'Start' and item.fields['Planning maturity'] != 'Approved':
        print('ERROR: Start requires Planning maturity: Approved', file=sys.stderr)
        return 1
    if action == 'Accept' and old != 'Implemented':
        print('ERROR: Accept requires Execution status: Implemented', file=sys.stderr)
        return 1
    if action == 'Release' and old != 'Accepted':
        print('ERROR: Release requires Execution status: Accepted', file=sys.stderr)
        return 1
    if action == 'Accept' and item.fields['Planning maturity'] != 'Approved':
        print('ERROR: Accept requires Planning maturity: Approved', file=sys.stderr)
        return 1
    if action in {'Approve', 'Accept'} and item.fields.get('Specification') != 'NOT REQUIRED':
        paths, statuses, errors = linked_specifications(root, item)
        if action == 'Approve' and not (APPROVAL_EVIDENCE & set(statuses.values())):
            errors.append('Approve requires at least one existing linked specification with '
                          'Status: Approved or later (excluding Superseded)')
        if action == 'Accept':
            unaccepted = [path for path in paths if statuses.get(path) != 'Accepted']
            if unaccepted:
                errors.append('Accept requires every linked specification to exist with '
                              f'Status: Accepted: {", ".join(unaccepted)}')
        if errors:
            for error in errors:
                print(f'ERROR: {error}', file=sys.stderr)
            return 1
    errors = validate(root, records, [], choices)
    if errors:
        for error in errors:
            print(f'ERROR: {error}', file=sys.stderr)
        print('Stored backlog state is invalid; no change.', file=sys.stderr)
        return 1
    if action == 'Release':
        print(f"Target release: {item.fields['Target release']} (preserved); Released in: {release}")
    try:
        answer = input('Confirm update? [y/N] ')
    except (EOFError, KeyboardInterrupt):
        print('\nCancelled; no change.')
        return 1
    if answer.strip().lower() not in {'y', 'yes'}:
        print('Declined; no change.')
        return 1
    path = root / 'development/backlog.md'
    original = path.read_bytes()
    contents = original.decode('utf-8')
    matches = list(ENTRY.finditer(contents))
    target = next(match for match in matches if match.group(1) == identifier
                  and contents.count('\n', 0, match.start()) + 1 == item.line)
    start = target.start()
    next_entry = ENTRY.search(contents, target.end())
    end = next_entry.start() if next_entry else len(contents)
    section = contents[start:end]
    line = re.compile(rf'(?m)^- {re.escape(field)}: {re.escape(old)}(\r?\n)')
    if len(line.findall(section)) != 1:
        print(f'ERROR: Cannot locate unique {field} field in {identifier}', file=sys.stderr)
        return 1
    revised = line.sub(lambda match: f'- {field}: {new}{match.group(1)}', section, count=1)
    archive_path = root / 'development/backlog_archive.md'
    archive_original = b''
    archive_proposed: str | None = None
    if action == 'Release':
        revised = re.sub(r'(?m)^(- Target release: [^\r\n]+)(\r?\n)',
                         lambda m: f'{m[1]}{m[2]}- Released in: {release}{m[2]}',
                         revised, count=1)
        proposed = contents[:start] + contents[end:]
        archive_original = archive_path.read_bytes()
        archive_contents = archive_original.decode('utf-8')
        later = min((archived_item for archived_item in records.values()
                     if archived_item.archived and int(archived_item.identifier) > int(identifier)),
                    key=lambda archived_item: int(archived_item.identifier), default=None)
        archive_lines = archive_contents.splitlines(keepends=True)
        insert = (sum(map(len, archive_lines[:later.line - 1]))
                  if later is not None else len(archive_contents))
        archive_proposed = (archive_contents[:insert] + revised.rstrip() + '\n\n'
                            + archive_contents[insert:])
    else:
        proposed = contents[:start] + revised + contents[end:]
    candidate, parse_errors = read_backlog(root, proposed, archive_proposed)
    errors = validate(root, candidate, parse_errors, choices)
    if errors:
        for error in errors:
            print(f'ERROR: {error}', file=sys.stderr)
        print('Update failed validation; no change.', file=sys.stderr)
        return 1
    temp_paths: list[Path] = []

    def prepare_write(destination: Path, data: bytes) -> Path:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.backlog-', delete=False) as stream:
            temporary = Path(stream.name)
            temp_paths.append(temporary)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, destination.stat().st_mode)
        return temporary

    try:
        active_temp = prepare_write(path, proposed.encode('utf-8'))
        if archive_proposed is not None:
            archive_temp = prepare_write(archive_path, archive_proposed.encode('utf-8'))
            archive_backup = prepare_write(archive_path, archive_original)
            os.replace(archive_temp, archive_path)
            try:
                os.replace(active_temp, path)
            except OSError:
                os.replace(archive_backup, archive_path)
                raise
        else:
            os.replace(active_temp, path)
    except OSError as error:
        print(f'ERROR: Could not write backlog: {error}', file=sys.stderr)
        return 1
    finally:
        for temp_path in temp_paths:
            temp_path.unlink(missing_ok=True)
    print('Updated successfully.')
    return 0


SATISFIED = {'Accepted', 'Released'}


def blockers(item: Item, records: dict[str, Item]) -> list[str]:
    prerequisites = get_dependencies([item.identifier], records) - {item.identifier}
    return sorted((key for key in prerequisites
                   if records[key].fields['Execution status'] not in SATISFIED), key=int)


def new_id(records: dict[str, Item]) -> str:
    return f'{max(map(int, records), default=0) + 1:03d}'


def item_data(item: Item, root: Path, records: dict[str, Item]) -> dict:
    return {'id': item.identifier, 'name': item.name, 'fields': item.fields,
            'scope': item.scope, 'dependencies': list(item.dependencies),
            'blockers': blockers(item, records), 'archived': item.archived,
            'file': item.file.relative_to(root).as_posix(), 'line': item.line}


def emit_items(ids: list[str], root: Path, records: dict[str, Item], as_json: bool,
               *, detailed: bool = False) -> None:
    if as_json:
        print(json.dumps([item_data(records[key], root, records) for key in ids],
                         ensure_ascii=False, indent=2))
    elif detailed:
        for key in ids:
            print(records[key].original.rstrip())
            print()
    else:
        print_table(ids, records)


def prompt(label: str, default: str = '') -> str:
    value = input(f'{label}' + (f' [{default}]' if default else '') + ': ').strip()
    return value or default


def create_item(root: Path, records: dict[str, Item], choices: dict[str, set[str]]) -> int:
    """Create an Identified target, optionally with a Draft specification."""
    active = root / 'development/backlog.md'
    archive = root / 'development/backlog_archive.md'
    if active.is_symlink() or archive.is_symlink():
        raise BacklogError('Refusing to edit a symlinked backlog')
    original = active.read_bytes()
    archived = archive.read_bytes()
    # Do not silently use a stale ID or dependency graph.
    current, errors = read_backlog(root)
    if errors or current != records:
        raise BacklogError('Backlog changed; retry from current state')
    identifier = new_id(records)
    name = prompt('Target name')
    kind = prompt('Type (Feature, Task, Investigation)', 'Task')
    components = sorted(choices['Component'])
    component = prompt(f'Component ({", ".join(components)})',
                       components[0] if len(components) == 1 else '')
    slug = re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')[:64] or 'target'
    folder = 'features' if kind == 'Feature' else 'tasks'
    proposed_spec = f'development/{folder}/{identifier}_{slug}.md'
    spec = prompt('Specification path (or NOT REQUIRED, subject to Owner approval)', proposed_spec)
    scope = prompt('Scope (one paragraph)')
    source = prompt('Source (decision/document)')
    fields = {
        'Type': kind, 'Component': component, 'Specification': spec,
        'Target release': prompt('Target release (SemVer or Unscheduled)', 'Unscheduled'),
        'Release role': prompt('Release role (Required, Target, Optional)', 'Target'),
        'Strategic priority': prompt('Strategic priority (1-100)', '50'),
        'Planning maturity': 'Identified', 'Execution status': 'Not started',
        'Dependencies': prompt('Hard dependency IDs (comma-separated or None)', 'None'),
        'Effort': prompt('Effort (XS, S, M, L, XL, Unknown)', 'Unknown'),
        'Architectural impact': prompt('Architectural impact (None, Local, Core, Public contract)', 'None'),
        'Source': source,
    }
    if not name or not scope or not source or not component:
        raise BacklogError('Name, scope, source and component are required')
    if any(not value or len(value.splitlines()) != 1 for value in fields.values()):
        raise BacklogError('Fields must be nonempty single-line values')
    if len(name.splitlines()) != 1 or len(scope.splitlines()) != 1:
        raise BacklogError('Name and scope must be single-line text')
    entry = f'## {identifier} — {name}\n\n' + ''.join(
        f'- {key}: {fields[key]}\n' for key in REQUIRED) + f'\nScope:\n{scope}\n'
    nl = '\r\n' if b'\r\n' in original else '\n'
    candidate = original.decode('utf-8')
    separator = '' if candidate.endswith(nl * 2) else nl if candidate.endswith(nl) else nl * 2
    candidate += separator + entry.replace('\n', nl)
    items, parse_errors = read_backlog(root, candidate)
    errors = validate(root, items, parse_errors, choices)
    if errors:
        raise BacklogError('; '.join(errors))
    draft = False
    spec_path: Path | None = None
    if spec != 'NOT REQUIRED' and ';' not in spec and SPEC.fullmatch(spec):
        spec_path = root / spec
        if not spec_path.exists():
            draft = prompt('Create Draft specification? (y/N)', 'n').lower() in {'y', 'yes'}
            if draft:
                if '/archive/' in spec or spec_path.resolve() != spec_path:
                    raise BacklogError('Draft must use a non-symlink active specification path')
    print(entry)
    if draft:
        print(f'CREATE {spec}')
    if prompt('Confirm creation? (y/N)', 'n').lower() not in {'y', 'yes'}:
        print('Declined; no change.')
        return 1
    if active.read_bytes() != original or archive.read_bytes() != archived:
        raise BacklogError('Backlog changed during review; retry')
    if draft and spec_path is not None:
        spec_path.parent.mkdir(parents=True, exist_ok=True)
        with spec_path.open('x', encoding='utf-8') as stream:
            stream.write(f'# {identifier} — {name}\n\n- **Status:** Draft\n'
                         f'- **Backlog target:** {identifier}\n\n'
                         f'## Scope\n\n{scope}\n\n## Baseline and contracts\n\n'
                         '## Requirements and exclusions\n\n## Acceptance criteria\n\n'
                         '## Verification and documentation impact\n')
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=active.parent, prefix='.backlog-', delete=False) as stream:
            temp = Path(stream.name)
            stream.write(candidate.encode('utf-8'))
        os.chmod(temp, active.stat().st_mode)
        if active.read_bytes() != original or archive.read_bytes() != archived:
            raise BacklogError('Backlog changed; inspect any just-created draft')
        os.replace(temp, active)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    print(f'Created {identifier}; planning remains Identified.')
    return 0


def assignments(values: list[str], *, actual: bool) -> dict[str, str]:
    result = {}
    for value in values:
        key, sep, version = value.partition('=')
        if not sep or not re.fullmatch(r'[0-9]{3,}', key) or key in result:
            raise BacklogError(f'Expected unique ID=VERSION assignment: {value!r}')
        if not (SEMVER.fullmatch(version) if actual else valid_target(version)):
            raise BacklogError(f'Invalid assignment {value!r}')
        result[key] = version
    return result


def migrate_releases(root: Path, records: dict[str, Item], choices: dict[str, set[str]],
                     target_values: list[str], actual_values: list[str], apply: bool) -> int:
    """Convert legacy release identifiers only with explicit per-item decisions."""
    targets = assignments(target_values, actual=False)
    actuals = assignments(actual_values, actual=True)
    missing_actual = {key for key, item in records.items()
                      if item.archived and item.fields.get('Execution status') == 'Released'
                      and 'Released in' not in item.fields}
    need_target = {key for key, item in records.items()
                   if LEGACY_RELEASE.fullmatch(item.fields.get('Target release', ''))} | missing_actual
    if set(targets) - need_target or set(actuals) - missing_actual:
        raise BacklogError('Assignments must refer only to entries requiring that migration')
    for key in sorted(need_target | missing_actual, key=int):
        item = records[key]
        old = item.fields.get('Target release', '')
        print(f'{key} ({item.name}): old Target release {old!r}; '
              f'Target release -> {targets.get(key, "<REQUIRED>")}')
        if key in missing_actual:
            print(f'  Released in -> {actuals.get(key, "<REQUIRED>")}')
    if set(targets) != need_target or set(actuals) != missing_actual:
        print('Incomplete migration; supply every listed assignment. No writes.', file=sys.stderr)
        return 1
    paths = [root / 'development/backlog.md', root / 'development/backlog_archive.md']
    if any(path.resolve() != path or not path.is_file() for path in paths):
        raise BacklogError('Migration requires regular non-redirected backlog files')
    originals = [path.read_bytes() for path in paths]
    snapshot, errors = read_backlog(root, *(data.decode('utf-8') for data in originals))
    if errors or records != snapshot:
        raise BacklogError('Backlogs changed during planning; retry')
    candidates = []
    for path, original in zip(paths, originals):
        lines = original.decode('utf-8').splitlines(keepends=True)
        for key in sorted(need_target, key=lambda k: records[k].line, reverse=True):
            item = records[key]
            if item.file != path:
                continue
            start = item.line - 1
            header = []
            for index in range(start + 1, len(lines)):
                if lines[index].rstrip('\r\n') == 'Scope:':
                    break
                if lines[index].startswith('- Target release: '):
                    header.append(index)
            if len(header) != 1:
                raise BacklogError(f'{key}: cannot locate unique Target release field')
            index = header[0]
            nl = '\r\n' if lines[index].endswith('\r\n') else '\n'
            lines[index] = f'- Target release: {targets[key]}{nl}'
            if key in actuals:
                lines.insert(index + 1, f'- Released in: {actuals[key]}{nl}')
        candidates.append(''.join(lines))
    parsed, errors = read_backlog(root, *candidates)
    errors = validate(root, parsed, errors, choices)
    if errors:
        raise BacklogError('; '.join(errors))
    if not apply:
        print('Valid migration plan only; use --apply after Owner review.')
        return 0
    # Prepare replacements and backups before the first write. Check concurrent
    # changes and restore the first replacement if the second fails.
    temps = []
    completed = []
    try:
        replacements = []
        backups = []
        for path, original, candidate in zip(paths, originals, candidates):
            pair = []
            for data in (candidate.encode('utf-8'), original):
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                    temporary = Path(stream.name)
                    temps.append(temporary)
                    stream.write(data)
                temporary.chmod(path.stat().st_mode)
                pair.append(temporary)
            replacements.append(pair[0])
            backups.append(pair[1])
        if any(path.read_bytes() != original for path, original in zip(paths, originals)):
            raise BacklogError('Backlogs changed during migration; retry')
        for index, path in enumerate(paths):
            if candidates[index].encode('utf-8') != originals[index]:
                os.replace(replacements[index], path)
                completed.append(index)
    except OSError:
        for index in reversed(completed):
            os.replace(backups[index], paths[index])
        raise
    finally:
        for temp in temps:
            temp.unlink(missing_ok=True)
    print('Migration complete; only release fields changed. Review diff and validate.')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent,
                        help='repository root containing development/backlog.md')
    parser.add_argument('--json', action='store_true', help='JSON output for read-only commands')
    subs = parser.add_subparsers(dest='command', required=True)
    show = subs.add_parser('show', help='print selected entries')
    show.add_argument('ids', nargs='+')
    deps = subs.add_parser('deps', help='print an item and its transitive prerequisites')
    deps.add_argument('id')
    listing = subs.add_parser('list', help='filter active entries and sort by prerequisites/priority')
    listing.add_argument('--release', help='effective release: actual for Released, target otherwise')
    listing.add_argument('--target-release', help='planned SemVer version or Unscheduled')
    listing.add_argument('--released-in', help='actual SemVer version; use with --include-archive')
    listing.add_argument('--status', help='execution status')
    listing.add_argument('--type', dest='kind', help='Feature, Task, or Investigation')
    listing.add_argument('--min-priority', type=int, default=1)
    listing.add_argument('--include-archive', action='store_true')
    subs.add_parser('index', help='compact overview of active entries')
    subs.add_parser('validate', help='validate both backlogs and dependency graph')
    subs.add_parser('ready', help='approved, not-started targets with satisfied hard prerequisites')
    subs.add_parser('blocked', help='unfinished targets with unsatisfied hard prerequisites')
    subs.add_parser('summary', help='counts by execution, planning, release and readiness')
    subs.add_parser('next-id', help='next unused numeric ID (not a reservation)')
    impact = subs.add_parser('impact', help='transitive dependents of a target')
    impact.add_argument('id')
    impact.add_argument('--include-archive', action='store_true')
    subs.add_parser('new', help='interactive creation of an Identified target')
    for command in ('show', 'deps', 'list', 'index', 'validate', 'ready', 'blocked',
                    'summary', 'next-id', 'impact'):
        subs.choices[command].add_argument('--json', action='store_true',
                                          default=argparse.SUPPRESS)
    updating = subs.add_parser('update', help='record a confirmed Owner status decision')
    updating.add_argument('action', choices=('Approve', 'Start', 'Accept', 'Release'))
    updating.add_argument('id', help='active backlog ID')
    updating.add_argument('--release', help='actual SemVer version (required for Release)')
    migration = subs.add_parser('migrate-releases', help='plan explicit legacy release migration')
    migration.add_argument('--target', action='append', default=[], metavar='ID=VERSION')
    migration.add_argument('--released', action='append', default=[], metavar='ID=VERSION')
    migration.add_argument('--apply', action='store_true', help='apply the reviewed complete mapping')
    args = parser.parse_args(argv)
    if args.json and args.command in {'new', 'update', 'migrate-releases'}:
        parser.error('--json is for read-only operations')
    root = args.root.resolve()
    try:
        choices = {**CHOICES, 'Component': load_components(root)}
    except BacklogError as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 1
    records, parse_errors = read_backlog(root)
    if args.command == 'migrate-releases':
        try:
            if parse_errors:
                raise BacklogError('; '.join(parse_errors))
            return migrate_releases(root, records, choices, args.target, args.released, args.apply)
        except (BacklogError, OSError, UnicodeError) as error:
            print(f'ERROR: {error}', file=sys.stderr)
            return 1
    if args.command == 'update':
        if parse_errors:
            for msg in parse_errors:
                print(f'ERROR: {msg}', file=sys.stderr)
            return 1
        return update(root, records, args.action, args.id, choices, args.release)
    errors = validate(root, records, parse_errors, choices)
    if errors:
        for msg in errors:
            print(f'ERROR: {msg}', file=sys.stderr)
        return 1
    if args.command == 'validate':
        archived_count = sum(item.archived for item in records.values())
        if args.json:
            print(json.dumps({'valid': True, 'entries': len(records), 'archived': archived_count}))
        else:
            print(f'OK: {len(records)} entries ({archived_count} archived)')
        return 0
    if args.command in {'show', 'deps'}:
        wanted = args.ids if args.command == 'show' else [args.id]
        unknown = [key for key in wanted if key not in records]
        if unknown:
            print('Unknown ID(s): ' + ', '.join(unknown), file=sys.stderr)
            return 2
        ids = set(wanted) if args.command == 'show' else get_dependencies(wanted, records)
        emit_items(ordered(ids, records), root, records, args.json, detailed=True)
        return 0
    if args.command == 'new':
        try:
            return create_item(root, records, choices)
        except (BacklogError, OSError, UnicodeError, EOFError, KeyboardInterrupt) as error:
            print(f'ERROR: {error}; inspect any reported draft and backlog changes.', file=sys.stderr)
            return 1
    if args.command == 'next-id':
        identifier = new_id(records)
        print(json.dumps({'next_id': identifier}) if args.json else identifier)
        return 0
    active = {key for key, item in records.items() if not item.archived}
    unfinished = {key for key in active if records[key].fields['Execution status']
                  not in SATISFIED}
    blocked = {key for key in unfinished if blockers(records[key], records)}
    ready = {key for key in unfinished - blocked
             if records[key].fields['Planning maturity'] == 'Approved'
             and records[key].fields['Execution status'] == 'Not started'}
    if args.command == 'summary':
        result = {'active': len(active), 'archived': len(records) - len(active),
                  'ready': len(ready), 'blocked': len(blocked),
                  'execution': dict(Counter(records[key].fields['Execution status'] for key in active)),
                  'planning': dict(Counter(records[key].fields['Planning maturity'] for key in active)),
                  'releases': dict(Counter(records[key].fields['Target release'] for key in active))}
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            for field, value in result.items():
                print(f'{field}: {json.dumps(value, sort_keys=True) if isinstance(value, dict) else value}')
        return 0
    if args.command == 'ready':
        emit_items(ordered(ready, records), root, records, args.json)
        return 0
    if args.command == 'blocked':
        if args.json:
            emit_items(ordered(blocked, records), root, records, True)
        else:
            print('| ID | Target | Unsatisfied hard prerequisites |')
            print('| --- | --- | --- |')
            for key in ordered(blocked, records):
                print(f'| {key} | {records[key].name.replace("|", "/")} | '
                      f'{", ".join(blockers(records[key], records))} |')
        return 0
    if args.command == 'impact':
        if args.id not in records:
            print(f'Unknown ID: {args.id}', file=sys.stderr)
            return 2
        pool = set(records) if args.include_archive else active
        affected = {key for key in pool - {args.id} if args.id in get_dependencies([key], records)}
        emit_items(ordered(affected, records), root, records, args.json)
        return 0
    ids = {key for key, item in records.items() if not item.archived}
    if args.command == 'list':
        if args.include_archive:
            ids = set(records)
        ids = {key for key in ids if (
            (args.release is None or records[key].fields.get('Released in', records[key].fields['Target release']) == args.release)
            and (args.target_release is None or records[key].fields['Target release'] == args.target_release)
            and (args.released_in is None or records[key].fields.get('Released in') == args.released_in)
            and (args.status is None or records[key].fields['Execution status'] == args.status)
            and (args.kind is None or records[key].fields['Type'] == args.kind)
            and records[key].priority >= args.min_priority
        )}
    emit_items(ordered(ids, records), root, records, args.json)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
