#!/usr/bin/env python3
"""Install the canonical skill into a project without overwriting local edits."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

CANONICAL = Path(__file__).resolve().parents[1] / 'skills' / 'mobile-asset-studio'
RECEIPT = '.mobile-asset-studio-install.json'


def inventory(root):
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError(f'symlinks are not supported: {path}')
        if path.is_file() and path.relative_to(root).as_posix() != RECEIPT:
            result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def preflight(dest, source_hashes):
    if dest.is_symlink():
        raise ValueError(f'installed skill is a symlink: {dest}')
    if not dest.exists():
        return
    if not dest.is_dir():
        raise ValueError(f'install destination is not a directory: {dest}')
    current = inventory(dest)
    receipt_path = dest / RECEIPT
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
        if (not isinstance(receipt, dict) or set(receipt) != {'version', 'files'} or
                receipt['version'] != 1 or not isinstance(receipt['files'], dict)):
            raise ValueError(f'invalid install receipt: {receipt_path}')
        if current != receipt['files']:
            changed = sorted(k for k in current.keys() | receipt['files'].keys()
                             if current.get(k) != receipt['files'].get(k))
            raise ValueError(f'locally modified installation at {dest}: {", ".join(changed)}. '
                             'Preserve/move your copy or restore edits before reinstalling.')
    elif current != source_hashes:
        raise ValueError(f'unmanaged installation differs at {dest}; preserve/move it before installing')


def install(project, target):
    project = project.expanduser().resolve()
    if not project.is_dir():
        raise ValueError('project must be an existing directory')
    hashes = inventory(CANONICAL)
    if not hashes or not (CANONICAL / 'SKILL.md').is_file():
        raise ValueError('canonical skill is missing')
    roots = ['.agents', '.claude'] if target == 'both' else ['.agents' if target == 'codex' else '.claude']
    destinations = [project / root / 'skills' / 'mobile-asset-studio' for root in roots]
    # Preflight all targets before replacing either one.
    for dest in destinations:
        if not dest.resolve().is_relative_to(project):
            raise ValueError(f'destination escapes project through a symlink: {dest}')
        if dest.resolve() == CANONICAL.resolve():
            raise ValueError('cannot replace canonical source')
        preflight(dest, hashes)
    for dest in destinations:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.mobile-asset-install-', dir=dest.parent) as temp:
            stage = Path(temp) / 'skill'
            backup = Path(temp) / 'previous'
            shutil.copytree(CANONICAL, stage)
            (stage / RECEIPT).write_text(json.dumps({'version': 1, 'files': hashes}, indent=2) + '\n', encoding='utf-8')
            had_previous = dest.exists()
            if had_previous:
                dest.rename(backup)
            try:
                stage.rename(dest)
            except OSError:
                if had_previous:
                    backup.rename(dest)
                raise
        print(f'Installed {dest}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--target', choices=['codex', 'claude', 'both'], required=True)
    args = parser.parse_args()
    try:
        install(args.project, args.target)
    except (ValueError, OSError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
