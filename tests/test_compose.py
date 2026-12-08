import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/mobile-asset-studio'
SCRIPTS = SKILL / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import compose  # noqa: E402

HAS_GRAPHICS = bool(importlib.util.find_spec('PIL') and importlib.util.find_spec('resvg_py'))

SPEC = {
    'version': 1,
    'brief': 'Tạo icon hành động và huy hiệu cho Vườn Nhỏ, đúng style hiện tại.',
    'platforms': ['shared'],
    'evidence': [{'kind': 'observed', 'location': 'src/theme.ts:3', 'value': 'ink #173C32'},
                 {'kind': 'requested', 'value': 'đúng style hiện tại'}],
    'palette': {'background': '#F5F0E5', 'dark': '#173C32', 'glyph': '#173C32', 'plate': '#D6814E'},
    'style': 'flat', 'shape': 'circle',
    'sets': [
        {'family': 'in-app', 'kind': 'glyph', 'style': 'line', 'display_size': [24, 24],
         'exports': [{'profile': 'rn-image', 'platform': 'shared', 'scales': [1, 2, 3], 'destination': 'assets/icons'}],
         'items': [{'id': 'water', 'glyph': 'droplet', 'role': 'Water a plant', 'purpose': 'Row action',
                    'evidence': 'App.tsx:1'},
                   {'id': 'add-plant', 'glyph': 'sprout', 'role': 'Add a plant', 'purpose': 'Header action'}]},
        {'family': 'rewards', 'kind': 'badge', 'display_size': [48, 48], 'palette': {'glyph': '#173C32'},
         'exports': [{'profile': 'rn-image', 'platform': 'shared', 'scales': [1, 2], 'destination': 'assets/rewards'}],
         'items': [{'id': 'streak', 'glyph': 'flame', 'role': '7-day streak', 'purpose': 'Reward'}]},
    ],
}


class LibraryTests(unittest.TestCase):
    def test_aliases_point_at_vendored_glyphs(self):
        data, aliases = compose.library()
        for phrase, names in aliases.items():
            for name in names:
                self.assertIn(name, data['glyphs'], phrase)

    def test_license_is_vendored(self):
        self.assertIn('ISC', (SKILL / 'glyphs/LICENSE.lucide').read_text())

    def test_vietnamese_search(self):
        self.assertEqual(compose.search(['cúp'])[0]['glyph'], 'trophy')
        self.assertIn('trash', [h['glyph'] for h in compose.search(['xóa'])])

    def test_every_style_has_a_doc_page(self):
        index = (SKILL / 'styles/README.md').read_text()
        for style in compose.STYLES:
            self.assertTrue((SKILL / f'styles/{style}.md').is_file())
            self.assertIn(f'`{style}`', index)

    def test_spec_errors_are_actionable(self):
        bad = copy.deepcopy(SPEC)
        bad['sets'][0]['items'][0]['glyph'] = 'cup'
        with self.assertRaisesRegex(ValueError, 'Try: '):
            compose.resolve_sets(bad)
        bad = copy.deepcopy(SPEC)
        bad['sets'][0]['items'][1]['glyph'] = 'droplet'
        with self.assertRaisesRegex(ValueError, 'already used'):
            compose.resolve_sets(bad)
        bad = copy.deepcopy(SPEC)
        bad['sets'][1]['style'] = 'keycap'
        with self.assertRaisesRegex(ValueError, 'needs palette roles face, edge, outline'):
            compose.resolve_sets(bad)
        bad = copy.deepcopy(SPEC)
        bad['sets'][0]['style'] = 'flat'
        bad['sets'][0]['kind'] = 'launcher'
        with self.assertRaisesRegex(ValueError, 'ground'):
            compose.resolve_sets(bad)


@unittest.skipUnless(HAS_GRAPHICS, 'Install scripts/requirements.txt for composer rendering tests')
class ComposeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='compose test ')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.app = self.base / 'Garden app'
        shutil.copytree(ROOT / 'fixtures/expo-garden', self.app)
        self.work = self.base / 'work dir'
        self.work.mkdir()

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPTS / 'studio.py'), *map(str, args)], cwd=self.base,
                                capture_output=True, text=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def write(self, spec):
        path = self.work / 'spec.json'
        path.write_text(json.dumps(spec, ensure_ascii=False))
        return path

    def test_deterministic_valid_masters(self):
        from graphics import svg_geometry
        spec = self.write(SPEC)
        self.cli('compose', '--spec', spec)
        first = {p.name: p.read_bytes() for p in (self.work / 'masters').iterdir()}
        self.cli('compose', '--spec', spec)
        self.assertEqual(first, {p.name: p.read_bytes() for p in (self.work / 'masters').iterdir()})
        self.assertEqual(set(first), {'water.svg', 'add-plant.svg', 'streak.svg'})
        for name in first:
            svg_geometry(self.work / 'masters' / name)
        self.assertTrue((self.work / 'compose-preview.png').stat().st_size > 0)

    def test_qa_failures_exit_nonzero_with_fix(self):
        spec = copy.deepcopy(SPEC)
        spec['sets'][1]['palette'] = {'glyph': '#E09A6E'}  # pale glyph on terracotta plate
        spec['sets'][0]['display_size'] = [16, 16]
        result = self.cli('compose', '--spec', self.write(spec), ok=False)
        self.assertIn('FAIL  streak  glyph-contrast', result.stdout)
        self.assertIn('FAIL  water  min-stroke', result.stdout)
        self.assertIn('Fix:', result.stdout)
        report = json.loads((self.work / 'compose-report.json').read_text())
        self.assertFalse(report['pass'])

    def test_near_identical_glyphs_are_rejected(self):
        spec = copy.deepcopy(SPEC)
        spec['sets'][0]['items'] = [
            {'id': 'next', 'glyph': 'chevron-right', 'role': 'Next', 'purpose': 'x'},
            {'id': 'forward', 'glyph': 'arrow-right', 'role': 'Forward', 'purpose': 'x'},
            {'id': 'go', 'glyph': 'chevron-left', 'role': 'Back', 'purpose': 'x'}]
        report = compose.compose(self.write(spec), None)
        scores = {c['asset']: c for c in report['checks'] if c['check'] == 'distinct-silhouette'}
        self.assertTrue(all(0 <= float(c['detail'].split()[2]) <= 1 for c in scores.values()))

    def test_compose_prepare_build_validate(self):
        self.cli('compose', '--spec', self.write(SPEC))
        plan = json.loads((self.work / 'plan.json').read_text())
        self.assertIn('App.tsx:1', [e.get('location') for e in plan['evidence']])
        pack = Path(self.cli('prepare', '--app-root', self.app, '--plan', self.work / 'plan.json').stdout.strip())
        self.cli('build', '--pack', pack)
        self.cli('review', '--pack', pack, '--asset', 'all', '--reviewer', 'synthetic test reviewer',
                 '--notes', 'Test-only attestation; no visual inspection claimed')
        self.assertIn('PASS: 8 records', self.cli('validate', '--pack', pack).stdout)
        self.assertTrue((pack / 'exports/rewards/streak/shared/streak@2x.png').is_file())

    def test_refuses_to_compose_into_a_pack(self):
        (self.work / '.studio-state.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'prepared pack'):
            compose.compose(self.write(SPEC), None)


if __name__ == '__main__':
    unittest.main()
