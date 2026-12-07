#!/usr/bin/env python3
"""Dependency-free repository metadata, syntax and runtime-link checks."""
import ast
import json
from pathlib import Path
import plistlib
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'mobile-asset-studio'


def main():
    for base in [SKILL, ROOT / 'scripts', ROOT / 'tests', ROOT / 'docs', ROOT / 'fixtures']:
        for document in base.rglob('*'):
            if document.is_file() and document.suffix in {'.py', '.md', '.json', '.js', '.ts', '.tsx', '.xml', '.plist'}:
                content = document.read_text(encoding='utf-8')
                if not content.endswith('\n') or any(line.rstrip() != line for line in content.splitlines()):
                    raise ValueError(f'whitespace/newline failure: {document}')
    entry = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    frontmatter = re.match(r'\A---\nname: ([a-z0-9-]+)\ndescription: (.+)\n---\n', entry)
    if not frontmatter or frontmatter[1] != SKILL.name or len(frontmatter[1]) >= 64:
        raise ValueError('invalid skill frontmatter/name')
    for document in SKILL.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)', document.read_text(encoding='utf-8')):
            if '://' in link:
                continue
            target = (document.parent / link).resolve()
            if not target.is_relative_to(SKILL.resolve()) or not target.is_file():
                raise ValueError(f'unresolved/nonportable runtime link: {document}: {link}')
    from os import walk
    excluded = {'.git', '.venv', 'node_modules', 'acceptance-output', '__pycache__'}
    def repo_files():
        for current, dirs, names in walk(ROOT):
            dirs[:] = [name for name in dirs if name not in excluded]
            for name in names:
                yield Path(current)/name
    for script in repo_files():
        if script.suffix == '.py':
            ast.parse(script.read_text(encoding='utf-8'), filename=str(script))
    for document in repo_files():
        if document.suffix == '.json':
            json.loads(document.read_text(encoding='utf-8'))
    schema = json.loads((SKILL / 'references' / 'manifest.schema.json').read_text())
    if schema['$schema'] != 'https://json-schema.org/draft/2020-12/schema':
        raise ValueError('unexpected manifest schema dialect')
    for document in (ROOT / 'fixtures').rglob('*.xml'):
        ET.parse(document)
    for document in (ROOT / 'fixtures').rglob('*.plist'):
        with document.open('rb') as stream:
            plistlib.load(stream)
    print('PASS: skill frontmatter, portable runtime links, Python syntax, JSON, native fixture metadata and whitespace')


if __name__ == '__main__':
    main()
