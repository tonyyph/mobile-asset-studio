from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'mobile-asset-studio'
REFS = SKILL / 'references'
EXAMPLES = (REFS / 'worked-examples.md').read_text(encoding='utf-8')
PATH = re.compile(r'([\w./-]+\.(?:json|js|tsx|ts|plist|xml))(?::(\d+)(?:-(\d+))?)?')
HEX = re.compile(r'#[0-9A-Fa-f]{6}\b')


def section(letter):
    match = re.search(rf'^## {letter}\. .*?(?=^## |\Z)', EXAMPLES, re.M | re.S)
    return match[0]


def luminance(hex_color):
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


class ArtDirectionReferenceTests(unittest.TestCase):
    def test_skill_links_every_art_direction_reference(self):
        entry = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        for name in ['ui-tracing', 'design-brief', 'asset-families', 'art-direction', 'visual-review', 'worked-examples']:
            self.assertIn(f'(references/{name}.md)', entry)

    def test_worked_examples_cite_real_fixture_evidence(self):
        for letter, fixture in [('A', 'expo-garden'), ('B', 'react-native-transit')]:
            app = ROOT / 'fixtures' / fixture
            text = section(letter)
            cited = PATH.findall(text)
            self.assertGreaterEqual(len(cited), 4, fixture)
            for path, start, end in cited:
                target = app / path
                self.assertTrue(target.is_file(), f'{fixture}: {path}')
                if start:
                    lines = target.read_text(encoding='utf-8').splitlines()
                    self.assertLessEqual(int(end or start), len(lines), f'{fixture}: {path}:{start}')
            theme = (app / 'src' / 'theme.ts').read_text(encoding='utf-8').upper()
            for color in HEX.findall(text):
                self.assertIn(color.upper(), theme, f'{fixture}: {color} is not an active theme color')

    def test_rejected_legacy_tokens_are_really_unused(self):
        app = ROOT / 'fixtures' / 'expo-garden'
        for source in app.rglob('*'):
            if source.suffix in {'.js', '.ts', '.tsx'} and source.name != 'legacyTokens.ts':
                self.assertNotIn('legacyTokens', source.read_text(encoding='utf-8'), source)

    def test_examples_stay_distinct_in_grayscale(self):
        garden_ground, garden_mark = luminance('#F5F0E5'), luminance('#173C32')
        transit_ground, transit_ink = luminance('#10151C'), luminance('#EDF4FC')
        self.assertGreater(garden_ground, garden_mark)
        self.assertLess(transit_ground, transit_ink)
        for color in ['#F5F0E5', '#173C32']:
            self.assertIn(color, section('A'))
        for color in ['#10151C', '#EDF4FC']:
            self.assertIn(color, section('B'))


if __name__ == '__main__':
    unittest.main()
