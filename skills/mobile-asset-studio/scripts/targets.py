"""Expand an agent-authored semantic asset plan into explicit platform targets."""
import copy
from pathlib import PurePosixPath
import re

VERIFIED_EXPO_SDKS = (54, 55, 56, 57, 58)
DENSITIES = {'mdpi':1, 'hdpi':1.5, 'xhdpi':2, 'xxhdpi':3, 'xxxhdpi':4}
DOCS = {
 'expo54': 'https://github.com/expo/expo/blob/sdk-54/packages/@expo/config-types/src/ExpoConfig.ts',
 'splash54': 'https://github.com/expo/expo/blob/sdk-54/packages/expo-splash-screen/plugin/src/withSplashScreen.ts',
 # Launcher keys (icon, adaptiveIcon.foregroundImage/monochromeImage/backgroundColor) and splash plugin props
 # (image, imageWidth, backgroundColor, resizeMode, ios/android blocks) checked in each versioned source on 2026-12-08.
 'android': 'https://developer.android.com/develop/ui/views/launch/icon_design_adaptive',
 'ios': 'https://developer.apple.com/documentation/xcode/configuring-your-app-icon',
 'rn': 'https://reactnative.dev/docs/0.81/images',
}


def relative(value):
    if not isinstance(value, str) or not value or '\\' in value:
        raise ValueError(f'invalid relative path: {value!r}')
    p = PurePosixPath(value)
    if p.is_absolute() or '..' in p.parts or str(p) != value:
        raise ValueError(f'unsafe/noncanonical relative path: {value}')
    return value


def expand(plan, facts):
    targets, metadata = [], []
    destinations, names, ids = set(), set(), set()
    for asset in plan['assets']:
        asset_id = asset['id']
        base = f"exports/{asset['family']}/{asset_id}"
        background = asset.get('background_color', plan['palette']['background'])
        for index, spec in enumerate(asset['exports']):
            profile = spec['profile']
            platform = spec['platform']
            if platform not in plan['platforms']:
                raise ValueError('export platform is outside selected scope')
            prefix = f'{asset_id}-{platform}-{index}'
            dest = relative(spec.get('destination', f'assets/mobile-asset-studio/{asset_id}/{platform}'))

            def add(suffix, size, filename, alpha='transparent', color=None, padding=0, **extra):
                target = {'id':prefix+'-'+suffix, 'asset_id':asset_id, 'family':asset['family'],
                          'purpose':asset['purpose'], 'platform':platform, 'profile':profile,
                          'path':f'{base}/{platform}/{filename}', 'destination':f'{dest}/{filename}',
                          'width':size[0], 'height':size[1], 'display_size':asset['display_size'],
                          'background':alpha, 'color':color, 'padding':padding, **extra}
                targets.append(target)
                return target

            def meta(path, destination, content):
                metadata.append({'asset_id':asset_id,'path':path,'destination':destination,'content':content})

            if profile.startswith('expo-'):
                if not facts['stack'].startswith('expo'):
                    raise ValueError('Expo profile requires an Expo target')
                match = re.search(r'\d+', facts['dependencies'].get('expo', ''))
                sdk = int(match[0]) if match else None
                if sdk not in VERIFIED_EXPO_SDKS and not spec.get('compatibility_evidence'):
                    raise ValueError(f'Expo SDK {sdk} is not in the verified set {VERIFIED_EXPO_SDKS}; provide '
                                     'compatibility_evidence after checking its versioned config types and splash plugin')
                config_doc = f'https://github.com/expo/expo/blob/sdk-{sdk}/packages/@expo/config-types/src/ExpoConfig.ts' \
                    if sdk in VERIFIED_EXPO_SDKS else spec['compatibility_evidence']
                splash_file = 'types.ts' if sdk in VERIFIED_EXPO_SDKS and sdk >= 56 else 'withSplashScreen.ts'
                splash_doc = (f'https://github.com/expo/expo/blob/sdk-{sdk}/packages/expo-splash-screen/plugin/src/{splash_file}'
                              if sdk in VERIFIED_EXPO_SDKS else config_doc)
                if facts['stack'] == 'expo-native' and not spec.get('native_sync_evidence'):
                    raise ValueError('Expo has checked-in native directories; choose native profiles or document native_sync_evidence for config synchronization')
                if profile == 'expo-launcher':
                    if platform == 'ios':
                        add('icon',(1024,1024),'icon.png','opaque',background,asset.get('padding',0.15),
                            launcher=True, config_key='ios.icon', requirement=config_doc)
                    elif platform == 'android':
                        add('legacy',(1024,1024),'icon.png','opaque',background,asset.get('padding',0.15),
                            launcher=True, config_key='android.icon', requirement=config_doc)
                        add('foreground',(1024,1024),'foreground.png',padding=spec.get('adaptive_padding',0.27),
                            adaptive=True, config_key='android.adaptiveIcon.foregroundImage', requirement=DOCS['android'])
                        if spec.get('monochrome'):
                            add('monochrome',(1024,1024),'monochrome.png',padding=spec.get('adaptive_padding',0.27),
                                adaptive=True, monochrome=True, config_key='android.adaptiveIcon.monochromeImage', requirement=config_doc)
                    else:
                        raise ValueError('Expo launcher adapter supports ios/android only')
                elif profile == 'expo-splash':
                    size = spec.get('size', [512,512])
                    add('splash',size,'splash.png',padding=asset.get('padding',0.15),splash=True,
                        config_key=f'splash.{platform}', image_width=spec.get('image_width',100),
                        requirement=splash_doc)
                else:
                    raise ValueError(f'unknown Expo profile: {profile}')
            elif profile == 'rn-image':
                size = asset['display_size']
                scales = spec.get('scales', facts['asset_conventions']['density_scales'])
                if 1 not in scales or len(set(scales)) != len(scales) or any(s not in [1,2,3,4] for s in scales):
                    raise ValueError('RN density scales must be unique, include 1, and use 1/2/3/4')
                name = spec.get('name',asset_id)
                if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*',name):
                    raise ValueError('invalid bitmap base name')
                for scale in scales:
                    filename = name + (f'@{scale}x' if scale != 1 else '') + '.png'
                    add(f'{scale}x', [s*scale for s in size],filename,asset.get('background','transparent'),
                        background if asset.get('background') == 'opaque' else None,
                        asset.get('padding',0), density=scale, requirement=DOCS['rn'])
            elif profile == 'svg':
                if not facts['asset_conventions']['svg_component']:
                    raise ValueError('SVG runtime export requires existing react-native-svg support; editable SVG masters need no runtime support')
                add('svg',asset['display_size'],asset_id+'.svg',asset.get('background','transparent'),
                    editable_vector=True, requirement='Existing react-native-svg dependency; use SvgXml or configured transformer')
            elif profile == 'ios-appicon':
                catalog = relative(spec['catalog'])
                found = next((c for c in facts['ios_catalogs'] if c['path'] == catalog), None)
                contents = copy.deepcopy(found['contents'] if found else spec.get('catalog_contents'))
                if not contents or not contents.get('images'):
                    raise ValueError('iOS app icon requires existing catalog slots or an explicit catalog_contents plan verified against the selected Xcode target')
                if not catalog.endswith('.appiconset') or not catalog.startswith('ios/'):
                    raise ValueError('iOS catalog must be a selected ios/*.appiconset path')
                for i, slot in enumerate(contents['images']):
                    if slot.get('appearances'):
                        raise ValueError('appearance-specific iOS slots require separate artwork and a dedicated plan')
                    width,height = [float(v) for v in slot['size'].split('x')]
                    scale = float(slot.get('scale','1x').rstrip('x'))
                    filename = f'{asset_id}-{i}.png'
                    t = add(f'slot-{i}',[round(width*scale),round(height*scale)],filename,'opaque',background,
                            asset.get('padding',0.15),launcher=True,requirement=DOCS['ios'])
                    t['destination'] = f'{catalog}/{filename}'
                    slot['filename'] = filename
                meta(f'{base}/ios/Contents.json',f'{catalog}/Contents.json',contents)
            elif profile == 'android-launcher':
                resource = spec.get('resource')
                manifest = spec.get('manifest')
                found = next((v for v in facts['android_icons'] if v['manifest'] == manifest and v['attribute'] == 'icon'),None)
                resource = resource or (found['resource'] if found else None)
                if not resource or not re.fullmatch(r'@mipmap/[a-z][a-z0-9_]*',resource):
                    raise ValueError('Android launcher requires the actual @mipmap icon resource from the selected manifest or explicit inspected plan')
                if not manifest or manifest not in facts['files'] or not manifest.startswith('android/'):
                    raise ValueError('select an existing AndroidManifest.xml')
                if found and resource != found['resource']:
                    raise ValueError('resource differs from selected manifest; plan the manifest change explicitly outside this exporter')
                sdk = spec.get('compile_sdk')
                if sdk is None:
                    for lines in facts['native_build_settings'].values():
                        for line in lines:
                            match = re.search(r'compileSdk(?:Version)?\s*[=( ]\s*(\d+)',line)
                            if match:
                                sdk = int(match[1])
                if type(sdk) is not int or sdk < 26:
                    raise ValueError('adaptive native icons require an evidenced compile_sdk >=26; resolve build variables in the agent plan')
                if spec.get('monochrome') and sdk < 33:
                    raise ValueError('monochrome native metadata requires compile_sdk >=33')
                resource_name = resource.split('/')[1]
                round_entry = next((v for v in facts['android_icons'] if v['manifest']==manifest and v['attribute']=='roundIcon'),None)
                round_name = None
                if round_entry and round_entry['resource'] != resource:
                    if not re.fullmatch(r'@mipmap/[a-z][a-z0-9_]*',round_entry['resource']):
                        raise ValueError('unsupported roundIcon resource reference')
                    round_name = round_entry['resource'].split('/')[1]
                res = str(PurePosixPath(manifest).parent / 'res')
                for density,scale in DENSITIES.items():
                    for variant,dp in [('legacy',48),('foreground',108)]:
                        filename = resource_name + ('_foreground' if variant == 'foreground' else '') + '.png'
                        t = add(f'{variant}-{density}',[round(dp*scale)]*2,f'{density}-{filename}',
                                'opaque' if variant == 'legacy' else 'transparent',background if variant == 'legacy' else None,
                                asset.get('padding',0.15) if variant == 'legacy' else spec.get('adaptive_padding',0.27),
                                launcher=variant == 'legacy',adaptive=variant == 'foreground',requirement=DOCS['android'])
                        t['destination'] = f'{res}/mipmap-{density}/{filename}'
                        if variant=='legacy' and round_name:
                            rounded = add(f'round-{density}',[round(dp*scale)]*2,f'{density}-{round_name}.png',
                                          'mixed',background,asset.get('padding',0.15),round_canvas=True,edge_to_edge=True,launcher=True,requirement=DOCS['android'])
                            rounded['destination'] = f'{res}/mipmap-{density}/{round_name}.png'
                        if variant == 'foreground' and spec.get('monochrome'):
                            t = add(f'monochrome-{density}',[round(dp*scale)]*2,f'{density}-{resource_name}_monochrome.png',
                                    padding=spec.get('adaptive_padding',0.27),adaptive=True,monochrome=True,requirement=DOCS['android'])
                            t['destination'] = f'{res}/mipmap-{density}/{resource_name}_monochrome.png'
                xml = ('<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
                       f'  <background android:drawable="@color/{resource_name}_background" />\n'
                       f'  <foreground android:drawable="@mipmap/{resource_name}_foreground" />\n')
                meta(f'{base}/android/adaptive-v26.xml', f'{res}/mipmap-anydpi-v26/{resource_name}.xml',xml+'</adaptive-icon>\n')
                if spec.get('monochrome'):
                    meta(f'{base}/android/adaptive-v33.xml',f'{res}/mipmap-anydpi-v33/{resource_name}.xml',
                         xml+f'  <monochrome android:drawable="@mipmap/{resource_name}_monochrome" />\n</adaptive-icon>\n')
                if round_name:
                    meta(f'{base}/android/round-adaptive-v26.xml',f'{res}/mipmap-anydpi-v26/{round_name}.xml',xml+'</adaptive-icon>\n')
                    if spec.get('monochrome'):
                        meta(f'{base}/android/round-adaptive-v33.xml',f'{res}/mipmap-anydpi-v33/{round_name}.xml',
                             xml+f'  <monochrome android:drawable="@mipmap/{resource_name}_monochrome" />\n</adaptive-icon>\n')
                meta(f'{base}/android/colors.xml',f'{res}/values/{resource_name}_background.xml',
                     f'<resources><color name="{resource_name}_background">{background}</color></resources>\n')
            else:
                raise ValueError(f'unsupported export profile: {profile}; specify an evidenced adapter instead of guessing')
    for target in targets:
        for key in ['width','height']:
            if type(target[key]) is not int or not 1 <= target[key] <= 4096:
                raise ValueError('export dimensions must be integer pixels in 1..4096')
        if not 0 <= target.get('padding',0) < 0.5:
            raise ValueError('padding must be >=0 and <0.5')
        if target['id'] in ids:
            raise ValueError('duplicate generated asset id')
        ids.add(target['id'])
    for target in targets + metadata:
        path = relative(target.get('path'))
        destination = relative(target['destination'])
        if not path.startswith('exports/'):
            raise ValueError(f'generated output must live under exports/: {path}')
        if path.casefold() in names or destination.casefold() in destinations:
            hint = (' rn-image bitmaps are one cross-platform bundle asset: export them once with platform "shared"'
                    ' (and include "shared" in plan platforms) instead of per ios/android.') if target.get('profile') == 'rn-image' else ''
            raise ValueError(f'duplicate/colliding generated output or integration destination: {destination}.{hint}')
        names.add(path.casefold())
        destinations.add(destination.casefold())
    return targets, metadata
