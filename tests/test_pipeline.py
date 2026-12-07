import copy
import hashlib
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
SCRIPTS = ROOT/'skills/mobile-asset-studio/scripts'
sys.path.insert(0,str(SCRIPTS))
from discovery import discover
from targets import expand

HAS_GRAPHICS = bool(importlib.util.find_spec('PIL') and importlib.util.find_spec('resvg_py'))


@unittest.skipUnless(HAS_GRAPHICS, 'Install the canonical scripts/requirements.txt for pipeline acceptance')
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='mobile studio test ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.app = self.base/'App with spaces'
        shutil.copytree(ROOT/'fixtures/expo-garden',self.app)
        self.studio = SCRIPTS/'studio.py'

    def run_cli(self,*args,ok=True):
        result = subprocess.run([sys.executable,str(self.studio),*map(str,args)],cwd=self.base,
                                capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        self.assertEqual(result.returncode==0,ok,result.stdout+result.stderr)
        return result

    def prepare(self,name='garden-plan'):
        return Path(self.run_cli('prepare','--app-root',self.app,'--plan',ROOT/'tests/acceptance-inputs'/f'{name}.json').stdout.strip())

    def build(self,pack,*extra,ok=True):
        return self.run_cli('build','--pack',pack,*extra,ok=ok)

    def review(self,pack,asset='all'):
        return self.run_cli('review','--pack',pack,'--asset',asset,'--reviewer','synthetic acceptance reviewer',
                            '--notes','Test-only attestation; this test does not claim actual visual inspection')

    def snapshot(self,root):
        return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}

    def change_plan(self,transform):
        source = ROOT/'tests/acceptance-inputs/garden-plan.json'
        plan = json.loads(source.read_text())
        transform(plan)
        for asset in plan['assets']:
            if asset.get('master'):
                asset['master'] = str(source.parent/asset['master'])
        path = self.base/'plan.json'
        path.write_text(json.dumps(plan))
        return path

    def test_copied_checkout_never_integrates_into_original(self):
        pack = self.prepare()
        self.build(pack)
        self.review(pack)
        original = self.snapshot(self.app)
        copy_app = self.base/'Copied checkout'
        shutil.copytree(self.app,copy_app)
        copied_pack = copy_app/pack.name
        self.build(copied_pack,'--asset','sprout-splash')
        self.review(copied_pack,'sprout-splash')
        guide = (copied_pack/'INTEGRATION.md').read_text()
        self.assertIn(str(copy_app),guide)
        self.assertNotIn(str(self.app)+'/',guide)
        self.run_cli('integrate','--pack',copied_pack)
        self.assertEqual(original,self.snapshot(self.app))
        self.assertIn('ios',json.loads((copy_app/'app.json').read_text())['expo'])
        lone = self.base/'Lone pack'
        shutil.copytree(copied_pack,lone)
        result = self.run_cli('integrate','--pack',lone,ok=False)
        self.assertIn('--app-root',result.stderr)

    def test_supplied_references_travel_with_pack(self):
        silhouette = self.base/'supplied'/'user silhouette.svg'
        silhouette.parent.mkdir()
        silhouette.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><path d="M8 8h48v48z"/></svg>')
        def transform(plan):
            reward = plan['assets'][0]
            reward.update(id='illustrated-reward',method='image-generation',master=None,art_brief='Use the supplied silhouette.',
                          references=[str(silhouette)])
            plan['assets'] = [reward]
        pack = Path(self.run_cli('prepare','--app-root',self.app,'--plan',self.change_plan(transform)).stdout.strip())
        self.build(pack)
        copied = pack/'sources/app-icon/illustrated-reward/references/user silhouette.svg'
        self.assertEqual(copied.read_bytes(),silhouette.read_bytes())
        self.assertIn('references/user silhouette.svg',(pack/'handoff/illustrated-reward-art-brief.md').read_text())
        self.assertIn('references/user silhouette.svg',(pack/'design-brief.md').read_text())
        art = (pack/'handoff/illustrated-reward-art-brief.md').read_text()
        self.assertIn('Transparent background required',art)
        self.assertIn('at least 881x881 px',art)  # round(1024*(1-2*0.07)) for the iOS icon
        self.assertIn('foreground',art)
        from PIL import Image
        opaque = self.base/'opaque master.png'
        from PIL import ImageDraw
        raster = Image.new('RGBA',(1400,1400),'#F5F0E5')
        ImageDraw.Draw(raster).ellipse((400,400,1000,1000),fill='#173C32')
        raster.save(opaque)
        before = self.snapshot(pack)
        result = self.run_cli('import-master','--pack',pack,'--asset','illustrated-reward','--source',opaque,
                              '--provenance','synthetic opaque test raster',ok=False)
        self.assertIn('fully opaque',result.stderr)
        self.assertEqual(before,self.snapshot(pack))

    def test_actionable_plan_errors(self):
        bad = self.base/'bad.svg'
        bad.write_text('<svg xmlns="http://www.w3.org/2000/svg" a="1" a="2"/>')
        def malformed(plan):
            plan['assets'] = plan['assets'][:1]
            plan['assets'][0]['master'] = str(bad)
        result = self.run_cli('prepare','--app-root',self.app,'--plan',self.change_plan(malformed),ok=False)
        self.assertIn('malformed SVG master bad.svg',result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        def per_platform(plan):
            plan['assets'] = plan['assets'][:1]
            plan['assets'][0]['exports'] = [{'profile':'rn-image','platform':p,'destination':'src/assets'} for p in ['ios','android']]
        result = self.run_cli('prepare','--app-root',self.app,'--plan',self.change_plan(per_platform),ok=False)
        self.assertIn('platform "shared"',result.stderr)

    def test_enlarged_previews_add_no_halo(self):
        from PIL import Image
        sys.path.insert(0,str(SCRIPTS))
        from graphics import fit
        glyph = Image.new('RGBA',(28,28),(0,0,0,0))
        for x in range(8,20):
            for y in range(8,20):
                glyph.putpixel((x,y),(0x17,0x3C,0x32,255 if 9<x<18 and 9<y<18 else 128))
        thumb = fit(glyph,(160,160))
        tile = Image.new('RGBA',thumb.size,(0x17,0x3C,0x32,255))
        tile.alpha_composite(thumb)
        deviation = max(max(abs(a-b) for a,b in zip(px[:3],(0x17,0x3C,0x32))) for px in tile.get_flattened_data())
        self.assertLessEqual(deviation,1)

    def test_installed_workflow_paths_and_source_read_only(self):
        subprocess.run([sys.executable,str(ROOT/'scripts/install.py'),'--project',str(self.app),'--target','both'],check=True,capture_output=True)
        self.studio = self.app/'.claude/skills/mobile-asset-studio/scripts/studio.py'
        before = self.snapshot(self.app)
        pack = self.prepare()
        self.build(pack)
        self.review(pack)
        self.run_cli('validate','--pack',pack)
        after = {k:v for k,v in self.snapshot(self.app).items() if not k.startswith(pack.name+'/')}
        self.assertEqual(before,after)
        manifest = json.loads((pack/'manifest.json').read_text())
        self.assertTrue(all(a['status']=='complete' and (pack/a['file_path']).is_file() for a in manifest['assets']))

    def test_missing_master_import_preserves_approved_siblings_and_unrelated_files(self):
        from PIL import Image,ImageDraw
        pack = self.prepare('resume-plan')
        self.build(pack)
        self.review(pack,'sprout-launcher')
        self.review(pack,'sprout-splash')
        old = self.snapshot(pack/'exports/app-icon')
        note = pack/'notes from user.txt'
        note.write_text('keep me')
        source = self.base/'supplied.png'
        image = Image.new('RGB',(1024,1024),'#F5F0E5')
        ImageDraw.Draw(image).ellipse((256,256,768,768),fill='#173C32')
        image.save(source)
        self.run_cli('import-master','--pack',pack,'--asset','care-reward','--source',source,'--provenance','Supplied synthetic test master; not an image-generation test')
        self.assertEqual(old,self.snapshot(pack/'exports/app-icon'))
        data = json.loads((pack/'manifest.json').read_text())
        self.assertEqual(sum(a['status']=='complete' for a in data['assets']),6)
        self.assertEqual(sum(a['status']=='planned' for a in data['assets']),3)
        self.assertEqual(note.read_text(),'keep me')
        self.assertNotIn('Pending artwork',(pack/'handoff/care-reward-art-brief.md').read_text())
        before_retry = self.snapshot(pack)
        tiny = self.base/'too small.png'
        Image.new('RGB',(32,32),'green').save(tiny)
        self.run_cli('import-master','--pack',pack,'--asset','care-reward','--source',tiny,'--provenance','Rejected insufficient master',ok=False)
        self.assertEqual(before_retry,self.snapshot(pack))

    def test_rerun_one_asset_preserves_completed_siblings(self):
        pack = self.prepare()
        self.build(pack)
        self.review(pack)
        splash = self.snapshot(pack/'exports/splash')
        self.build(pack,'--asset','sprout-launcher')
        data = json.loads((pack/'manifest.json').read_text())
        self.assertEqual(splash,self.snapshot(pack/'exports/splash'))
        self.assertEqual(sum(a['status']=='complete' for a in data['assets']),2)

    def test_manual_edit_and_failed_import_preserve_last_pack(self):
        pack = self.prepare()
        self.build(pack)
        before = self.snapshot(pack)
        bad = self.base/'bad.png'
        bad.write_text('not a real image')
        self.run_cli('import-master','--pack',pack,'--asset','sprout-launcher','--source',bad,'--provenance','test',ok=False)
        self.assertEqual(before,self.snapshot(pack))
        export = next((pack/'exports').rglob('*.png'))
        export.write_bytes(b'manual edit')
        before = self.snapshot(pack)
        self.build(pack,'--asset','sprout-launcher',ok=False)
        self.assertEqual(before,self.snapshot(pack))

    def test_unrelated_collision_is_detected_before_commit(self):
        pack = self.prepare()
        target = pack/'exports/app-icon/sprout-launcher/ios/icon.png'
        target.parent.mkdir(parents=True)
        target.write_text('user data')
        self.build(pack,ok=False)
        self.assertEqual(target.read_text(),'user data')
        self.assertEqual(json.loads((pack/'manifest.json').read_text())['assets'][0]['status'],'planned')

    def test_duplicate_destinations_rejected(self):
        path = self.change_plan(lambda p:p['assets'][0]['exports'].append(copy.deepcopy(p['assets'][0]['exports'][0])))
        result = self.run_cli('prepare','--app-root',self.app,'--plan',path,ok=False)
        self.assertIn('duplicate',result.stderr)
        self.assertFalse((self.app/'Vườn Nhỏ_mobile_assets').exists())

    def test_transparent_image_failures(self):
        from PIL import Image,ImageDraw
        from graphics import check_image
        target = {'width':24,'height':24,'background':'transparent'}
        for color in [(255,255,255,255),(0,0,0,0)]:
            with self.assertRaises(ValueError):
                check_image(Image.new('RGBA',(24,24),color),target)
        image = Image.new('RGBA',(24,24))
        ImageDraw.Draw(image).rectangle((0,4,12,18),fill='black')
        with self.assertRaises(ValueError):
            check_image(image,target)
        image = Image.new('RGBA',(24,24))
        ImageDraw.Draw(image).rectangle((4,4,18,18),fill='black')
        check_image(image,target)

    def test_native_profiles_use_existing_metadata(self):
        app = self.base/'Native app'
        shutil.copytree(ROOT/'fixtures/react-native-transit',app)
        catalog = app/'ios/TransitBoard/Assets.xcassets/AppIcon.appiconset'
        catalog.mkdir(parents=True)
        contents = {'images':[{'idiom':'iphone','size':'60x60','scale':'2x'},
                              {'idiom':'ios-marketing','size':'1024x1024','scale':'1x'}],
                    'info':{'author':'fixture','version':1}}
        (catalog/'Contents.json').write_text(json.dumps(contents))
        manifest = app/'android/app/src/main/AndroidManifest.xml'
        manifest.write_text(manifest.read_text().replace('android:label=', 'android:icon="@mipmap/launcher_custom" android:roundIcon="@mipmap/launcher_custom_round" android:label='))
        facts = discover(app)
        plan = json.loads((ROOT/'tests/acceptance-inputs/garden-plan.json').read_text())
        plan['assets'] = [plan['assets'][0]]
        asset = plan['assets'][0]
        asset['exports'] = [{'profile':'ios-appicon','platform':'ios','catalog':str(catalog.relative_to(app))},
                            {'profile':'android-launcher','platform':'android','manifest':str(manifest.relative_to(app)),'monochrome':True,'compile_sdk':35}]
        targets,metadata = expand(plan,facts)
        ios = [t for t in targets if t['platform']=='ios']
        self.assertEqual([t['width'] for t in ios],[120,1024])
        self.assertTrue(any(m['destination'].endswith('mipmap-anydpi-v33/launcher_custom.xml') for m in metadata))
        self.assertTrue(all('launcher_custom' in t['destination'] for t in targets if t['platform']=='android'))
        # Run complete native export/metadata pipeline, not just expansion.
        plan['evidence'] = [{'kind':'observed','location':'app.json','value':'Native display name and target'}]
        asset['master'] = str(ROOT/'tests/acceptance-inputs/masters/sprout.svg')
        path = self.base/'native-plan.json'
        path.write_text(json.dumps(plan))
        pack = Path(self.run_cli('prepare','--app-root',app,'--plan',path).stdout.strip())
        self.build(pack)
        self.review(pack)
        self.run_cli('validate','--pack',pack)
        self.assertTrue((pack/'exports/app-icon/sprout-launcher/ios/Contents.json').is_file())

    def test_opt_in_integration_only_after_review(self):
        pack = self.prepare()
        self.build(pack)
        self.run_cli('integrate','--pack',pack,ok=False)
        self.review(pack)
        config_before = json.loads((self.app/'app.json').read_text())
        self.run_cli('integrate','--pack',pack)
        config_after = json.loads((self.app/'app.json').read_text())
        self.assertEqual(config_before['expo']['name'],config_after['expo']['name'])
        self.assertTrue((self.app/config_after['expo']['ios']['icon']).is_file())
        self.assertIn('plugins',config_after['expo'])

    def test_ui_glyph_densities_svg_and_preserved_geometry(self):
        from PIL import Image
        master = ROOT/'tests/acceptance-inputs/masters/check.svg'
        package = json.loads((self.app/'package.json').read_text())
        package['dependencies']['react-native-svg'] = 'fixture-present'
        (self.app/'package.json').write_text(json.dumps(package))
        def transform(plan):
            plan['platforms'] = ['ios']
            plan['assets'] = [plan['assets'][0]]
            asset = plan['assets'][0]
            asset.update(id='completion',family='in-app',role='completion status',purpose='Completion glyph',
                         master=str(master),display_size=[24,24],padding=0,background='transparent')
            asset['exports'] = [{'profile':'rn-image','platform':'ios','scales':[1,2,3],'destination':'src/assets/icons'},
                                {'profile':'svg','platform':'ios','destination':'src/assets/icons'}]
        path = self.change_plan(transform)
        pack = Path(self.run_cli('prepare','--app-root',self.app,'--plan',path).stdout.strip())
        self.build(pack)
        self.review(pack)
        self.run_cli('validate','--pack',pack)
        self.assertEqual((pack/'sources/in-app/completion/master.svg').read_bytes(),master.read_bytes())
        for scale in [1,2,3]:
            suffix = f'@{scale}x' if scale!=1 else ''
            with Image.open(pack/f'exports/in-app/completion/ios/completion{suffix}.png') as image:
                self.assertEqual(image.size,(24*scale,24*scale))
                self.assertEqual(image.getchannel('A').getextrema(),(0,255))

    def test_adapter_requires_actual_capability_probe(self):
        adapter = self.base/'not a generator.py'
        adapter.write_text('import json; print(json.dumps({"protocol":1,"image_generation":False}))')
        result = self.run_cli('capabilities','--generator',json.dumps([sys.executable,str(adapter)]),ok=False)
        self.assertIn('did not expose image generation',result.stderr)

    def test_contact_sheets_do_not_crop_actual_size(self):
        from PIL import Image
        from graphics import preview_sheet
        pack = self.prepare()
        self.build(pack)
        state = json.loads((pack/'.studio-state.json').read_text())
        target = dict(state['targets'][0], display_size=[280,210])
        sheet = preview_sheet(pack,[(target,pack/target['path'])],'#10151C','#F5F0E5')
        self.assertGreaterEqual(sheet.height,2*210+44)
        self.assertGreaterEqual(sheet.width,6*(2*280+20))
        Image.open(pack/'previews/app-icon/sprout-launcher-contact-sheet.png').verify()


class DiscoveryTests(unittest.TestCase):
    def test_fixtures_and_dynamic_config_are_static(self):
        self.assertEqual(discover(ROOT/'fixtures/expo-garden')['display_name'],'Vườn Nhỏ')
        self.assertEqual(discover(ROOT/'fixtures/react-native-transit')['stack'],'react-native')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT/'fixtures/expo-garden',root/'App')
            app = root/'App'
            (app/'app.config.js').write_text("throw new Error('DO NOT EXECUTE');")
            self.assertIsNone(discover(app)['display_name'])
            self.assertEqual(discover(app,'Explicit Target')['display_name'],'Explicit Target')
            (app/'ios').mkdir()
            self.assertEqual(discover(app,'Explicit Target')['stack'],'expo-native')

    def test_monorepo_ambiguity_and_pack_exclusion(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ['one','two']:
                shutil.copytree(ROOT/'fixtures/expo-garden',root/name)
            with self.assertRaisesRegex(ValueError,'Which app target'):
                discover(root)
            app = root/'one'
            for name in ['custom-output','node_modules']:
                folder = app/name
                folder.mkdir()
                (folder/'secret.ts').write_text('unused')
                (folder/'manifest.json').write_text('{}')
                (folder/'design-brief.md').write_text('Generated')
            paths = discover(app)['files']
            self.assertFalse(any('secret.ts' in p for p in paths))


if __name__=='__main__':
    unittest.main()
