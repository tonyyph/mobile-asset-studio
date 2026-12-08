"""Static facts only. Architectural/design decisions belong to the calling agent."""
import json
import os
from pathlib import Path
import plistlib
import re
import xml.etree.ElementTree as ET

EXCLUDE = {'.git', '.agents', '.claude', '.codex', 'node_modules', 'Pods', 'vendor',
           'build', 'dist', '.expo', 'DerivedData', '.gradle', '.venv', '__pycache__'}


def workspace_globs(root):
    workspaces = read_json(root / 'package.json').get('workspaces', [])
    if isinstance(workspaces, dict):
        workspaces = workspaces.get('packages', [])
    return [w.rstrip('/') for w in workspaces if isinstance(w, str)]


def files(root, skipped=None, nested=True):
    """Walk the app. With nested=False, separate packages below the root (own package.json, not a declared
    workspace) are skipped and recorded in `skipped`: e.g. a web landing page living inside a game repo."""
    globs = workspace_globs(root)
    for current, dirs, names in os.walk(root, followlinks=False):
        base = Path(current)
        if base != root and ('manifest.json' in names and
                ('design-brief.md' in names or 'asset-plan.json' in names)):
            dirs[:] = []
            continue
        if not nested and base != root and 'package.json' in names:
            rel = base.relative_to(root).as_posix()
            if not any(Path(rel).match(g) or rel == g for g in globs):
                if skipped is not None:
                    skipped.append(rel)
                dirs[:] = []
                continue
        dirs[:] = [d for d in dirs if d not in EXCLUDE and not d.endswith('_mobile_assets')
                   and not (base / d).is_symlink()]
        for name in names:
            path = base / name
            if not path.is_symlink():
                yield path


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}


def discover(root, display_name=None):
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError('app root is not a directory')
    package = read_json(root / 'package.json')
    dependencies = {**package.get('devDependencies', {}), **package.get('dependencies', {})}
    if 'expo' not in dependencies and 'react-native' not in dependencies:
        candidates = []
        for p in files(root):
            if p.name == 'package.json':
                deps = read_json(p)
                deps = {**deps.get('dependencies', {}), **deps.get('devDependencies', {})}
                if 'expo' in deps or 'react-native' in deps:
                    candidates.append(str(p.parent.relative_to(root)))
        if candidates:
            raise ValueError('Which app target should be used: ' + ', '.join(candidates) + '? Pass its app root.')
    skipped = []
    inventory = sorted(str(p.relative_to(root)) for p in files(root, skipped, nested=False))
    config = read_json(root / 'app.json')
    expo = config.get('expo', {})
    dynamic = [p for p in ['app.config.js', 'app.config.ts', 'app.config.mjs'] if (root / p).is_file()]
    names, evidence = [], []
    stack = 'expo-native' if 'expo' in dependencies and any((root / p).is_dir() for p in ['ios', 'android']) else (
        'expo-managed' if 'expo' in dependencies else 'react-native' if 'react-native' in dependencies else 'unfamiliar')
    if expo.get('name'):
        names.append(expo['name'])
        evidence.append('app.json: expo.name')
    elif config.get('displayName'):
        names.append(config['displayName'])
        evidence.append('app.json: displayName')
    native_names, ios_catalogs, android_icons = [], [], []
    for rel in inventory:
        p = root / rel
        if rel.startswith('ios/') and p.name == 'Info.plist':
            try:
                info = plistlib.loads(p.read_bytes())
                value = info.get('CFBundleDisplayName', info.get('CFBundleName'))
                if value and '$' not in value:
                    native_names.append(value)
                    evidence.append(rel + ': CFBundleDisplayName/CFBundleName')
            except (plistlib.InvalidFileException, ValueError):
                pass
        if rel.startswith('android/') and p.name == 'AndroidManifest.xml':
            tree = ET.parse(p)
            app = tree.find('application')
            if app is not None:
                ns = '{http://schemas.android.com/apk/res/android}'
                label = app.get(ns + 'label', '')
                if label.startswith('@string/'):
                    strings = p.parent / 'res' / 'values' / 'strings.xml'
                    if strings.is_file():
                        label = next((s.text for s in ET.parse(strings).getroot()
                                      if s.get('name') == label.split('/')[-1]), None)
                if label and not label.startswith('@'):
                    native_names.append(label)
                    evidence.append(rel + ': application label')
                for key in ['icon', 'roundIcon']:
                    value = app.get(ns + key)
                    if value:
                        android_icons.append({'manifest': rel, 'attribute': key, 'resource': value})
        if p.name == 'Contents.json' and '.appiconset/' in rel:
            ios_catalogs.append({'path': str(p.parent.relative_to(root)), 'contents': read_json(p)})
    all_names = list(dict.fromkeys(names + native_names))
    name = display_name or (all_names[0] if len(all_names) == 1 and not dynamic else None)
    assets = [p for p in inventory if Path(p).suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.svg'}]
    scales = sorted({int(m[1]) for p in assets if (m := re.search(r'@(\d+)x\.', p))} | {1}) if assets else [1, 2, 3]
    builds = {}
    for rel in inventory:
        if rel.endswith(('build.gradle', 'build.gradle.kts', 'Podfile', '.xcconfig')):
            lines = [line.strip() for line in (root / rel).read_text(errors='replace').splitlines()
                     if re.search(r'compileSdk|targetSdk|minSdk|platform :ios|IPHONEOS_DEPLOYMENT_TARGET', line)]
            if lines:
                builds[rel] = lines
    return {'app_root': str(root), 'stack': stack, 'display_name': name, 'name_candidates': all_names,
            'identity_evidence': evidence, 'dynamic_config': dynamic, 'dependencies': dependencies,
            'native_directories': [p for p in ['ios', 'android'] if (root / p).is_dir()],
            'config': expo, 'native_build_settings': builds, 'files': inventory, 'skipped_packages': skipped,
            'asset_conventions': {'existing': assets, 'density_scales': scales,
                                  'density_basis': 'existing names' if assets else 'proposed RN default; agent must confirm',
                                  'svg_component': 'react-native-svg' in dependencies,
                                  'svg_transformer': 'react-native-svg-transformer' in dependencies},
            'ios_catalogs': ios_catalogs, 'android_icons': android_icons,
            'warning': 'Static facts only; trace active imports and inspect images before writing the plan.'}
