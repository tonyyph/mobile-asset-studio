"""Deterministic composer: asset spec -> SVG masters, plan.json, QA report and preview sheet.

The agent chooses a style, palette roles and named glyphs; this module owns all geometry.
Agents must not hand-draw masters for kinds this composer supports.
"""
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLYPHS = HERE.parent / 'glyphs'
ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
HEX = re.compile(r'#[0-9a-fA-F]{6}')
KINDS = ('glyph', 'badge', 'launcher')
SHAPES = ('circle', 'squircle', 'hexagon', 'shield')
# Each style: kinds it can build, palette roles it needs, optional roles with defaults, default glyph weight.
STYLES = {
    'line': {'kinds': ('glyph', 'launcher'), 'roles': ('glyph',), 'weight': 2.0},
    'flat': {'kinds': ('badge', 'launcher'), 'roles': ('plate', 'glyph'), 'weight': 2.25},
    'keycap': {'kinds': ('badge', 'launcher'), 'roles': ('face', 'edge', 'outline', 'glyph'), 'weight': 2.25},
    'sticker': {'kinds': ('badge', 'launcher'), 'roles': ('plate', 'glyph'), 'weight': 2.25},
}
# Glyph box as a fraction of the plate, per shape (hexagon/shield have less usable interior).
GLYPH_FILL = {'circle': 0.56, 'squircle': 0.58, 'hexagon': 0.52, 'shield': 0.52}
LAUNCHER_PADDING = {'line': 0.16, 'flat': 0.10, 'keycap': 0.10, 'sticker': 0.10}
LAUNCHER_REFERENCE_PT = 60  # home-screen size used for the small-size stroke check
MIN_STROKE_PX = 1.5
MIN_CONTRAST = 3.0  # WCAG 2.x non-text contrast
MAX_SIMILARITY = 0.80
ARTBOARD = {'glyph': 24, 'badge': 512, 'launcher': 1024}
NODE_ATTRS = {'d', 'cx', 'cy', 'r', 'rx', 'ry', 'x', 'y', 'width', 'height', 'x1', 'y1', 'x2', 'y2', 'points'}


def library():
    data = json.loads((GLYPHS / 'lucide.json').read_text(encoding='utf-8'))
    aliases = json.loads((GLYPHS / 'aliases.json').read_text(encoding='utf-8'))
    return data, aliases


def search(words, limit=12):
    """Rank vendored glyphs for free-text words (English tags, Vietnamese/English aliases, names)."""
    data, aliases = library()
    query = ' '.join(words).casefold().strip()
    scores = {}
    for phrase, names in aliases.items():
        if phrase in query:
            for rank, name in enumerate(names):
                scores[name] = scores.get(name, 0) + 10 - rank
    tokens = [t for t in re.split(r'[\s,]+', query) if t]
    for name, glyph in data['glyphs'].items():
        for token in tokens:
            if token == name or token in name.split('-'):
                scores[name] = scores.get(name, 0) + 6
            elif any(token == tag.casefold() for tag in glyph['tags']):
                scores[name] = scores.get(name, 0) + 3
            elif len(token) > 3 and any(token in tag.casefold() for tag in glyph['tags']):
                scores[name] = scores.get(name, 0) + 1
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
    return [{'glyph': name, 'score': score, 'tags': data['glyphs'][name]['tags'][:6]} for name, score in ranked]


def luminance(hex_color):
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a, b):
    la, lb = sorted([luminance(a), luminance(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(x + (y - x) * t):02X}' for x, y in zip(ca, cb))


def num(value):
    return f'{value:.2f}'.rstrip('0').rstrip('.')


def shape(kind, x, y, w, h, attrs):
    """One closed shape inside box (x, y, w, h) as an SVG element string."""
    if kind == 'circle':
        return f'<ellipse cx="{num(x + w / 2)}" cy="{num(y + h / 2)}" rx="{num(w / 2)}" ry="{num(h / 2)}" {attrs}/>'
    if kind == 'squircle':
        return f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{num(0.26 * w)}" {attrs}/>'
    if kind == 'hexagon':
        cx, hw = x + w / 2, w * math.sqrt(3) / 4
        points = [(cx, y), (cx + hw, y + h / 4), (cx + hw, y + 3 * h / 4), (cx, y + h), (cx - hw, y + 3 * h / 4),
                  (cx - hw, y + h / 4)]
        return f'<polygon points="{" ".join(f"{num(px)},{num(py)}" for px, py in points)}" {attrs}/>'
    def p(u, v):
        return f'{num(x + u * w)} {num(y + v * h)}'
    d = (f'M{p(0.08, 0.13)} Q{p(0.5, -0.03)} {p(0.92, 0.13)} L{p(0.92, 0.5)} '
         f'C{p(0.92, 0.78)} {p(0.72, 0.93)} {p(0.5, 1)} C{p(0.28, 0.93)} {p(0.08, 0.78)} {p(0.08, 0.5)} Z')
    return f'<path d="{d}" {attrs}/>'


def glyph_group(nodes, cx, cy, size, color, weight):
    scale = size / 24
    parts = []
    for tag, attrs in nodes:
        clean = ' '.join(f'{k}="{v}"' for k, v in attrs.items() if k in NODE_ATTRS)
        parts.append(f'<{tag} {clean}/>')
    return (f'<g transform="translate({num(cx - size / 2)} {num(cy - size / 2)}) scale({num(scale)})" fill="none" '
            f'stroke="{color}" stroke-width="{num(weight)}" stroke-linecap="round" stroke-linejoin="round">'
            + ''.join(parts) + '</g>')


def svg(size, body, defs=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            + (f'<defs>{defs}</defs>' if defs else '') + body + '</svg>\n')


def token(style, shape_kind, palette, nodes, weight, size, uid, glyph_only=False):
    """Plate + glyph construction for one style in a square artboard; returns (svg, geometry facts)."""
    if style == 'line':
        glyph_size = size * (1 if size == 24 else 0.84)
        body = glyph_group(nodes, size / 2, size / 2, glyph_size, palette['glyph'], weight)
        return svg(size, body), {'glyph_box': glyph_size, 'outer': [palette['glyph']], 'glyph_on': []}
    fill = GLYPH_FILL[shape_kind]
    lift = -0.04 if shape_kind == 'shield' else 0
    if style == 'flat':
        s = 0.88 * size
        x = y = (size - s) / 2
        body = shape(shape_kind, x, y, s, s, f'fill="{palette["plate"]}"')
        g = fill * s
        body += '' if glyph_only else glyph_group(nodes, size / 2, size / 2 + lift * s, g, palette['glyph'], weight)
        return svg(size, body), {'glyph_box': g, 'outer': [palette['plate']], 'glyph_on': [palette['plate']]}
    if style == 'keycap':
        s = 0.80 * size
        depth, outline = 0.075 * s, 0.028 * s
        x, y = (size - s) / 2, (size - s - depth) / 2
        light = palette.get('face_light') or mix(palette['face'], '#FFFFFF', 0.35)
        stroke = f'stroke="{palette["outline"]}" stroke-width="{num(outline)}" stroke-linejoin="round"'
        defs = (f'<linearGradient id="{uid}-face" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{palette["face"]}"/></linearGradient>'
                f'<clipPath id="{uid}-clip">{shape(shape_kind, x, y, s, s, "")}</clipPath>')
        body = shape(shape_kind, x, y + depth, s, s, f'fill="{palette["edge"]}" {stroke}')
        body += shape(shape_kind, x, y, s, s, f'fill="url(#{uid}-face)"')
        body += (f'<rect clip-path="url(#{uid}-clip)" x="{num(x + 0.14 * s)}" y="{num(y + 0.06 * s)}" '
                 f'width="{num(0.72 * s)}" height="{num(0.09 * s)}" rx="{num(0.045 * s)}" fill="#FFFFFF" fill-opacity="0.38"/>')
        body += shape(shape_kind, x, y, s, s, f'fill="none" {stroke}')
        g = (fill - 0.02) * s
        body += '' if glyph_only else glyph_group(nodes, size / 2, y + s / 2 + lift * s, g, palette['glyph'], weight)
        return svg(size, body, defs), {'glyph_box': g, 'outer': [palette['outline'], palette['face']],
                                       'glyph_on': [light, palette['face']]}
    # sticker
    s = 0.76 * size
    rim = 0.07 * s
    x, y = (size - s) / 2, (size - s) / 2 - 0.02 * s
    rim_color = palette.get('rim', '#FFFFFF')
    shadow = palette.get('shadow', '#000000')
    outer = (x - rim, y - rim, s + 2 * rim, s + 2 * rim)
    body = shape(shape_kind, outer[0], outer[1] + 0.05 * s, outer[2], outer[3], f'fill="{shadow}" fill-opacity="0.22"')
    body += shape(shape_kind, *outer, f'fill="{rim_color}"')
    body += shape(shape_kind, x, y, s, s, f'fill="{palette["plate"]}"')
    g = fill * s
    body += '' if glyph_only else glyph_group(nodes, size / 2, y + s / 2 + lift * s, g, palette['glyph'], weight)
    return svg(size, body), {'glyph_box': g, 'outer': [rim_color], 'glyph_on': [palette['plate']]}


def fail(message):
    raise ValueError(f'spec: {message}')


def resolve_sets(spec):
    if spec.get('version') != 1:
        fail('version must be 1')
    for key in ('brief', 'platforms', 'evidence', 'palette', 'sets'):
        if not spec.get(key):
            fail(f'missing required field "{key}" (see references/spec.md)')
    data, _ = library()
    base = spec['palette']
    for role in ('background', 'dark'):
        if not HEX.fullmatch(base.get(role, '')):
            fail(f'palette.{role} must be #RRGGBB: the app surfaces the assets are shown on (light and dark)')
    resolved, ids = [], set()
    for index, item_set in enumerate(spec['sets']):
        label = f'sets[{index}]'
        kind = item_set.get('kind')
        if kind not in KINDS:
            fail(f'{label}.kind must be one of {", ".join(KINDS)}')
        style = item_set.get('style', spec.get('style'))
        if style not in STYLES:
            fail(f'{label}.style must be one of {", ".join(STYLES)} (read styles/README.md)')
        if kind not in STYLES[style]['kinds']:
            fail(f'{label}: style "{style}" cannot build kind "{kind}"; allowed kinds: {", ".join(STYLES[style]["kinds"])}')
        shape_kind = item_set.get('shape', spec.get('shape', 'squircle'))
        if shape_kind not in SHAPES:
            fail(f'{label}.shape must be one of {", ".join(SHAPES)}')
        palette = {**base, **item_set.get('palette', {})}
        needed = list(STYLES[style]['roles']) + (['ground'] if kind == 'launcher' else [])
        missing = [r for r in needed if not HEX.fullmatch(palette.get(r, ''))]
        if missing:
            fail(f'{label} ({style} {kind}) needs palette roles {", ".join(missing)} as #RRGGBB')
        for role in ('face_light', 'rim', 'shadow', 'surface'):
            if role in palette and not HEX.fullmatch(palette[role]):
                fail(f'{label}.palette.{role} must be #RRGGBB')
        weight = item_set.get('weight', STYLES[style]['weight'])
        if not isinstance(weight, (int, float)) or not 1.25 <= weight <= 3:
            fail(f'{label}.weight must be 1.25..3 (Lucide grid units; default {STYLES[style]["weight"]})')
        if not ID.fullmatch(item_set.get('family', '')):
            fail(f'{label}.family must be kebab-case (e.g. app-icon, in-app, rewards)')
        size = item_set.get('display_size')
        if not isinstance(size, list) or len(size) != 2 or size[0] != size[1] or type(size[0]) is not int:
            fail(f'{label}.display_size must be [n, n] logical px (square)')
        if not item_set.get('exports'):
            fail(f'{label}.exports must list export profiles (see references/production.md)')
        items = item_set.get('items')
        if not items:
            fail(f'{label}.items must list at least one asset')
        seen = set()
        for j, item in enumerate(items):
            where = f'{label}.items[{j}]'
            if not ID.fullmatch(item.get('id', '')) or item['id'] in ids:
                fail(f'{where}.id must be unique kebab-case')
            ids.add(item['id'])
            for key in ('role', 'purpose'):
                if not item.get(key):
                    fail(f'{where}.{key} is required')
            name = item.get('glyph')
            if name not in data['glyphs']:
                hints = ', '.join(h['glyph'] for h in search([str(name or ''), item.get('role', '')], 5))
                fail(f'{where}.glyph "{name}" is not in the vendored library. Try: {hints or "studio.py glyphs --search <words>"}')
            if name in seen:
                fail(f'{where}: glyph "{name}" is already used in this set; each meaning needs its own glyph')
            seen.add(name)
        resolved.append({**item_set, 'kind': kind, 'style': style, 'shape': shape_kind, 'palette': palette,
                         'weight': weight})
    return resolved, data


def similarity(masks):
    pairs = []
    names = list(masks)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ma, mb = masks[a], masks[b]
            inter = sum(1 for x, y in zip(ma, mb) if x and y)
            union = sum(1 for x, y in zip(ma, mb) if x or y)
            pairs.append((a, b, inter / union if union else 1.0))
    return pairs


def glyph_mask(nodes, weight, px):
    """Rasterize one glyph alone at its real on-screen glyph size; returns a boolean list."""
    from graphics import pillow, capabilities
    import io
    Image = pillow()[0]
    size = max(8, round(px))
    body = glyph_group(nodes, size / 2, size / 2, size, '#000000', weight)
    if capabilities()['renderer'] != 'resvg-py':
        return None
    import resvg_py
    raw = resvg_py.svg_to_bytes(svg_string=svg(size, body), width=size, height=size, skip_system_fonts=True)
    image = Image.open(io.BytesIO(raw)).convert('RGBA').getchannel('A')
    return [v > 96 for v in image.tobytes()]


def compose(spec_path, out):
    spec_path = spec_path.expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    out = (out or spec_path.parent).expanduser().resolve()
    if (out / '.studio-state.json').exists():
        fail('--out points at a prepared pack; compose into a work folder, then prepare/import-master')
    sets, data = resolve_sets(spec)
    (out / 'masters').mkdir(parents=True, exist_ok=True)
    report = {'spec': str(spec_path), 'checks': [], 'warnings': [], 'assets': []}
    assets, evidence = [], list(spec['evidence'])
    for item_set in sets:
        kind, style, palette = item_set['kind'], item_set['style'], item_set['palette']
        artboard = ARTBOARD[kind]
        display = item_set['display_size'][0]
        masks = {}
        for item in item_set['items']:
            nodes = data['glyphs'][item['glyph']]['nodes']
            text, facts = token(style, item_set['shape'], palette, nodes, item_set['weight'], artboard, item['id'])
            path = out / 'masters' / f'{item["id"]}.svg'
            path.write_text(text, encoding='utf-8')
            padding = item_set.get('padding', LAUNCHER_PADDING[style] if kind == 'launcher' else 0)
            on_screen = (LAUNCHER_REFERENCE_PT * (1 - 2 * padding)) if kind == 'launcher' else display
            glyph_px = facts['glyph_box'] * on_screen / artboard
            stroke_px = item_set['weight'] * glyph_px / 24
            checks = [('min-stroke', stroke_px >= MIN_STROKE_PX,
                       f'glyph stroke {stroke_px:.2f}px at {num(on_screen)}px on screen (needs >= {MIN_STROKE_PX})',
                       'raise weight or display_size, or use a style with a larger glyph box')]
            grounds = facts['glyph_on'] or [palette.get('surface', palette['background'])]
            if kind == 'launcher' and style == 'line':
                grounds = [palette['ground']]
            worst = min(contrast(palette['glyph'], g) for g in grounds)
            checks.append(('glyph-contrast', worst >= MIN_CONTRAST,
                           f'glyph {palette["glyph"]} vs {", ".join(grounds)} = {worst:.2f}:1 (needs >= {MIN_CONTRAST})',
                           'darken/lighten the glyph or plate role; never rely on hue alone'))
            if kind == 'glyph':
                other = palette['dark'] if grounds[0] != palette['dark'] else palette['background']
                if contrast(palette['glyph'], other) < MIN_CONTRAST:
                    report['warnings'].append(f'{item["id"]}: glyph {palette["glyph"]} is invisible on {other}; if the '
                                              'app has that theme, tint at runtime (tintColor) or add a second set')
            if kind == 'launcher':
                sep = max(contrast(c, palette['ground']) for c in facts['outer'])
                checks.append(('mark-vs-ground', sep >= MIN_CONTRAST,
                               f'strongest mark edge vs ground {palette["ground"]} = {sep:.2f}:1 (needs >= {MIN_CONTRAST})',
                               'change ground or the outline/plate role so the mark separates'))
            elif kind == 'badge':
                for surface in (palette['background'], palette['dark']):
                    sep = max(contrast(c, surface) for c in facts['outer'])
                    if sep < 1.5:
                        report['warnings'].append(f'{item["id"]}: edge barely separates from surface {surface} '
                                                  f'({sep:.2f}:1); add an outline/rim colour or pick another plate')
            for name, ok, detail, hint in checks:
                report['checks'].append({'asset': item['id'], 'check': name, 'pass': ok,
                                         'detail': detail if ok else f'{detail}. Fix: {hint}'})
            mask = glyph_mask(nodes, item_set['weight'], glyph_px)
            if mask is not None:
                masks[item['id']] = mask
            asset = {'id': item['id'], 'family': item_set['family'], 'role': item['role'], 'purpose': item['purpose'],
                     'display_size': item_set['display_size'], 'method': 'vector', 'master': f'masters/{item["id"]}.svg',
                     'exports': item_set['exports']}
            if kind == 'launcher':
                asset.update(background='opaque', background_color=palette['ground'], padding=padding)
            else:
                asset['background'] = 'transparent'
            assets.append(asset)
            report['assets'].append({'id': item['id'], 'kind': kind, 'style': style, 'shape': item_set['shape'],
                                     'glyph': item['glyph'], 'master': str(path)})
            if item.get('evidence'):
                evidence.append({'kind': 'observed', 'location': item['evidence'],
                                 'value': f'{item["id"]} ({item["glyph"]}) stands for: {item["role"]}'})
        for a, b, score in similarity(masks):
            report['checks'].append({'asset': f'{a}+{b}', 'check': 'distinct-silhouette', 'pass': score <= MAX_SIMILARITY,
                                     'detail': f'glyph overlap {score:.2f} at display size (needs <= {MAX_SIMILARITY})'
                                               + ('' if score <= MAX_SIMILARITY else '. Fix: pick a glyph with a different outline')})
        if len(masks) < len(item_set['items']) and len(item_set['items']) > 1:
            report['warnings'].append('distinct-silhouette skipped: needs the resvg-py renderer')
    plan = {'version': 1, 'brief': spec['brief'], 'platforms': spec['platforms'],
            'palette': {'background': spec['palette']['background'], 'dark': spec['palette']['dark']},
            'evidence': evidence, 'direction': direction(spec, sets), 'assets': assets}
    if spec.get('display_name'):
        plan['display_name'] = spec['display_name']
    (out / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    report['pass'] = all(c['pass'] for c in report['checks'])
    preview(out, sets, spec['palette'])
    report['preview'] = str(out / 'compose-preview.png')
    (out / 'compose-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


def direction(spec, sets):
    lines = []
    for s in sets:
        roles = ', '.join(f'{k} {v}' for k, v in s['palette'].items() if k not in ('background', 'dark'))
        lines.append(f'{s["family"]} ({s["kind"]}): style {s["style"]} (styles/{s["style"]}.md), shape {s["shape"]}, '
                     f'Lucide glyphs at stroke {num(s["weight"])}/24 with round caps; palette roles {roles}; '
                     f'display {s["display_size"][0]}px.')
    lines.append('Geometry is generated by scripts/compose.py; one shape, one light direction and one glyph weight per set.')
    if spec.get('direction_notes'):
        lines.append(spec['direction_notes'])
    return ' '.join(lines)


def preview(out, sets, palette):
    """Sheet per set: master at 160px, then 1x and 2x display size on light, dark and checker."""
    from graphics import pillow, load_master, checker
    Image, _, ImageColor, ImageDraw, _ = pillow()
    rows = []
    for s in sets:
        d = s['display_size'][0]
        rows.append((s, [out / 'masters' / f'{i["id"]}.svg' for i in s['items']], d))
    def row_height(d):
        return 178 + 3 * d + 48
    cell = max(176, max(3 * (2 * d + 20) + 12 for _, _, d in rows))
    width = 24 + cell * max(len(paths) for _, paths, _ in rows)
    height = 24 + sum(row_height(d) for _, _, d in rows)
    sheet = Image.new('RGBA', (width, height), (255, 255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    y = 12
    for s, paths, d in rows:
        for col, path in enumerate(paths):
            x = 12 + col * cell
            big = load_master(path, (160, 160))
            sheet.alpha_composite(big, (x, y))
            draw.text((x, y + 162), path.stem, fill=(40, 40, 40, 255))
            yy = y + 178
            for scale in (1, 2):
                px = d * scale
                small = load_master(path, (px, px))
                xx = x
                for ground in (palette['background'], palette['dark'], None):
                    tile = checker((px + 8, px + 8)) if ground is None else Image.new(
                        'RGBA', (px + 8, px + 8), ImageColor.getrgb(ground) + (255,))
                    tile.alpha_composite(small, (4, 4))
                    sheet.alpha_composite(tile, (xx, yy))
                    xx += px + 12
                yy += px + 12
        y += row_height(d)
    sheet.convert('RGB').save(out / 'compose-preview.png')
