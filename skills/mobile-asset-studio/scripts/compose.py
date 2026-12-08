"""Deterministic composer: asset spec -> masters, plan.json, QA report and preview sheet.

The agent chooses a style, palette roles and glyphs (vendored Lucide names, or the app's own SVG/PNG
icons); this module owns all geometry. Agents must not hand-draw masters for kinds this composer supports.
"""
import io
import json
import math
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLYPHS = HERE.parent / 'glyphs'
ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
HEX = re.compile(r'#[0-9a-fA-F]{6}')
KINDS = ('glyph', 'badge', 'launcher')
SHAPES = ('circle', 'squircle', 'hexagon', 'shield')
STYLES = {
    'line': {'kinds': ('glyph', 'launcher'), 'roles': ('glyph',), 'weight': 2.0},
    'flat': {'kinds': ('badge', 'launcher'), 'roles': ('plate', 'glyph'), 'weight': 2.25},
    'keycap': {'kinds': ('badge', 'launcher'), 'roles': ('face', 'edge', 'outline', 'glyph'), 'weight': 2.25},
    'sticker': {'kinds': ('badge', 'launcher'), 'roles': ('plate', 'glyph'), 'weight': 2.25},
}
GLYPH_FILL = {'circle': 0.56, 'squircle': 0.58, 'hexagon': 0.52, 'shield': 0.52}
LAUNCHER_PADDING = {'line': 0.16, 'flat': 0.10, 'keycap': 0.10, 'sticker': 0.10}
LAUNCHER_REFERENCE_PT = 60
MIN_STROKE_PX = 1.5
MIN_CONTRAST = 3.0
# Calibrated on 18 known-confusable Lucide pairs (0.44-0.95) vs 10 distinct pairs (max 0.40) at 25 px.
FAIL_SIMILARITY = 0.60
WARN_SIMILARITY = 0.45
ARTBOARD = {'glyph': 24, 'badge': 512, 'launcher': 1024}
RASTER_MASTER = 1024
NODE_ATTRS = {'d', 'cx', 'cy', 'r', 'rx', 'ry', 'x', 'y', 'width', 'height', 'x1', 'y1', 'x2', 'y2', 'points'}
PAINT = re.compile(r'(fill|stroke)\s*:\s*([^;]+)')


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


def svg(size, body, defs=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            + (f'<defs>{defs}</defs>' if defs else '') + body + '</svg>\n')


# ---------------------------------------------------------------- glyph sources

def fail(message):
    raise ValueError(f'spec: {message}')


def load_glyph(item, where, spec_dir, data):
    """Resolve one item's glyph: vendored Lucide name, app SVG (tint/original) or app PNG alpha mask."""
    given = [k for k in ('glyph', 'glyph_svg', 'glyph_png') if item.get(k)]
    if len(given) != 1:
        fail(f'{where} needs exactly one of glyph (Lucide name), glyph_svg or glyph_png (app icon file)')
    if item.get('glyph'):
        name = item['glyph']
        if name not in data['glyphs']:
            hints = ', '.join(h['glyph'] for h in search([str(name), item.get('role', '')], 5))
            fail(f'{where}.glyph "{name}" is not in the vendored library. Try: {hints or "studio.py glyphs --search <words>"}')
        return {'source': 'lucide', 'key': f'lucide:{name}', 'label': name, 'nodes': data['glyphs'][name]['nodes']}
    key = given[0]
    path = Path(item[key]).expanduser()
    path = (path if path.is_absolute() else spec_dir / path).resolve()
    if not path.is_file():
        fail(f'{where}.{key} file not found: {item[key]}')
    if key == 'glyph_png':
        from graphics import pillow
        Image = pillow()[0]
        image = Image.open(path)
        image.load()
        alpha = image.convert('RGBA').getchannel('A')
        if alpha.getextrema()[0] == 255:
            fail(f'{where}.glyph_png must have a transparent background (alpha mask): {item[key]}')
        box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
        if min(image.size) < 96:
            fail(f'{where}.glyph_png is {image.size[0]}x{image.size[1]}; supply >= 96 px (use the largest @3x/@4x file)')
        return {'source': 'png', 'key': f'png:{path}', 'label': path.name, 'path': path, 'alpha': alpha.crop(box)}
    from graphics import svg_geometry
    root = ET.fromstring(svg_geometry(path))
    mode = item.get('glyph_mode', 'tint')
    if mode not in ('tint', 'original'):
        fail(f'{where}.glyph_mode must be "tint" (recolor to the glyph role) or "original" (keep brand colors)')
    view = root.get('viewBox')
    if not view:
        if not root.get('width') or not root.get('height'):
            fail(f'{where}.glyph_svg needs a viewBox or width/height: {item[key]}')
        view = f'0 0 {float(re.sub("[^0-9.]", "", root.get("width")))} {float(re.sub("[^0-9.]", "", root.get("height")))}'
    colors = sorted(set(c.upper() for c in re.findall(r'#[0-9a-fA-F]{6}\b', ET.tostring(root, encoding='unicode'))))
    view = trim_view(root, view)
    return {'source': 'svg', 'key': f'svg:{path}', 'label': path.name, 'path': path, 'root': root,
            'viewBox': view, 'mode': mode, 'colors': colors}


def trim_view(root, view):
    """Fit the viewBox to the drawn content so built-in safe margins of app/brand SVGs don't shrink the glyph."""
    from graphics import capabilities, pillow
    if capabilities()['renderer'] != 'resvg-py':
        return view
    import resvg_py
    x, y, w, h = [float(v) for v in re.split(r'[\s,]+', view.strip())]
    clone = strip_ns(ET.fromstring(ET.tostring(root, encoding='unicode')))
    clone.set('viewBox', view)
    clone.set('xmlns', 'http://www.w3.org/2000/svg')
    side = 512
    raw = resvg_py.svg_to_bytes(svg_string=ET.tostring(clone, encoding='unicode'), width=side, height=side,
                                skip_system_fonts=True)
    box = pillow()[0].open(io.BytesIO(raw)).getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    if not box:
        fail('glyph_svg renders nothing visible')
    scale = max(w, h) / side
    ox, oy = x + (side - w / scale) / 2 * scale, y + (side - h / scale) / 2 * scale
    left, top, right, bottom = (ox + box[0] * scale, oy + box[1] * scale, ox + box[2] * scale, oy + box[3] * scale)
    edge = max(right - left, bottom - top)
    cx, cy = (left + right) / 2, (top + bottom) / 2
    return f'{num(cx - edge / 2)} {num(cy - edge / 2)} {num(edge)} {num(edge)}'


def strip_ns(element):
    for node in element.iter():
        node.tag = node.tag.split('}')[-1]
    return element


def svg_glyph_markup(glyph, cx, cy, size, color, uid):
    root = strip_ns(ET.fromstring(ET.tostring(glyph['root'], encoding='unicode')))
    for node in root.iter():
        if node.get('id'):
            node.set('id', f'{uid}-{node.get("id")}')
        for attr, value in list(node.attrib.items()):
            if 'url(#' in value:
                node.set(attr, value.replace('url(#', f'url(#{uid}-'))
            if attr == 'href' and value.startswith('#'):
                node.set(attr, f'#{uid}-{value[1:]}')
        if glyph['mode'] == 'tint':
            for attr in ('fill', 'stroke'):
                if node.get(attr) not in (None, 'none', 'transparent'):
                    node.set(attr, color)
            if node.get('style'):
                node.set('style', PAINT.sub(lambda m: m[0] if m[2].strip() == 'none' else f'{m[1]}:{color}',
                                            node.get('style')))
    inner = ''.join(ET.tostring(child, encoding='unicode') for child in root)
    fill = f' fill="{color}"' if glyph['mode'] == 'tint' and root.get('fill') in (None, 'currentColor') else (
        f' fill="{root.get("fill")}"' if root.get('fill') else '')
    for attr in ('stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin'):
        if root.get(attr):
            value = color if attr == 'stroke' and glyph['mode'] == 'tint' and root.get(attr) != 'none' else root.get(attr)
            fill += f' {attr}="{value}"'
    return (f'<svg x="{num(cx - size / 2)}" y="{num(cy - size / 2)}" width="{num(size)}" height="{num(size)}" '
            f'viewBox="{glyph["viewBox"]}" preserveAspectRatio="xMidYMid meet" overflow="visible"{fill}>{inner}</svg>')


def glyph_markup(glyph, cx, cy, size, color, weight, uid):
    if glyph['source'] == 'png':
        return ''
    if glyph['source'] == 'svg':
        return svg_glyph_markup(glyph, cx, cy, size, color, uid)
    scale = size / 24
    parts = []
    for tag, attrs in glyph['nodes']:
        clean = ' '.join(f'{k}="{v}"' for k, v in attrs.items() if k in NODE_ATTRS)
        parts.append(f'<{tag} {clean}/>')
    return (f'<g transform="translate({num(cx - size / 2)} {num(cy - size / 2)}) scale({num(scale)})" fill="none" '
            f'stroke="{color}" stroke-width="{num(weight)}" stroke-linecap="round" stroke-linejoin="round">'
            + ''.join(parts) + '</g>')


# ---------------------------------------------------------------- style constructions

def token(style, shape_kind, palette, glyph, weight, size, uid):
    """Plate + glyph construction in a square artboard; returns (svg, facts incl. glyph box centre)."""
    def draw(cx, cy, g):
        return glyph_markup(glyph, cx, cy, g, palette['glyph'], weight, uid)
    if style == 'line':
        g = size * (1 if size == 24 else 0.84)
        return svg(size, draw(size / 2, size / 2, g)), {'glyph_box': g, 'centre': (size / 2, size / 2),
                                                        'outer': [palette['glyph']], 'glyph_on': []}
    fill = GLYPH_FILL[shape_kind]
    lift = -0.04 if shape_kind == 'shield' else 0
    if style == 'flat':
        s = 0.88 * size
        x = y = (size - s) / 2
        g, centre = fill * s, (size / 2, size / 2 + lift * s)
        body = shape(shape_kind, x, y, s, s, f'fill="{palette["plate"]}"') + draw(*centre, g)
        return svg(size, body), {'glyph_box': g, 'centre': centre, 'outer': [palette['plate']],
                                 'glyph_on': [palette['plate']]}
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
        g, centre = (fill - 0.02) * s, (size / 2, y + s / 2 + lift * s)
        body += draw(*centre, g)
        return svg(size, body, defs), {'glyph_box': g, 'centre': centre, 'outer': [palette['outline'], palette['face']],
                                       'glyph_on': [light, palette['face']]}
    s = 0.76 * size
    rim = 0.07 * s
    x, y = (size - s) / 2, (size - s) / 2 - 0.02 * s
    rim_color = palette.get('rim', '#FFFFFF')
    outer = (x - rim, y - rim, s + 2 * rim, s + 2 * rim)
    body = shape(shape_kind, outer[0], outer[1] + 0.05 * s, outer[2], outer[3],
                 f'fill="{palette.get("shadow", "#000000")}" fill-opacity="0.22"')
    body += shape(shape_kind, *outer, f'fill="{rim_color}"')
    body += shape(shape_kind, x, y, s, s, f'fill="{palette["plate"]}"')
    g, centre = fill * s, (size / 2, y + s / 2 + lift * s)
    body += draw(*centre, g)
    return svg(size, body), {'glyph_box': g, 'centre': centre, 'outer': [rim_color], 'glyph_on': [palette['plate']]}


def raster_master(text, glyph, facts, color, artboard, path):
    """PNG glyphs: render the plate, then place the app's alpha mask tinted with the glyph role."""
    from graphics import pillow
    import resvg_py
    Image, _, ImageColor, _, ImageOps = pillow()
    scale = RASTER_MASTER / artboard
    base = Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=text, width=RASTER_MASTER, height=RASTER_MASTER,
                                                       skip_system_fonts=True))).convert('RGBA')
    box = round(facts['glyph_box'] * scale * 0.84)
    mask = ImageOps.contain(glyph['alpha'], (box, box), Image.Resampling.LANCZOS)
    tinted = Image.new('RGBA', mask.size, ImageColor.getrgb(color) + (255,))
    tinted.putalpha(mask)
    cx, cy = (c * scale for c in facts['centre'])
    base.alpha_composite(tinted, (round(cx - mask.width / 2), round(cy - mask.height / 2)))
    base.save(path, optimize=False)


# ---------------------------------------------------------------- spec resolution

def resolve_sets(spec, spec_dir=Path('.')):
    if spec.get('version') != 1:
        fail('version must be 1')
    for key in ('brief', 'platforms', 'evidence', 'palette', 'sets'):
        if not spec.get(key):
            fail(f'missing required field "{key}" (see references/spec.md)')
    data, _ = library()
    themes = spec.get('themes', {})
    if not isinstance(themes, dict) or any(not ID.fullmatch(t) or not isinstance(v, dict) for t, v in themes.items()):
        fail('themes must map kebab-case theme names to palette overrides')
    resolved, ids = [], set()
    for index, item_set in enumerate(spec['sets']):
        names = item_set.get('themes', [None])
        if names != [None] and (not isinstance(names, list) or not names or any(n not in themes for n in names)):
            fail(f'sets[{index}].themes must list names defined in top-level themes: {", ".join(themes) or "none"}')
        for theme in names:
            resolved.append(resolve_set(spec, item_set, index, theme, themes, data, ids, spec_dir))
    return resolved, data


def resolve_set(spec, item_set, index, theme, themes, data, ids, spec_dir):
    label = f'sets[{index}]' + (f' theme {theme}' if theme else '')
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
    palette = {**spec['palette'], **item_set.get('palette', {}), **(themes[theme] if theme else {})}
    for role in ('background', 'dark'):
        if not HEX.fullmatch(palette.get(role, '')):
            fail(f'{label} palette.{role} must be #RRGGBB: the app surfaces the assets are shown on (light and dark)')
    needed = list(STYLES[style]['roles']) + (['ground'] if kind == 'launcher' else [])
    missing = [r for r in needed if not HEX.fullmatch(palette.get(r, ''))]
    if missing:
        fail(f'{label} ({style} {kind}) needs palette roles {", ".join(missing)} as #RRGGBB')
    for role, value in palette.items():
        if not HEX.fullmatch(str(value)):
            fail(f'{label} palette.{role} must be #RRGGBB')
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
    exports = [dict(e) for e in item_set['exports']]
    for e in exports:
        if item_set.get('consumer') and e.get('profile') == 'rn-image':
            e.setdefault('consumer', item_set['consumer'])
    items = item_set.get('items')
    if not items:
        fail(f'{label}.items must list at least one asset')
    seen, resolved_items = set(), []
    for j, item in enumerate(items):
        where = f'{label}.items[{j}]'
        if not ID.fullmatch(item.get('id', '')):
            fail(f'{where}.id must be kebab-case')
        asset_id = f'{item["id"]}-{theme}' if theme else item['id']
        if asset_id in ids:
            fail(f'{where}.id "{asset_id}" is not unique')
        ids.add(asset_id)
        for key in ('role', 'purpose'):
            if not item.get(key):
                fail(f'{where}.{key} is required')
        glyph = load_glyph(item, where, spec_dir, data)
        if glyph['key'] in seen:
            fail(f'{where}: glyph "{glyph["label"]}" is already used in this set; each meaning needs its own glyph')
        seen.add(glyph['key'])
        resolved_items.append({**item, 'id': asset_id, 'glyph_info': glyph})
    sources = {'stroke' if i['glyph_info']['source'] == 'lucide' else 'app' for i in resolved_items}
    if len(sources) > 1 and not item_set.get('allow_mixed_glyphs'):
        fail(f'{label} mixes Lucide stroke glyphs with app icons; one set needs one glyph construction. Use app icons '
             'for every item (compose only the missing meanings in a separate set) or Lucide for every item')
    if kind == 'glyph' and any(i['glyph_info']['source'] == 'png' for i in resolved_items):
        fail(f'{label}: glyph_png is for badges/launchers; for plain UI icons reuse the app PNG directly')
    return {**item_set, 'kind': kind, 'style': style, 'shape': shape_kind, 'palette': palette, 'weight': weight,
            'theme': theme, 'items': resolved_items, 'exports': exports}


# ---------------------------------------------------------------- QA helpers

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


def glyph_mask(glyph, weight, px, uid):
    """Rasterize one glyph alone at its real on-screen size; returns a boolean list or None without resvg."""
    from graphics import pillow, capabilities
    Image = pillow()[0]
    size = max(8, round(px))
    if glyph['source'] == 'png':
        from PIL import ImageOps
        canvas = Image.new('L', (size, size), 0)
        mask = ImageOps.contain(glyph['alpha'], (round(size * 0.84),) * 2, Image.Resampling.LANCZOS)
        canvas.paste(mask, ((size - mask.width) // 2, (size - mask.height) // 2))
        return outline(canvas)
    if capabilities()['renderer'] != 'resvg-py':
        return None
    import resvg_py
    body = glyph_markup(glyph, size / 2, size / 2, size, '#000000', weight, uid)
    raw = resvg_py.svg_to_bytes(svg_string=svg(size, body), width=size, height=size, skip_system_fonts=True)
    image = Image.open(io.BytesIO(raw)).convert('RGBA').getchannel('A')
    return outline(image) if glyph['source'] == 'svg' else [v > 96 for v in image.tobytes()]


def outline(alpha):
    """Filled glyphs are compared by their contour, like stroke glyphs, so large solid areas don't look alike."""
    from PIL import ImageChops, ImageFilter
    solid = alpha.point(lambda v: 255 if v > 96 else 0)
    ring = ImageChops.subtract(solid, solid.filter(ImageFilter.MinFilter(3)))
    return [v > 0 for v in ring.tobytes()]


def item_checks(item_set, item, facts, report):
    kind, style, palette = item_set['kind'], item_set['style'], item_set['palette']
    glyph = item['glyph_info']
    artboard = ARTBOARD[kind]
    padding = item_set.get('padding', LAUNCHER_PADDING[style] if kind == 'launcher' else 0)
    on_screen = (LAUNCHER_REFERENCE_PT * (1 - 2 * padding)) if kind == 'launcher' else item_set['display_size'][0]
    glyph_px = facts['glyph_box'] * on_screen / artboard
    checks = []
    if glyph['source'] == 'lucide':
        stroke_px = item_set['weight'] * glyph_px / 24
        checks.append(('min-stroke', stroke_px >= MIN_STROKE_PX,
                       f'glyph stroke {stroke_px:.2f}px at {num(on_screen)}px on screen (needs >= {MIN_STROKE_PX})',
                       'raise weight or display_size, or use a style with a larger glyph box'))
    else:
        report['warnings'].append(f'{item["id"]}: app glyph {glyph["label"]} has no measurable stroke; check thin '
                                  f'parts at 1x ({num(glyph_px)} px glyph box) in the preview')
    grounds = facts['glyph_on'] or [palette.get('surface', palette['background'])]
    if kind == 'launcher' and style == 'line':
        grounds = [palette['ground']]
    inks = glyph['colors'] if glyph['source'] == 'svg' and glyph['mode'] == 'original' else [palette['glyph']]
    if inks:
        best = max(min(contrast(ink, g) for g in grounds) for ink in inks)
        checks.append(('glyph-contrast', best >= MIN_CONTRAST,
                       f'glyph {", ".join(inks)} vs {", ".join(grounds)} = {best:.2f}:1 (needs >= {MIN_CONTRAST})',
                       'darken/lighten the glyph or plate role; never rely on hue alone'))
    else:
        report['warnings'].append(f'{item["id"]}: original-color glyph has no literal hex colors; check contrast by eye')
    if kind == 'glyph':
        other = palette['dark'] if grounds[0] != palette['dark'] else palette['background']
        if all(contrast(ink, other) < MIN_CONTRAST for ink in inks or [palette['glyph']]):
            report['warnings'].append(f'{item["id"]}: glyph is invisible on {other}; if the app has that theme, '
                                      'tint at runtime (tintColor) or add a theme in spec.themes')
    if kind == 'launcher' and style != 'line' and item_set['shape'] in ('squircle', 'circle'):
        report['warnings'].append(f'{item["id"]}: a {item_set["shape"]} plate inside the launcher tile repeats the OS mask '
                                  '("icon in an icon"). Prefer style line (glyph on a full-bleed ground) unless the '
                                  'plate itself is the established brand mark')
    if kind == 'launcher':
        outer = facts['outer'] if style != 'line' else inks or [palette['glyph']]
        sep = max(contrast(c, palette['ground']) for c in outer)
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
    return padding, glyph_px


# ---------------------------------------------------------------- main entry

def compose(spec_path, out):
    spec_path = spec_path.expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    out = (out or spec_path.parent).expanduser().resolve()
    if (out / '.studio-state.json').exists():
        fail('--out points at a prepared pack; compose into a work folder, then prepare/import-master')
    sets, data = resolve_sets(spec, spec_path.parent)
    masters = out / 'masters'
    masters.mkdir(parents=True, exist_ok=True)
    for old in masters.glob('*'):
        if old.suffix in ('.svg', '.png'):
            old.unlink()
    report = {'spec': str(spec_path), 'checks': [], 'warnings': [], 'assets': []}
    assets, evidence, uses_lucide = [], list(spec['evidence']), False
    for item_set in sets:
        kind, style, palette = item_set['kind'], item_set['style'], item_set['palette']
        artboard = ARTBOARD[kind]
        masks = {}
        for item in item_set['items']:
            glyph = item['glyph_info']
            uses_lucide |= glyph['source'] == 'lucide'
            text, facts = token(style, item_set['shape'], palette, glyph, item_set['weight'], artboard, item['id'])
            if glyph['source'] == 'png':
                path = masters / f'{item["id"]}.png'
                raster_master(text, glyph, facts, palette['glyph'], artboard, path)
            else:
                path = masters / f'{item["id"]}.svg'
                path.write_text(text, encoding='utf-8')
                from graphics import svg_geometry
                svg_geometry(path)
            padding, glyph_px = item_checks(item_set, item, facts, report)
            mask = glyph_mask(glyph, item_set['weight'], glyph_px, item['id'])
            if mask is not None:
                masks[item['id']] = mask
            source = 'Lucide ' + glyph['label'] if glyph['source'] == 'lucide' else f'app {glyph["source"]} {glyph["label"]}'
            asset = {'id': item['id'], 'family': item_set['family'], 'role': item['role'], 'purpose': item['purpose'],
                     'display_size': item_set['display_size'],
                     'method': 'vector' if path.suffix == '.svg' else 'supplied',
                     'master': f'masters/{path.name}', 'exports': item_set['exports'],
                     'provenance': f'compose.py: style {style}, shape {item_set["shape"]}, {source}'
                                   + (f', theme {item_set["theme"]}' if item_set['theme'] else '') + f', spec {spec_path.name}'}
            if kind == 'launcher':
                asset.update(background='opaque', background_color=palette['ground'], padding=padding)
            else:
                asset['background'] = 'transparent'
            assets.append(asset)
            report['assets'].append({'id': item['id'], 'kind': kind, 'style': style, 'shape': item_set['shape'],
                                     'theme': item_set['theme'], 'glyph': glyph['key'], 'master': str(path)})
            if item.get('evidence'):
                evidence.append({'kind': 'observed', 'location': item['evidence'],
                                 'value': f'{item["id"]} ({glyph["label"]}) stands for: {item["role"]}'})
        for a, b, score in similarity(masks):
            ok = score <= FAIL_SIMILARITY
            detail = f'glyph overlap {score:.2f} at display size (fails above {FAIL_SIMILARITY})'
            report['checks'].append({'asset': f'{a}+{b}', 'check': 'distinct-silhouette', 'pass': ok,
                                     'detail': detail if ok else detail + '. Fix: pick a glyph with a different outline'})
            if ok and score > WARN_SIMILARITY:
                report['warnings'].append(f'{a}+{b}: overlap {score:.2f} is close to confusable; confirm at 1x in the preview')
        if len(masks) < len(item_set['items']) > 1:
            report['warnings'].append('distinct-silhouette skipped for SVG glyphs: needs the resvg-py renderer')
    evidence = [dict(e) for e in {json.dumps(e, sort_keys=True): e for e in evidence}.values()]
    plan = {'version': 1, 'brief': spec['brief'], 'platforms': spec['platforms'],
            'palette': {'background': spec['palette']['background'], 'dark': spec['palette']['dark']},
            'evidence': evidence, 'direction': direction(spec, sets), 'assets': assets}
    if uses_lucide:
        shutil.copyfile(GLYPHS / 'LICENSE.lucide', out / 'LICENSE.lucide')
        plan['third_party'] = [{'name': library()[0]['source'], 'license': 'ISC', 'file': 'LICENSE.lucide'}]
    if spec.get('display_name'):
        plan['display_name'] = spec['display_name']
    if out != spec_path.parent:
        shutil.copyfile(spec_path, out / 'spec.json')
    plan['spec'] = 'spec.json' if out != spec_path.parent else spec_path.name
    (out / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    report['pass'] = all(c['pass'] for c in report['checks'])
    preview(out, sets)
    report['preview'] = str(out / 'compose-preview.png')
    (out / 'compose-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


def direction(spec, sets):
    lines = []
    for s in sets:
        roles = ', '.join(f'{k} {v}' for k, v in s['palette'].items() if k not in ('background', 'dark'))
        sources = sorted({i['glyph_info']['source'] for i in s['items']})
        lines.append(f'{s["family"]} ({s["kind"]}{", theme " + s["theme"] if s["theme"] else ""}): style {s["style"]} '
                     f'(styles/{s["style"]}.md), shape {s["shape"]}, glyph sources {"/".join(sources)} at stroke '
                     f'{num(s["weight"])}/24; palette roles {roles}; display {s["display_size"][0]}px.')
    lines.append('Geometry is generated by scripts/compose.py; one shape, one light direction and one glyph weight per set.')
    if spec.get('direction_notes'):
        lines.append(spec['direction_notes'])
    return ' '.join(lines)


def preview(out, sets):
    """One row per set (per theme): master at 160px, then 1x and 2x on that set's light, dark and checker."""
    from graphics import pillow, load_master, checker
    Image, _, ImageColor, ImageDraw, _ = pillow()

    def row_height(d):
        return 196 + 3 * d + 48
    rows = [(s, [Path(r) for r in sorted((out / 'masters').glob('*')) if r.stem in {i['id'] for i in s['items']}],
             s['display_size'][0]) for s in sets]
    rows = [(s, sorted(paths, key=lambda p: [i['id'] for i in s['items']].index(p.stem)), d) for s, paths, d in rows]
    cell = max(176, max(3 * (2 * d + 20) + 12 for _, _, d in rows))
    width = 24 + cell * max(len(paths) for _, paths, _ in rows)
    sheet = Image.new('RGBA', (width, 24 + sum(row_height(d) for _, _, d in rows)), (255, 255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    y = 12
    for s, paths, d in rows:
        draw.text((12, y), f'{s["family"]} / {s["kind"]} / {s["style"]}' + (f' / theme {s["theme"]}' if s['theme'] else ''),
                  fill=(90, 90, 90, 255))
        for col, path in enumerate(paths):
            x = 12 + col * cell
            sheet.alpha_composite(load_master(path, (160, 160)) if path.suffix == '.svg' else
                                  load_master(path).resize((160, 160), Image.Resampling.LANCZOS), (x, y + 16))
            draw.text((x, y + 180), path.stem, fill=(40, 40, 40, 255))
            yy = y + 196
            for scale in (1, 2):
                px = d * scale
                small = load_master(path, (px, px)) if path.suffix == '.svg' else \
                    load_master(path).resize((px, px), Image.Resampling.LANCZOS)
                xx = x
                for ground in (s['palette']['background'], s['palette']['dark'], None):
                    tile = checker((px + 8, px + 8)) if ground is None else Image.new(
                        'RGBA', (px + 8, px + 8), ImageColor.getrgb(ground) + (255,))
                    if s['kind'] == 'launcher' and ground is not None:
                        tile = Image.new('RGBA', (px + 8, px + 8), ImageColor.getrgb(s['palette']['ground']) + (255,))
                    tile.alpha_composite(small, (4, 4))
                    sheet.alpha_composite(tile, (xx, yy))
                    xx += px + 12
                yy += px + 12
        y += row_height(d)
    sheet.convert('RGB').save(out / 'compose-preview.png')
