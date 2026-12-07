#!/usr/bin/env python3
"""Portable pack initialization and structural validation. Python 3.10+."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata


FAMILIES = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RESERVED = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", re.I)


def folder_name(value):
    value = unicodedata.normalize("NFC", value)
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f-\x9f]+', '_', value).strip(' .')
    if not value:
        raise ValueError('folder name is empty after sanitization')
    return '_' + value if RESERVED.match(value) else value


def contained_file(root, value):
    if not isinstance(value, str) or not value or '\\' in value:
        raise ValueError(f'invalid pack-relative file path: {value!r}')
    path = Path(value)
    if path.is_absolute() or '..' in path.parts or str(path) != value:
        raise ValueError(f'noncanonical pack-relative path: {value}')
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise ValueError(f'missing file or path escapes pack: {value}')
    return resolved


def require_keys(obj, keys, label):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f'{label}: expected exactly {", ".join(keys)}')


def nonempty(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label} must be a nonempty string')


def validate(root):
    data = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    require_keys(data, ['schema_version', 'app', 'requested_families', 'assets'], 'manifest')
    if type(data['schema_version']) is not int or data['schema_version'] != 1:
        raise ValueError('unsupported schema_version')
    require_keys(data['app'], ['display_name', 'target', 'platforms'], 'app')
    for key in ['display_name', 'target']:
        nonempty(data['app'][key], key)
    platforms = data['app']['platforms']
    if (not isinstance(platforms, list) or not platforms or
            any(p not in ['ios', 'android', 'web', 'shared'] for p in platforms) or
            len(set(platforms)) != len(platforms)):
        raise ValueError('platforms must be a unique, nonempty supported platform list')
    families = data['requested_families']
    if (not isinstance(families, list) or not families or
            any(not isinstance(f, str) or not FAMILIES.fullmatch(f) for f in families) or
            len(set(families)) != len(families)):
        raise ValueError('requested_families must be unique kebab-case identifiers')
    if not isinstance(data['assets'], list):
        raise ValueError('assets must be an array')
    ids, paths = set(), set()
    for asset in data['assets']:
        require_keys(asset, ['id', 'family', 'purpose', 'platform', 'file_path', 'dimensions',
                             'background', 'source_master', 'status', 'review', 'notes'], 'asset')
        for key in ['id', 'purpose']:
            nonempty(asset[key], key)
        if asset['id'] in ids:
            raise ValueError('duplicate asset id')
        ids.add(asset['id'])
        if asset['family'] not in families or asset['platform'] not in platforms:
            raise ValueError('asset outside requested family/platform scope')
        if asset['status'] not in ['planned', 'blocked', 'complete']:
            raise ValueError('invalid asset status')
        if asset['background'] not in ['opaque', 'transparent', 'mixed', 'not-applicable']:
            raise ValueError('invalid background expectation')
        dims = asset['dimensions']
        if dims is not None:
            require_keys(dims, ['width', 'height', 'unit'], 'dimensions')
            if dims['unit'] != 'px' or any(type(dims[k]) is not int or dims[k] <= 0 for k in ['width', 'height']):
                raise ValueError('dimensions must be positive integer pixels')
        if not isinstance(asset['notes'], str):
            raise ValueError('notes must be a string')
        if asset['source_master'] is not None:
            contained_file(root, asset['source_master'])
            if not asset['source_master'].startswith('sources/'):
                raise ValueError('source master must be in sources/')
        if asset['status'] == 'complete':
            contained_file(root, asset['file_path'])
            if not asset['file_path'].startswith('exports/') or asset['file_path'] in paths:
                raise ValueError('completed export paths must be unique and under exports/')
            paths.add(asset['file_path'])
            if asset['source_master'] is None:
                raise ValueError('completed asset requires a source master')
            require_keys(asset['review'], ['method', 'result'], 'review')
            nonempty(asset['review']['method'], 'review method')
            if asset['review']['result'] != 'passed':
                raise ValueError('complete asset requires a passed visual review')
        else:
            if asset['file_path'] is not None or asset['review'] is not None:
                raise ValueError('unfinished assets must have null file_path and review')
            if asset['status'] == 'blocked':
                nonempty(asset['notes'], 'blocked reason')
    for filename in ['design-brief.md', 'integration-guide.md']:
        contained_file(root, filename)
    return data


def initialize(args):
    root = args.app_root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError('app root must be an existing directory')
    nonempty(args.app_name, 'app name')
    if any(not FAMILIES.fullmatch(f) for f in args.families) or len(set(args.families)) != len(args.families):
        raise ValueError('families must be unique kebab-case identifiers')
    parent = args.output_parent.expanduser() if args.output_parent else root
    if not parent.is_absolute():
        parent = root / parent
    name = folder_name(args.folder_name) if args.folder_name is not None else folder_name(args.app_name) + '_mobile_assets'
    dest = parent.resolve() / name
    dest.mkdir(parents=True, exist_ok=False)
    data = {'schema_version': 1, 'app': {'display_name': args.app_name, 'target': str(root),
            'platforms': list(dict.fromkeys(args.platforms))}, 'requested_families': args.families, 'assets': []}
    (dest / 'manifest.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (dest / 'design-brief.md').write_text('# Design brief — draft\n\nNo artwork has been generated.\n\n'
        '## Explicit requests\n\nRecord the verbatim brief, families and platforms.\n\n'
        '## Observed evidence\n\nRecord app identity, active UI paths and actual screenshots.\n\n'
        '## Inferences and direction\n\nRecord confidence, rationale, palette, composition and constraints.\n\n'
        '## Output plan and review\n\nRecord variants, requirement sources, unresolved questions and actual review results.\n', encoding='utf-8')
    (dest / 'integration-guide.md').write_text('# Integration guide — draft\n\n'
        'App source has not been changed. No exports are complete.\n\n'
        'Document exact consuming paths/configuration and usage for each completed export.\n'
        'Record source mappings, checks actually run, blocked work and unverified device/store behavior.\n', encoding='utf-8')
    (dest / 'handoff').mkdir()
    for family in args.families:
        for kind in ['sources', 'exports', 'previews']:
            (dest / kind / family).mkdir(parents=True)
    print(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    init = commands.add_parser('init')
    init.add_argument('--app-root', type=Path, required=True)
    init.add_argument('--app-name', required=True)
    init.add_argument('--families', nargs='+', required=True)
    init.add_argument('--platforms', nargs='+', choices=['ios', 'android', 'web', 'shared'], default=['ios', 'android'])
    init.add_argument('--output-parent', type=Path)
    init.add_argument('--folder-name')
    check = commands.add_parser('validate')
    check.add_argument('pack_dir', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'init':
            initialize(args)
        else:
            data = validate(args.pack_dir.resolve())
            counts = {s: sum(a['status'] == s for a in data['assets']) for s in ['planned', 'blocked', 'complete']}
            print(f'Valid structure: {counts}. Visual review and decoded image properties are not verified by this check.')
    except (ValueError, OSError, TypeError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
