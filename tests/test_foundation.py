import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'mobile-asset-studio'
ENV = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
spec = importlib.util.spec_from_file_location('pack', SKILL / 'scripts' / 'pack.py')
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)


class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='asset studio tests ')
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name).resolve() / 'app with spaces'
        self.project.mkdir()

    def cli(self, script, *args, ok=True, cwd=None):
        result = subprocess.run([sys.executable, str(script), *map(str, args)], cwd=cwd or self.project,
                                env=ENV, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def install(self, target='both', ok=True):
        return self.cli(ROOT / 'scripts' / 'install.py', '--project', self.project, '--target', target, ok=ok)

    def init(self, *extra, ok=True, script=None):
        result = self.cli(script or SKILL / 'scripts' / 'pack.py', 'init', '--app-root', self.project,
                          '--app-name', 'Vườn Nhỏ', '--families', 'app-icon', *extra, ok=ok)
        return Path(result.stdout.strip()) if ok else result

    def destination(self, host='.agents'):
        return self.project / host / 'skills' / 'mobile-asset-studio'

    def test_installs_complete_folder_and_repeats(self):
        for _ in range(2):
            self.install()
        for host in ['.agents', '.claude']:
            for source in SKILL.rglob('*'):
                if source.is_file():
                    self.assertEqual(source.read_bytes(), (self.destination(host) / source.relative_to(SKILL)).read_bytes())

    def test_target_selection(self):
        self.install('codex')
        self.assertTrue(self.destination().is_dir())
        self.assertFalse(self.destination('.claude').exists())
        self.install('claude')
        self.assertTrue(self.destination('.claude').is_dir())

    def test_modified_install_blocks_both_before_replacement(self):
        self.install()
        modified = self.destination('.claude') / 'SKILL.md'
        modified.write_text('local edits')
        before = (self.destination() / 'SKILL.md').stat().st_mtime_ns
        result = self.install(ok=False)
        self.assertIn('locally modified', result.stderr)
        self.assertEqual(modified.read_text(), 'local edits')
        self.assertEqual((self.destination() / 'SKILL.md').stat().st_mtime_ns, before)

    def test_added_and_deleted_files_block_replacement(self):
        self.install('codex')
        added = self.destination() / 'notes.txt'
        added.write_text('keep')
        self.install('codex', ok=False)
        added.unlink()
        (self.destination() / 'SKILL.md').unlink()
        self.install('codex', ok=False)

    def test_unmanaged_different_install_is_preserved(self):
        dest = self.destination()
        dest.mkdir(parents=True)
        (dest / 'SKILL.md').write_text('custom')
        self.install('codex', ok=False)
        self.assertEqual((dest / 'SKILL.md').read_text(), 'custom')

    def test_unmanaged_identical_install_can_be_adopted(self):
        import shutil
        shutil.copytree(SKILL, self.destination())
        self.install('codex')
        self.assertTrue((self.destination() / '.mobile-asset-studio-install.json').is_file())

    def test_clean_version_can_upgrade(self):
        self.install('codex')
        dest = self.destination()
        old = dest / 'retired.md'
        old.write_text('old distributed resource')
        import hashlib
        receipt_path = dest / '.mobile-asset-studio-install.json'
        receipt = json.loads(receipt_path.read_text())
        receipt['files']['retired.md'] = hashlib.sha256(old.read_bytes()).hexdigest()
        receipt_path.write_text(json.dumps(receipt))
        self.install('codex')
        self.assertFalse(old.exists())

    def test_symlink_install_is_rejected(self):
        outside = Path(self.temp.name) / 'outside'
        outside.mkdir()
        (self.project / '.agents').symlink_to(outside, target_is_directory=True)
        self.install('codex', ok=False)
        self.assertEqual(list(outside.iterdir()), [])

    def test_names_preserve_identity_and_sanitize(self):
        self.assertEqual(pack.folder_name('Vườn Nhỏ'), 'Vườn Nhỏ')
        self.assertEqual(pack.folder_name('NORTH / LINE'), 'NORTH _ LINE')
        self.assertEqual(pack.folder_name('CON'), '_CON')
        self.assertEqual(pack.folder_name('Cafe\u0301'), 'Café')
        with self.assertRaises(ValueError):
            pack.folder_name('...')
        output = self.init()
        self.assertEqual(output.name, 'Vườn Nhỏ_mobile_assets')
        self.assertEqual(pack.validate(output)['app']['display_name'], 'Vườn Nhỏ')
        self.assertFalse((output / 'exports' / 'splash').exists())

    def test_override_parent_and_existing_pack(self):
        output = self.init('--output-parent', 'art packs', '--folder-name', 'Launch:One')
        self.assertEqual(output, self.project / 'art packs' / 'Launch_One')
        self.init('--output-parent', 'art packs', '--folder-name', 'Launch:One', ok=False)
        self.assertTrue((output / 'manifest.json').is_file())

    def test_absolute_output_parent_and_path_override_containment(self):
        output = self.init('--output-parent', Path(self.temp.name) / 'separate packs', '--folder-name', '../Outside')
        self.assertEqual(output.parent, Path(self.temp.name).resolve() / 'separate packs')
        self.assertEqual(output.name, '_Outside')

    def test_portable_installed_runtime_for_both_hosts(self):
        self.install()
        for host in ['.agents', '.claude']:
            dest = self.destination(host)
            for md in dest.rglob('*.md'):
                for target in re.findall(r'\]\(([^)]+)\)', md.read_text()):
                    if '://' in target:
                        continue
                    self.assertTrue((md.parent / target).is_file(), target)
            output = self.init('--folder-name', host[1:] + '-pack', script=dest / 'scripts' / 'pack.py')
            self.cli(dest / 'scripts' / 'pack.py', 'validate', output)

    def completed_pack(self):
        output = self.init()
        master = output / 'sources' / 'app-icon' / 'master.svg'
        master.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"/>')
        export = output / 'exports' / 'app-icon' / 'icon.svg'
        export.write_bytes(master.read_bytes())
        data = pack.validate(output)
        data['assets'] = [{'id':'icon-ios', 'family':'app-icon', 'purpose':'Home icon', 'platform':'ios',
            'file_path':'exports/app-icon/icon.svg', 'dimensions':{'width':24,'height':24,'unit':'px'},
            'background':'transparent', 'source_master':'sources/app-icon/master.svg', 'status':'complete',
            'review':{'method':'Synthetic test record, not a production review', 'result':'passed'}, 'notes':''}]
        return output, data

    def write_manifest(self, output, data):
        (output / 'manifest.json').write_text(json.dumps(data))

    def test_manifest_completed_files_and_scope(self):
        output, data = self.completed_pack()
        self.write_manifest(output, data)
        pack.validate(output)
        for key, bad in [('family','splash'), ('platform','web'), ('dimensions',{'width':0,'height':24,'unit':'px'}),
                         ('source_master',None), ('review',None), ('file_path','exports/missing.png')]:
            original = data['assets'][0][key]
            data['assets'][0][key] = bad
            self.write_manifest(output, data)
            with self.assertRaises(ValueError, msg=key):
                pack.validate(output)
            data['assets'][0][key] = original

    def test_unfinished_assets_have_no_deliverable(self):
        output, data = self.completed_pack()
        asset = data['assets'][0]
        asset['status'] = 'blocked'
        self.write_manifest(output, data)
        with self.assertRaises(ValueError):
            pack.validate(output)
        asset.update(file_path=None, review=None, notes='No export tool available')
        self.write_manifest(output, data)
        pack.validate(output)

    def test_manifest_path_escapes_and_duplicate_ids(self):
        output, data = self.completed_pack()
        export = output / 'exports' / 'app-icon' / 'icon.svg'
        export.unlink()
        external = self.project / 'outside.svg'
        external.write_text('<svg/>')
        export.symlink_to(external)
        self.write_manifest(output, data)
        with self.assertRaises(ValueError):
            pack.validate(output)
        export.unlink()
        export.write_text('<svg/>')
        data['assets'].append(dict(data['assets'][0]))
        self.write_manifest(output, data)
        with self.assertRaises(ValueError):
            pack.validate(output)


if __name__ == '__main__':
    unittest.main()
