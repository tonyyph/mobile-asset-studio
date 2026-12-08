#!/usr/bin/env python3
"""Contributor tool: rebuild skills/mobile-asset-studio/glyphs/lucide.json from an extracted lucide-static package.

    npm pack lucide-static@1.88.0 && tar -xzf lucide-static-1.88.0.tgz
    python3 scripts/vendor_lucide.py --package package

The runtime skill never downloads anything; it reads only the vendored subset.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GLYPHS = ROOT / 'skills' / 'mobile-asset-studio' / 'glyphs'

# Curated for mobile app actions, navigation, status, commerce, games and rewards.
SUBSET = """
plus minus x check check-check circle-check circle-x circle-plus circle-exclamation-point circle-question-mark info
trash pencil square-pen copy clipboard share share-2 send download upload link external-link search settings
settings-2 sliders-horizontal list-filter menu ellipsis ellipsis-vertical house user users user-plus user-round
circle-user log-in log-out lock lock-open key shield shield-check eye eye-off bell bell-off bell-ring mail
message-circle message-square phone video camera image images mic mic-off volume-2 volume-x play pause square
skip-forward skip-back rewind fast-forward repeat shuffle refresh-cw rotate-ccw rotate-cw undo-2 redo-2 clock timer
alarm-clock calendar calendar-check calendar-days hourglass heart star bookmark flag tag thumbs-up thumbs-down
face-slightly-smiling award trophy medal crown gem gift sparkles zap flame target crosshair rocket swords sword
shield-half dices dice-5 puzzle gamepad-2 joystick ghost skull wand-sparkles coins wallet credit-card banknote
piggy-bank shopping-cart shopping-bag store receipt percent badge-percent ticket chart-column chart-line chart-pie
trending-up trending-down activity gauge layout-grid layout-list list list-checks list-todo grid-3x3 layers map
map-pin navigation compass globe locate route car bus plane train-front footprints sun moon cloud cloud-rain
snowflake umbrella droplet wind leaf sprout tree-pine flower-2 apple coffee utensils pizza dumbbell heart-pulse
pill stethoscope book book-open notebook-pen graduation-cap brain lightbulb file file-text folder paperclip printer
qr-code scan-line wifi bluetooth battery-full plug power cpu smartphone tablet laptop monitor headphones gamepad
cast arrow-left arrow-right arrow-up arrow-down chevron-left chevron-right chevron-up chevron-down move maximize
minimize expand shrink zoom-in zoom-out hand hand-heart handshake baby dog cat fish bird paw-print palette brush
paintbrush scissors ruler hammer wrench package truck box anchor sailboat mountain tent castle building landmark
church hospital school languages type at-sign hash quote infinity sigma calculator bot rainbow party-popper cake
candy ice-cream-cone balloon clover sparkle star-half circle triangle hexagon diamond octagon pentagon blocks
shapes grid-2x2 merge split combine
""".split()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True, help='extracted lucide-static package directory')
    args = parser.parse_args()
    package = json.loads((args.package / 'package.json').read_text(encoding='utf-8'))
    nodes = json.loads((args.package / 'icon-nodes.json').read_text(encoding='utf-8'))
    tags = json.loads((args.package / 'tags.json').read_text(encoding='utf-8'))
    missing = [name for name in SUBSET if name not in nodes]
    if missing:
        raise SystemExit(f'not in this Lucide version: {", ".join(missing)}')
    data = {'source': f"lucide-static {package['version']}", 'license': 'ISC (see LICENSE.lucide)',
            'grid': 24, 'stroke_width': 2,
            'glyphs': {name: {'nodes': nodes[name], 'tags': tags.get(name, [])} for name in sorted(set(SUBSET))}}
    GLYPHS.mkdir(exist_ok=True)
    (GLYPHS / 'lucide.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    license_text = (args.package / 'LICENSE').read_text(encoding='utf-8')
    (GLYPHS / 'LICENSE.lucide').write_text('\n'.join(l.rstrip() for l in license_text.rstrip().splitlines()) + '\n',
                                           encoding='utf-8')
    print(f"wrote {len(data['glyphs'])} glyphs from {data['source']}")


if __name__ == '__main__':
    main()
