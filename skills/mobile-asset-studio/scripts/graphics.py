"""Real rasterization, pixel checks and review sheets; no provider assumptions."""
import io
import re
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET


def capabilities():
    result = {'pillow':False,'renderer':None,'versions':{},'errors':[],
              'image_generation':'host tool must be invoked by agent, or explicitly probe a generator adapter'}
    try:
        from PIL import Image, __version__
        sample = io.BytesIO()
        Image.new('RGBA',(2,2)).save(sample,format='PNG')
        Image.open(io.BytesIO(sample.getvalue())).verify()
        result['pillow'] = True
        result['versions']['pillow'] = __version__
    except (ImportError,OSError) as error:
        result['errors'].append('Pillow: '+str(error))
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2"><rect width="2" height="2"/></svg>'
    try:
        import resvg_py
        raw = resvg_py.svg_to_bytes(svg_string=svg,width=2,height=2,skip_system_fonts=True)
        if not raw.startswith(b'\x89PNG'):
            raise ValueError('renderer did not produce PNG bytes')
        result['renderer'] = 'resvg-py'
        result['versions']['resvg-py'] = resvg_py.__version__
    except (ImportError,OSError,ValueError,TypeError) as error:
        result['errors'].append('resvg-py: '+str(error))
    if result['renderer'] is None and shutil.which('rsvg-convert'):
        try:
            raw = subprocess.run(['rsvg-convert'],input=svg.encode(),capture_output=True,check=True,timeout=10).stdout
            if not raw.startswith(b'\x89PNG'):
                raise ValueError('renderer did not produce PNG bytes')
            result['renderer'] = 'rsvg-convert'
        except (OSError,ValueError,subprocess.SubprocessError) as error:
            result['errors'].append('rsvg-convert: '+str(error))
    return result


def pillow():
    try:
        from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageOps
    except ImportError as error:
        raise ValueError('Pillow missing. Install scripts/requirements.txt in an isolated Python environment.') from error
    return Image, ImageChops, ImageColor, ImageDraw, ImageOps


def svg_geometry(path):
    text = path.read_text(encoding='utf-8')
    if '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():
        raise ValueError('SVG entity/doctype declarations are unsupported')
    try:
        tree = ET.fromstring(text)
    except ET.ParseError as error:
        raise ValueError(f'malformed SVG master {path.name}: {error}') from error
    if tree.tag.split('}')[-1] != 'svg':
        raise ValueError('master is not SVG')
    for node in tree.iter():
        tag = node.tag.split('}')[-1]
        if tag in {'image', 'foreignObject', 'script', 'text', 'style'}:
            raise ValueError(f'editable geometry requires paths/shapes, not SVG {tag}; outline fonts and supply rasters as rasters')
        for key, value in node.attrib.items():
            if key.split('}')[-1].lower().startswith('on'):
                raise ValueError('SVG event attributes unsupported')
            if key.split('}')[-1] == 'href' and not value.startswith('#'):
                raise ValueError('SVG external references unsupported')
            if any(not url.strip(" \"'").startswith('#') for url in re.findall(r'url\((.*?)\)',value)):
                raise ValueError('SVG external resources unsupported')
    return text


def load_master(path, size=None):
    Image, _, _, _, ImageOps = pillow()
    if path.suffix.lower() == '.svg':
        svg = svg_geometry(path)
        caps = capabilities()
        width, height = size or (1024, 1024)
        if caps['renderer'] == 'resvg-py':
            import resvg_py
            raw = resvg_py.svg_to_bytes(svg_string=svg, width=width, height=height, skip_system_fonts=True)
        elif caps['renderer'] == 'rsvg-convert':
            raw = subprocess.run(['rsvg-convert', '--width', str(width), '--height', str(height)],
                                 input=svg.encode(), check=True, capture_output=True).stdout
        else:
            raise ValueError('No SVG renderer. Install resvg-py or rsvg-convert; see scripts/requirements.txt.')
        image = Image.open(io.BytesIO(raw))
    else:
        image = Image.open(path)
        if getattr(image, 'n_frames', 1) != 1:
            raise ValueError('animated masters require an explicit frame export')
    image.load()
    return ImageOps.exif_transpose(image).convert('RGBA')


def render(master, target):
    Image, ImageChops, ImageColor, ImageDraw, ImageOps = pillow()
    size = (target['width'], target['height'])
    pad = target.get('padding', 0)
    box = tuple(max(1, round(s * (1 - 2 * pad))) for s in size)
    image = load_master(master, box if master.suffix.lower() == '.svg' else None)
    if master.suffix.lower() != '.svg' and (image.width < box[0] or image.height < box[1]):
        raise ValueError('master too small; supply a higher-resolution master (upscaling is disabled)')
    if target.get('background') == 'transparent' and image.getchannel('A').getextrema()[0] == 255:
        raise ValueError(f"master {master.name} is fully opaque but {target['id']} needs a transparent background"
                         " (e.g. Android adaptive foreground or transparent UI art); supply a master with real alpha"
                         " and let the platform background colour provide the ground")
    image = ImageOps.contain(image, box, Image.Resampling.LANCZOS)
    if target.get('monochrome'):
        color = ImageColor.getrgb(target.get('tint', '#000000'))
        tinted = Image.new('RGBA', image.size, color)
        tinted.putalpha(image.getchannel('A'))
        image = tinted
    background = target.get('color')
    canvas = Image.new('RGBA', size, ImageColor.getrgb(background) + (255,) if background else (0, 0, 0, 0))
    canvas.alpha_composite(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    if target.get('round_canvas'):
        mask = Image.new('L',size)
        ImageDraw.Draw(mask).ellipse((0,0,size[0]-1,size[1]-1),fill=255)
        canvas.putalpha(ImageChops.multiply(canvas.getchannel('A'),mask))
    return canvas


def export_svg(master, target, output):
    tree = ET.fromstring(svg_geometry(master))
    if 'viewBox' not in tree.attrib:
        def numeric(key):
            value = tree.get(key,'').removesuffix('px')
            if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',value):
                raise ValueError('SVG without viewBox requires numeric intrinsic dimensions')
            return float(value)
        tree.set('viewBox',f'0 0 {numeric("width")} {numeric("height")}')
    tree.set('width',str(target['width']))
    tree.set('height',str(target['height']))
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    output.write_text(ET.tostring(tree,encoding='unicode')+'\n',encoding='utf-8')


def check_image(image, target):
    Image, ImageChops, _, ImageDraw, _ = pillow()
    if image.size != (target['width'], target['height']):
        raise ValueError('decoded dimensions do not match target')
    alpha = image.getchannel('A')
    low, high = alpha.getextrema()
    if high == 0:
        raise ValueError('fully invisible artwork')
    if target['background'] == 'opaque' and low != 255:
        raise ValueError('opaque export has transparent pixels')
    if target['background'] in {'transparent', 'mixed'}:
        if low == 255:
            raise ValueError('transparent export has a fully opaque canvas (possibly baked background/checkerboard)')
        bbox = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
        if not bbox or (not target.get('edge_to_edge') and (bbox[0] < 1 or bbox[1] < 1 or bbox[2] >= image.width or bbox[3] >= image.height)):
            raise ValueError('visible pixels touch the canvas edge; clipping risk')
        if target.get('adaptive'):
            safe = Image.new('L', image.size)
            draw = ImageDraw.Draw(safe)
            radius = image.width * 33 / 108
            cx, cy = image.width / 2, image.height / 2
            draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=255)
            if ImageChops.multiply(alpha, ImageChops.invert(safe)).getbbox():
                raise ValueError('adaptive foreground exceeds the 66dp circular safe zone')
    rgb = image.convert('RGB')
    if low == 255 and not ImageChops.difference(rgb, Image.new('RGB', image.size, rgb.getpixel((0, 0)))).getbbox():
        # Solid-color adaptive backgrounds are metadata, never mark exports.
        raise ValueError('uniform image has no visible artwork')
    if target.get('monochrome'):
        colors = {pixel[:3] for pixel in image.getdata() if pixel[3] > 32}
        if len(colors) > 1:
            raise ValueError('monochrome export contains multiple colors')
    return {'size': list(image.size), 'alpha_range': [low, high], 'visible_bbox': list(alpha.getbbox())}


def verify_file(path, target):
    Image, _, _, _, _ = pillow()
    if path.suffix == '.svg':
        tree = ET.fromstring(svg_geometry(path))
        if any(float(tree.get(k,'0').removesuffix('px')) != target[k] for k in ['width','height']):
            raise ValueError('SVG intrinsic dimensions differ from the manifest')
        image = load_master(path, (target['width'], target['height']))
    else:
        with Image.open(path) as raw:
            if raw.format != 'PNG':
                raise ValueError('production bitmap must be a real PNG')
            raw.verify()
        with Image.open(path) as raw:
            raw.load()
            image = raw.convert('RGBA')
    return check_image(image, target)


def checker(size):
    Image, _, _, ImageDraw, _ = pillow()
    image = Image.new('RGBA', size, '#C8C8C8')
    draw = ImageDraw.Draw(image)
    for y in range(0, size[1], 12):
        for x in range(0, size[0], 12):
            if (x // 12 + y // 12) % 2 == 0:
                draw.rectangle((x,y,x+11,y+11), fill='#EEEEEE')
    return image


def fit(image, box):
    """Preview resize: enlarge with nearest-neighbour so tiles show true pixels.

    Resampling filters such as LANCZOS ring on alpha edges when enlarging and paint
    a false halo into dark-surface previews that is absent from the exported file.
    """
    Image, _, _, _, ImageOps = pillow()
    enlarge = image.width < box[0] and image.height < box[1]
    return ImageOps.contain(image, box, Image.Resampling.NEAREST if enlarge else Image.Resampling.LANCZOS)


def preview_sheet(root, rows, dark, ground):
    Image, _, _, ImageDraw, ImageOps = pillow()
    maxw = max(t['display_size'][0] for t, _ in rows)
    maxh = max(t['display_size'][1] for t, _ in rows)
    cw, ch = max(174, maxw*2+20), max(240, maxh*2+76)
    sheet = Image.new('RGB', (cw*6+16, len(rows)*ch+44), '#E2E5E8')
    draw = ImageDraw.Draw(sheet)
    draw.text((16,12), 'Actual size / 2x / light / dark / checker / masks or device ratios', fill='#111111')
    for n, (target, path) in enumerate(rows):
        y = 44+n*ch
        image = load_master(path, (target['width'],target['height']))
        display = tuple(target['display_size'])
        draw.text((16,y), target['id'],fill='#111111')
        thumb = fit(image,(160,160))
        small = fit(image,display)
        large = fit(image,tuple(s*2 for s in display))
        for col,item,color in [(0,small,'#FFFFFF'),(1,large,'#FFFFFF'),(2,thumb,'#FFFFFF'),(3,thumb,dark)]:
            tile = Image.new('RGBA',(cw-8,ch-44),color)
            if target.get('monochrome') and col==3:
                item = item.copy()
                item.paste('#FFFFFF',(0,0,item.width,item.height),item.getchannel('A'))
            tile.alpha_composite(item,((tile.width-item.width)//2,(tile.height-item.height)//2))
            sheet.paste(tile.convert('RGB'),(16+col*cw,y+24))
        tile = checker((cw-8,ch-44))
        tile.alpha_composite(thumb,((tile.width-thumb.width)//2,(tile.height-thumb.height)//2))
        sheet.paste(tile.convert('RGB'),(16+4*cw,y+24))
        if target.get('launcher') or target.get('adaptive'):
            source = image
            if target.get('adaptive'):
                margin = round(image.width*18/108)
                source = image.crop((margin,margin,image.width-margin,image.height-margin))
            icon = fit(source,(60,60))
            for j,wallpaper in enumerate(['#FFFFFF',dark]):
                for i,shape in enumerate(['circle','rounded']):
                    mask = Image.new('L',(60,60))
                    md = ImageDraw.Draw(mask)
                    if shape=='circle':
                        md.ellipse((0,0,59,59),fill=255)
                    else:
                        md.rounded_rectangle((0,0,59,59),radius=14,fill=255)
                    bg = '#FFFFFF' if target.get('monochrome') and j==0 else (dark if target.get('monochrome') else ground)
                    tile = Image.new('RGBA',(60,60),bg)
                    ink = icon.copy()
                    if target.get('monochrome') and j==1:
                        ink.paste('#FFFFFF',(0,0,ink.width,ink.height),ink.getchannel('A'))
                    tile.alpha_composite(ink,((60-ink.width)//2,(60-ink.height)//2))
                    tile.putalpha(mask)
                    place = Image.new('RGBA',(72,72),wallpaper)
                    place.alpha_composite(tile,(6,6))
                    sheet.paste(place.convert('RGB'),(16+5*cw+i*82,y+24+j*90))
        elif target.get('splash'):
            for i,size in enumerate([(68,148),(90,140)]):
                tile = Image.new('RGBA',size,ground)
                mark = fit(image,(48,48))
                tile.alpha_composite(mark,((size[0]-mark.width)//2,(size[1]-mark.height)//2))
                sheet.paste(tile.convert('RGB'),(16+5*cw+i*94,y+28))
    return sheet


def family_sheet(rows, dark):
    """Siblings side by side at display size on light and dark; cells fit their labels, max 6 per line."""
    Image, _, _, ImageDraw, ImageOps = pillow()
    measure = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    label = max(measure.textlength(t['asset_id']) for t, _ in rows)
    width = int(max(max(t['display_size'][0] for t, _ in rows) + 32, label + 16))
    height = max(t['display_size'][1] for t, _ in rows) + 52
    per_line = min(len(rows), 6)
    lines = -(-len(rows) // per_line)
    sheet = Image.new('RGB', (width * per_line, height * 2 * lines), '#E2E5E8')
    draw = ImageDraw.Draw(sheet)
    for index, (target, path) in enumerate(rows):
        col, line = index % per_line, index // per_line
        image = load_master(path, (target['width'], target['height']))
        image = fit(image, tuple(target['display_size']))
        for row, bg in enumerate(['#FFFFFF', dark]):
            top = (line * 2 + row) * height
            tile = Image.new('RGBA', (width - 12, height - 28), bg)
            tile.alpha_composite(image, ((tile.width - image.width) // 2, (tile.height - image.height) // 2))
            sheet.paste(tile.convert('RGB'), (col * width + 6, top + 24))
            draw.text((col * width + 6, top + 6), target['asset_id'], fill='#111111')
    return sheet


def launcher_sheet(rows, dark, ground):
    """60/120px masked icons among neutral neighbors on both wallpapers."""
    Image, _, _, ImageDraw, ImageOps = pillow()
    sheet = Image.new('RGB',(1040,len(rows)*500+32),'#E2E5E8')
    draw = ImageDraw.Draw(sheet)
    draw.text((12,10),'Home screen studies: 60px and 120px, circular and rounded masks, neutral neighbors',fill='#111111')
    for row,(target,path) in enumerate(rows):
        image = load_master(path,(target['width'],target['height']))
        if target.get('adaptive'):
            margin = round(image.width*18/108)
            image = image.crop((margin,margin,image.width-margin,image.height-margin))
        draw.text((12,row*500+36),target['id'],fill='#111111')
        for theme,wallpaper in enumerate(['#FFFFFF',dark]):
            for scale,size in enumerate([60,120]):
                for shape in range(2):
                    x,y = 12+scale*520+shape*248, row*500+60+theme*228
                    tile = Image.new('RGBA',(240,216),wallpaper)
                    td = ImageDraw.Draw(tile)
                    td.text((8,8),str(size)+'px '+('circle' if shape==0 else 'rounded'),fill='#777777')
                    for j in range(3):
                        td.rounded_rectangle((12+j*76,40,12+j*76+48,88),radius=12,fill='#9CA3AF')
                    icon = fit(image,(size,size))
                    if target.get('monochrome'):
                        color = '#000000' if theme==0 else '#FFFFFF'
                        tinted = Image.new('RGBA',icon.size,color)
                        tinted.putalpha(icon.getchannel('A'))
                        icon = tinted
                    canvas = Image.new('RGBA',(size,size),wallpaper if target.get('monochrome') else ground)
                    canvas.alpha_composite(icon,((size-icon.width)//2,(size-icon.height)//2))
                    mask = Image.new('L',(size,size))
                    md = ImageDraw.Draw(mask)
                    if shape==0:
                        md.ellipse((0,0,size-1,size-1),fill=255)
                    else:
                        md.rounded_rectangle((0,0,size-1,size-1),radius=round(size*.24),fill=255)
                    canvas.putalpha(mask)
                    tile.alpha_composite(canvas,((240-size)//2,94))
                    sheet.paste(tile.convert('RGB'),(x,y))
    return sheet
