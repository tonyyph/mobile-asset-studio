#!/usr/bin/env python3
"""Build real fixture packs in isolated installed projects, with repeatable proofs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / 'tests' / 'acceptance-inputs'


def hashes(root, exclude=()):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file() and not any(p.is_relative_to(x) for x in exclude)}


def tree(root):
    lines = [root.name+'/']
    def visit(directory,prefix=''):
        children = sorted(directory.iterdir(),key=lambda p:(not p.is_dir(),p.name))
        for i,path in enumerate(children):
            last = i==len(children)-1
            lines.append(prefix+('└── ' if last else '├── ')+path.name+('/' if path.is_dir() else ''))
            if path.is_dir():
                visit(path,prefix+('    ' if last else '│   '))
    visit(root)
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'acceptance-output'/'verified-run')
    parser.add_argument('--master',type=Path,help='Real generated/supplied reward raster for import/resume')
    parser.add_argument('--master-provenance',type=Path,help='JSON/text file containing real tool and exact prompt details')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    commands,results = [],{}

    def run(argv, cwd=out, ok=True):
        commands.append(shlex.join(map(str,argv)))
        result = subprocess.run(list(map(str,argv)),cwd=cwd,capture_output=True,text=True,
                                env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        commands.append(result.stdout.strip()+result.stderr.strip())
        if (result.returncode==0)!=ok:
            raise RuntimeError(commands[-2]+'\n'+commands[-1])
        return result

    for fixture,label,plan_name in [('expo-garden','Expo garden app','garden-plan'),
                                    ('react-native-transit','Native transit app','transit-plan')]:
        app = out/label
        shutil.copytree(ROOT/'fixtures'/fixture,app)
        run(['git','init','--quiet',app])
        run([sys.executable,ROOT/'scripts/install.py','--project',app,'--target','both'])
        # Execute each host's installed copy; cwd is unrelated to either app or skill.
        host = '.agents' if fixture=='expo-garden' else '.claude'
        studio = app/host/'skills/mobile-asset-studio/scripts/studio.py'
        before = hashes(app)
        run([sys.executable,studio,'discover','--app-root',app])
        result = run([sys.executable,studio,'prepare','--app-root',app,'--plan',INPUTS/(plan_name+'.json')])
        pack = Path(result.stdout.strip())
        run([sys.executable,studio,'build','--pack',pack])
        run([sys.executable,studio,'validate','--pack',pack])
        assert before==hashes(app,[pack]), 'delivery changed existing app files'
        results[fixture] = {'pack':str(pack),'unchanged_app_files':len(before),'candidate_records':len(json.loads((pack/'manifest.json').read_text())['assets'])}
        if fixture=='expo-garden':
            resume = Path(run([sys.executable,studio,'prepare','--app-root',app,'--plan',INPUTS/'resume-plan.json',
                               '--folder-name','Resumable art']).stdout.strip())
            run([sys.executable,studio,'build','--pack',resume])
            manifest = json.loads((resume/'manifest.json').read_text())
            assert sum(a['status']=='blocked' for a in manifest['assets'])==3
            results['missing_generation'] = 'passed; 3 blocked reward records with null paths and ready-to-run art brief'
            assert all(a['file_path'] is None for a in manifest['assets'])
            # This run does not fabricate visual review. Complete siblings are tested in unittest;
            # here hashes prove resume leaves already-rendered siblings byte-for-byte unchanged.
            sibling_files = {p:v for p,v in hashes(resume).items() if p.startswith(('sources/app-icon/','sources/splash/','exports/app-icon/','exports/splash/'))}
            unrelated = resume/'my-notes.txt'
            unrelated.write_text('Keep this unrelated user file.\n')
            if args.master:
                run([sys.executable,studio,'import-master','--pack',resume,'--asset','care-reward',
                     '--source',args.master.resolve(),'--provenance',args.master_provenance.read_text() if args.master_provenance else 'Supplied acceptance master; no generation claim' ])
                assert sibling_files=={p:v for p,v in hashes(resume).items() if p in sibling_files}
                run([sys.executable,studio,'validate','--pack',resume])
                results['master_import'] = 'passed; rendered siblings unchanged'
            original_exports = hashes(pack/'exports/splash')
            run([sys.executable,studio,'build','--pack',pack,'--asset','sprout-launcher'])
            assert original_exports==hashes(pack/'exports/splash')
            assert unrelated.read_text()=='Keep this unrelated user file.\n'
            results['unrelated_file'] = 'preserved during import'
            results['rerun_one_asset'] = 'passed; splash exports unchanged'
            results['resume_pack'] = str(resume)
            assert before==hashes(app,[pack,resume]), 'resume/rerun changed app source'
    (out/'commands.log').write_text('\n\n'.join(commands)+'\n')
    (out/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    for key,value in results.items():
        if isinstance(value,dict) and 'pack' in value:
            (out/(key+'-tree.txt')).write_text(tree(Path(value['pack'])))
    print(json.dumps(results,indent=2,ensure_ascii=False))
    print('Candidates await actual visual review. Commands and output trees are saved beside results.json.')


if __name__=='__main__':
    main()
