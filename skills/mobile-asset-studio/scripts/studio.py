#!/usr/bin/env python3
"""Plan-driven mobile artwork production, resume, review and opt-in integration."""
import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from compose import compose, search as glyph_search
from discovery import discover
from graphics import capabilities, export_svg, family_sheet, launcher_sheet, load_master, preview_sheet, render, svg_geometry, verify_file
from pack import FAMILIES, contained_file, folder_name, validate as validate_manifest
from targets import expand, relative

STATE = '.studio-state.json'
SCRIPT = Path(__file__).resolve()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def owned_path(root, rel):
    relative(rel)
    path = root / rel
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('generated path escapes pack through a symlink')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def verify_owned(root, state):
    for rel, expected in state['files'].items():
        path = contained_file(root, rel)
        if digest(path) != expected:
            raise ValueError(f'generated file was manually edited: {rel}; preserve changes outside the pack and use import-master for intentional revisions')


@contextmanager
def transaction(destination, new=False):
    destination = destination.expanduser().absolute()
    destination.parent.mkdir(parents=True, exist_ok=True)
    lock = destination.parent / ('.' + destination.name + '.studio-lock')
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
    except FileExistsError as error:
        raise ValueError(f'pack is locked: {lock}; remove a stale lock only after confirming no writer is running') from error
    try:
        if destination.is_symlink():
            raise ValueError('pack destination must not be a symlink')
        if new and destination.exists():
            raise ValueError('output already exists; use build/import-master or a new folder name')
        with tempfile.TemporaryDirectory(prefix='.studio-stage-', dir=destination.parent) as temp:
            stage = Path(temp) / 'pack'
            old = Path(temp) / 'previous'
            if not new:
                state = read(destination / STATE)
                verify_owned(destination, state)
                shutil.copytree(destination, stage, symlinks=True)
                before = set(state['files'])
            else:
                stage.mkdir()
                before = set()
            yield stage
            # Existing unrelated files are preserved; new generated files may not take over their names.
            state = read(stage / STATE)
            for rel in state['files']:
                if rel not in before and (destination / rel).exists():
                    raise ValueError(f'new generated path collides with an unrelated user file: {rel}')
            if not new:
                verify_owned(destination, read(destination / STATE))
                destination.rename(old)
            try:
                stage.rename(destination)
            except OSError:
                if old.exists():
                    old.rename(destination)
                raise
    finally:
        lock.unlink(missing_ok=True)


def save_state(root, state, generated):
    state['files'].update({rel: digest(contained_file(root, rel)) for rel in generated})
    # Guard against accidentally deleted generated files as well as edited ones.
    for rel in state['files']:
        contained_file(root, rel)
    dump(root / STATE, state)


def locate(output, state, facts, explicit=None):
    """Re-anchor the selected app and current tooling after a checkout, pack or venv moves.

    Recorded absolute paths are provenance only. Writes and handoff commands use the app
    found relative to the pack (or an explicit --app-root) after an identity check, so a
    copied checkout can never write into the checkout it was copied from.
    """
    if explicit is not None:
        app = explicit.expanduser().resolve()
    elif state.get('app_from_pack'):
        app = (output / state['app_from_pack']).resolve()
    else:
        app = Path(facts['app_root'])
    try:
        current = discover(app, facts['display_name']) if app.is_dir() else None
    except ValueError:
        current = None
    if not current or current['stack'] != facts['stack'] or current['name_candidates'] != facts['name_candidates']:
        raise ValueError(f'selected app not found, or its identity differs from discovery, at {app}; '
                         'pass --app-root with the checkout this pack belongs to')
    state.update(output=str(output), script=str(SCRIPT), python=sys.executable,
                 app_root=str(app), app_from_pack=os.path.relpath(app, output))
    return app


def validate_plan(plan, facts):
    if plan.get('version') != 1 or not isinstance(plan.get('assets'), list) or not plan['assets']:
        raise ValueError('plan requires version 1 and a nonempty assets array')
    if not plan.get('platforms') or any(p not in ['ios','android','web','shared'] for p in plan['platforms']):
        raise ValueError('plan must explicitly select supported platforms')
    if len(set(plan['platforms'])) != len(plan['platforms']):
        raise ValueError('duplicate platform')
    supported = facts['config'].get('platforms')
    if supported and any(p not in supported and p != 'shared' for p in plan['platforms']):
        raise ValueError('requested platform excluded by app configuration')
    if not facts['display_name']:
        raise ValueError('display name is ambiguous/dynamic; inspect target and provide display_name in the plan')
    if not plan.get('brief') or not plan.get('direction') or not plan.get('evidence'):
        raise ValueError('plan must contain verbatim brief, design direction and classified evidence')
    for field in ['background','dark']:
        value = plan.get('palette',{}).get(field,'')
        import re
        if not re.fullmatch('#[0-9a-fA-F]{6}',value):
            raise ValueError('palette background/dark must be RGB hex colors')
    ids = set()
    for evidence in plan['evidence']:
        if evidence.get('kind') not in ['observed','inferred','requested'] or not evidence.get('value'):
            raise ValueError('classify evidence as observed, inferred or requested')
        if evidence['kind'] == 'observed':
            location = evidence.get('location','').split(':')[0]
            if location not in facts['files']:
                raise ValueError(f'observed evidence must point to a discovered target file: {location}')
        if evidence['kind'] == 'inferred' and not evidence.get('confidence'):
            raise ValueError('inferred evidence requires confidence')
    for asset in plan['assets']:
        if not FAMILIES.fullmatch(asset.get('id','')) or asset['id'] in ids:
            raise ValueError('asset IDs must be unique kebab-case identifiers')
        ids.add(asset['id'])
        if not FAMILIES.fullmatch(asset.get('family','')) or not asset.get('purpose') or not asset.get('role'):
            raise ValueError('each asset needs family, purpose and semantic role')
        size = asset.get('display_size')
        if not isinstance(size,list) or len(size) != 2 or any(type(s) is not int or not 1 <= s <= 1024 for s in size):
            raise ValueError('display_size must be two integer logical pixels in 1..1024')
        if asset.get('method') not in ['vector','supplied','image-generation'] or not asset.get('exports'):
            raise ValueError('asset requires a production method and explicit export profiles')
        if asset.get('method') == 'vector' and not asset.get('master'):
            raise ValueError('author vector geometry first and supply its master path')
        if not asset.get('master') and not asset.get('art_brief'):
            raise ValueError('missing master requires a ready-to-run art_brief')
        refs = asset.get('references', [])
        if not isinstance(refs, list) or any(not isinstance(r, str) or not r for r in refs):
            raise ValueError('references must be a list of supplied file paths relative to the plan')
    for item in plan.get('third_party', []):
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k] for k in ['name','license','file']):
            raise ValueError('third_party entries need name, license and file (license text path relative to the plan)')
    targets, metadata = expand(plan, facts)
    asset_lookup = {a['id']:a for a in plan['assets']}
    for index,item in enumerate(metadata):
        item.update(id=metadata_id(item,index),platform='ios' if item['destination'].startswith('ios/') else 'android',
                    family=asset_lookup[item['asset_id']]['family'])
    return targets,metadata


def make_manifest(plan, facts, targets):
    return {'schema_version':1,'app':{'display_name':facts['display_name'],'target':facts['app_root'],
            'platforms':plan['platforms']},'requested_families':list(dict.fromkeys(a['family'] for a in plan['assets'])),
            'assets':[{'id':t['id'],'family':t['family'],'purpose':t['purpose'],'platform':t['platform'],
                       'file_path':None,'dimensions':{'width':t['width'],'height':t['height'],'unit':'px'},
                       'background':t['background'],'source_master':None,'status':'planned','review':None,
                       'notes':f"Semantic asset {t['asset_id']}; profile {t['profile']}. Requirement: {t.get('requirement','agent plan')}"}
                      for t in targets]}


def metadata_id(item, index):
    return f"{item['asset_id']}-metadata-{index}"


def verify_metadata(path):
    if path.suffix=='.json':
        value = read(path)
        for image in value.get('images',[]):
            if image.get('filename'):
                relative(image['filename'])
                if not (path.parent/image['filename']).is_file():
                    raise ValueError('catalog metadata references a missing image')
    else:
        import xml.etree.ElementTree as ET
        ET.parse(path)


def write_brief(plan, facts):
    text = f"# Design brief: {facts['display_name']}\n\n## Explicit request\n\n{plan['brief']}\n\n"
    text += f"## Selected target\n\n{facts['app_root']} — {facts['stack']}\n\n"
    text += 'Declared dependency versions (not proof of installed versions):\n\n' + json.dumps(facts['dependencies'],ensure_ascii=False,indent=2) + '\n\n'
    text += '## Evidence\n\n'
    for e in plan['evidence']:
        text += f"- {e['kind']}: {e['value']} ({e.get('location',e.get('confidence','explicit brief'))})\n"
    text += '\n## Direction and family invariants\n\n' + plan['direction'] + '\n\n'
    text += '## Compact asset plan\n\n| ID | Role | Display size | Method | Master | Export profiles |\n|---|---|---|---|---|---|\n'
    for a in plan['assets']:
        text += f"| {a['id']} | {a['role']} | {a['display_size']} | {a['method']} | {a.get('master') or 'pending'} | {', '.join(e['profile']+':'+e['platform'] for e in a['exports'])} |\n"
    refs = [(a,r) for a in plan['assets'] for r in a.get('references',[])]
    if refs:
        text += '\n## Supplied references (copied into this pack)\n\n'
        text += ''.join(f"- {a['id']}: `sources/{a['family']}/{a['id']}/references/{folder_name(Path(r).name)}` (supplied as `{r}`)\n" for a,r in refs)
    if plan.get('third_party'):
        text += '\n## Third-party sources (license texts copied into licenses/)\n\n'
        text += ''.join(f"- {t['name']} — {t['license']}: `licenses/{folder_name(Path(t['file']).name)}`\n" for t in plan['third_party'])
    return text + '\n## Review\n\nNo rendered app/device capture was available during source discovery. Pixel checks and visual review are recorded separately in pixel-checks.json and review-log.json.\n'


def prepare(args):
    plan_path = args.plan.expanduser().resolve()
    plan = read(plan_path)
    facts = discover(args.app_root, plan.get('display_name'))
    targets, metadata = validate_plan(plan, facts)
    app_root = Path(facts['app_root'])
    parent = args.output_parent.expanduser() if args.output_parent else app_root
    if not parent.is_absolute():
        parent = app_root / parent
    name = folder_name(args.folder_name) if args.folder_name is not None else folder_name(facts['display_name'])+'_mobile_assets'
    output = (parent / name).resolve()
    with transaction(output,new=True) as stage:
        # Written before any artwork is copied or rendered.
        (stage / 'design-brief.md').write_text(write_brief(plan,facts),encoding='utf-8')
        dump(stage / 'asset-plan.json',plan)
        dump(stage / 'discovery.json',facts)
        manifest = make_manifest(plan,facts,targets)
        for item in metadata:
            manifest['assets'].append({'id':item['id'],'family':item['family'],
                'purpose':f'Native resource metadata for {item["asset_id"]}', 'platform':item['platform'],
                'file_path':None,'dimensions':None,'background':'not-applicable','source_master':None,
                'status':'planned','review':None,'notes':'Native metadata; requires parsed content and reviewed source exports.'})
        state = {'version':1,'files':{},'masters':{},'targets':targets,'metadata':metadata,'candidates':{},
                 'output':str(output),'script':str(SCRIPT),'python':sys.executable,'provenance':{},
                 'app_root':str(app_root),'app_from_pack':os.path.relpath(app_root,output)}
        generated = {'design-brief.md','asset-plan.json','discovery.json'}
        for asset in plan['assets']:
            if asset.get('master'):
                source = Path(asset['master']).expanduser()
                if not source.is_absolute():
                    source = plan_path.parent / source
                import_source(stage,state,asset,source.resolve(),asset.get('provenance') or ('agent-authored vector' if asset['method']=='vector' else 'supplied master'),generated)
            for ref in asset.get('references', []):
                import_reference(stage,state,asset,plan_path.parent,ref,generated)
        if plan.get('spec'):
            source = (plan_path.parent / plan['spec']).resolve()
            if not source.is_file():
                raise ValueError(f"plan.spec not found next to the plan: {plan['spec']}")
            shutil.copyfile(source,owned_path(stage,'sources/spec.json'))
            generated.add('sources/spec.json')
        for item in plan.get('third_party', []):
            source = Path(item['file']).expanduser()
            source = (source if source.is_absolute() else plan_path.parent / source).resolve()
            if not source.is_file():
                raise ValueError(f"third_party license file not found: {item['file']}")
            rel = f"licenses/{folder_name(source.name)}"
            shutil.copyfile(source,owned_path(stage,rel))
            generated.add(rel)
        for t, record in zip(targets,manifest['assets']):
            record['source_master'] = state['masters'].get(t['asset_id'])
        for item in metadata:
            next(r for r in manifest['assets'] if r['id']==item['id'])['source_master'] = state['masters'].get(item['asset_id'])
        dump(stage / 'manifest.json',manifest)
        generated.add('manifest.json')
        dump(stage / 'pixel-checks.json',{})
        dump(stage / 'review-log.json',[])
        generated.update(['pixel-checks.json','review-log.json'])
        generate_handoff(stage,state,manifest,plan,facts,generated)
        save_state(stage,state,generated)
        validate_manifest(stage)
    print(output)


def import_source(root,state,asset,source,provenance,generated):
    if not source.is_file() or source.suffix.lower() not in ['.svg','.png','.jpg','.jpeg','.webp']:
        raise ValueError('master must be an existing SVG/PNG/JPEG/WebP file')
    if source.suffix.lower() == '.svg':
        svg_geometry(source)
    elif asset['method'] == 'vector':
        raise ValueError('a raster cannot replace an editable vector master')
    else:
        load_master(source)
    rel = f"sources/{asset['family']}/{asset['id']}/master{source.suffix.lower()}"
    path = owned_path(root,rel)
    shutil.copyfile(source,path)
    generated.add(rel)
    state['masters'][asset['id']] = rel
    state['provenance'][asset['id']] = {'method':asset['method'],'origin':str(source),'sha256':digest(source),
                                       'provenance':provenance,'editable_vector':source.suffix.lower()=='.svg'}
    rel = f"sources/{asset['family']}/{asset['id']}/provenance.json"
    dump(owned_path(root,rel),state['provenance'][asset['id']])
    generated.add(rel)


def import_reference(root,state,asset,plan_dir,ref,generated):
    """Copy a supplied reference (logo, silhouette, screenshot) so the pack stays self-contained."""
    source = Path(ref).expanduser()
    source = (source if source.is_absolute() else plan_dir / source).resolve()
    if not source.is_file() or source.suffix.lower() not in ['.svg','.png','.jpg','.jpeg','.webp']:
        raise ValueError(f'supplied reference must be an existing SVG/PNG/JPEG/WebP file: {ref}')
    rel = f"sources/{asset['family']}/{asset['id']}/references/{folder_name(source.name)}"
    path = owned_path(root,rel)
    if path.exists():
        raise ValueError(f'duplicate supplied reference name: {source.name}')
    shutil.copyfile(source,path)
    generated.add(rel)
    state.setdefault('references',{}).setdefault(asset['id'],[]).append(
        {'path':rel,'origin':str(source),'sha256':digest(source),'as_written_in_plan':ref})


def probe_generator(command):
    argv = json.loads(command)
    if not isinstance(argv,list) or not argv or any(not isinstance(a,str) for a in argv):
        raise ValueError('generator must be a JSON argv array, never a shell command')
    if not shutil.which(argv[0]):
        raise ValueError('generator executable is unavailable')
    result = subprocess.run(argv+['--capabilities'],capture_output=True,text=True,check=True,timeout=20)
    caps = json.loads(result.stdout)
    if caps.get('protocol') != 1 or caps.get('image_generation') is not True:
        raise ValueError('adapter did not expose image generation protocol 1')
    return argv,caps


def art_brief(root,state,asset,reason,generated):
    rel = f"handoff/{asset['id']}-art-brief.md"
    command = shlex.join([state['python'],state['script'],'import-master','--pack',state['output'],
                          '--asset',asset['id'],'--source','/absolute/path/to/master.png','--provenance','tool/provider and generation details'])
    text = f"# Pending artwork: {asset['id']}\n\n{reason}\n\n{asset.get('art_brief','Supply the planned source master.')}\n\n"
    targets = [t for t in state['targets'] if t['asset_id']==asset['id']]
    if targets:
        need = max(max(round(t['width']*(1-2*t.get('padding',0))),round(t['height']*(1-2*t.get('padding',0)))) for t in targets)
        alpha = any(t['background']=='transparent' for t in targets)
        text += '## Technical requirements (from the planned exports)\n\n'
        text += f"- Raster artwork at least {need}x{need} px (the largest padded export box; upscaling is refused); SVG masters must be true geometry.\n"
        text += ('- **Transparent background required**: ' + ', '.join(t['id'] for t in targets if t['background']=='transparent')
                 + ' need real alpha. Do not paint the ground colour into the image; it comes from platform configuration.\n'
                 if alpha else '- Opaque artwork is acceptable for every planned export.\n')
        text += '- No text, watermark or checkerboard baked into the pixels.\n\n'
    refs = state.get('references',{}).get(asset['id'],[])
    if refs:
        text += 'Supplied references copied into this pack (give them to the image tool; preserve their geometry):\n\n'
        text += ''.join(f"- `{r['path']}` (sha256 {r['sha256'][:12]}…, supplied as `{r['as_written_in_plan']}`)\n" for r in refs) + '\n'

    text += f"Preserve identity constraints and palette from design-brief.md. No generic substitute is authorized.\n\nResume the SAME pack (approved siblings are preserved):\n\n```sh\n{command}\n```\n"
    text += '\nThen inspect the newly generated previews and use the review command documented in INTEGRATION.md.\n'
    owned_path(root,rel).write_text(text,encoding='utf-8')
    generated.add(rel)


def build_in_stage(root,state,selected=None,generator=None):
    plan, facts, manifest = read(root/'asset-plan.json'),read(root/'discovery.json'),read(root/'manifest.json')
    ids = {a['id'] for a in plan['assets']}
    if selected and selected not in ids:
        raise ValueError(f'unknown semantic asset: {selected}')
    generated = set()
    checks = read(root/'pixel-checks.json')
    for asset in plan['assets']:
        aid = asset['id']
        targets = [t for t in state['targets'] if t['asset_id']==aid]
        records = [r for r in manifest['assets'] if r['id'] in {t['id'] for t in targets}]
        if selected and selected != aid:
            continue
        if not selected and all(r['status']=='complete' for r in records):
            continue
        if aid not in state['masters'] and generator and asset['method']=='image-generation':
            argv,caps = probe_generator(generator)
            request = root/'handoff'/f'{aid}-generation-request.json'
            dump(request,{'protocol':1,'asset':asset,'direction':plan['direction'],'palette':plan['palette']})
            generated.add(str(request.relative_to(root)))
            out = root/'handoff'/f'{aid}-generation.png'
            subprocess.run(argv+['--request',str(request),'--output',str(out)],check=True,timeout=600)
            import_source(root,state,asset,out,'adapter: '+json.dumps(caps),generated)
            out.unlink()
        if aid not in state['masters']:
            reason = 'Image generation is not exposed to this process. Invoke an actually available host image tool or supply a master, then import it.'
            art_brief(root,state,asset,reason,generated)
            for record in records+[r for r in manifest['assets'] if r['id'] in {m['id'] for m in state['metadata'] if m['asset_id']==aid}]:
                record.update(status='blocked',file_path=None,review=None,notes=reason)
            continue
        pending_brief = f'handoff/{aid}-art-brief.md'
        if (root/pending_brief).exists():
            owned_path(root,pending_brief).write_text(f'# Artwork resumed: {aid}\n\nMaster: {state["masters"][aid]}. See provenance and manifest for current review status.\n',encoding='utf-8')
            generated.add(pending_brief)
        master = contained_file(root,state['masters'][aid])
        for target,record in zip(targets,records):
            output = owned_path(root,target['path'])
            if target.get('editable_vector'):
                if master.suffix != '.svg':
                    raise ValueError('SVG export requires a true vector master, never a raster wrapper')
                if target.get('padding') or target.get('color'):
                    raise ValueError('SVG runtime exports preserve geometry; encode any padding/background in the authored master')
                export_svg(master,target,output)
            else:
                image = render(master,target)
                image.save(output,format='PNG')
            checks[target['id']] = verify_file(output,target)
            state['candidates'][target['id']] = {'path':target['path'],'sha256':digest(output)}
            generated.add(target['path'])
            record.update(status='planned',file_path=None,review=None,source_master=state['masters'][aid],
                          notes=f"Rendered and pixel-checked; awaits visual review. Semantic asset {aid}; {target.get('requirement','agent plan')}")
        # Full-size master render is review-only, never a runtime export.
        master_preview = f"previews/{asset['family']}/{aid}-master.png"
        load_master(master).save(owned_path(root,master_preview),format='PNG')
        generated.add(master_preview)
        rows = [(t,root/t['path']) for t in targets]
        preview = f"previews/{asset['family']}/{aid}-contact-sheet.png"
        preview_sheet(root,rows,plan['palette']['dark'],plan['palette']['background']).save(owned_path(root,preview))
        generated.add(preview)
        if any(t.get('launcher') or t.get('adaptive') for t in targets):
            launcher_preview = f'previews/{asset["family"]}/{aid}-launcher-masks.png'
            launcher_sheet(rows,plan['palette']['dark'],plan['palette']['background']).save(owned_path(root,launcher_preview))
            generated.add(launcher_preview)
        for metadata in state['metadata']:
            if metadata['asset_id'] == aid:
                out = owned_path(root,metadata['path'])
                if isinstance(metadata['content'],dict):
                    dump(out,metadata['content'])
                else:
                    out.write_text(metadata['content'],encoding='utf-8')
                verify_metadata(out)
                state['candidates'][metadata['id']] = {'path':metadata['path'],'sha256':digest(out)}
                record = next(r for r in manifest['assets'] if r['id']==metadata['id'])
                record.update(source_master=state['masters'][aid],status='planned',file_path=None,review=None)
                generated.add(metadata['path'])
    for family in manifest['requested_families']:
        rows,seen = [],set()
        for target in state['targets']:
            if target['family']==family and target['asset_id'] not in seen and target['id'] in state['candidates']:
                rows.append((target,root/target['path']))
                seen.add(target['asset_id'])
        if rows:
            preview = f'previews/{family}/family-contact-sheet.png'
            family_sheet(rows,plan['palette']['dark']).save(owned_path(root,preview))
            generated.add(preview)
    dump(root/'pixel-checks.json',checks)
    dump(root/'manifest.json',manifest)
    generated.update(['manifest.json','pixel-checks.json'])
    generate_handoff(root,state,manifest,plan,facts,generated)
    save_state(root,state,generated)
    validate_manifest(root)


def build(args):
    output = args.pack.expanduser().resolve()
    with transaction(output) as stage:
        state = read(stage/STATE)
        locate(output,state,read(stage/'discovery.json'),getattr(args,'app_root',None))
        if args.command == 'import-master':
            plan = read(stage/'asset-plan.json')
            asset = next((a for a in plan['assets'] if a['id']==args.asset),None)
            if not asset:
                raise ValueError('unknown semantic asset ID')
            generated = set()
            import_source(stage,state,asset,args.source.expanduser().resolve(),args.provenance,generated)
            save_state(stage,state,generated)
        build_in_stage(stage,state,args.asset,getattr(args,'generator',None))
    print(f'Built {output}; inspect previews and review before delivery.')


def set_nested(obj, keys, value):
    for key in keys[:-1]:
        obj = obj.setdefault(key,{})
    obj[keys[-1]] = value


def generate_handoff(root,state,manifest,plan,facts,generated):
    complete = {r['id'] for r in manifest['assets'] if r['status']=='complete'}
    ground = {a['id']:a.get('background_color',plan['palette']['background']) for a in plan['assets']}
    mappings,config = [],{}
    splash_options = {}
    for t in state['targets']:
        if t['id'] not in complete:
            continue
        mappings.append({'source':t['path'],'destination':t['destination'],'asset_id':t['asset_id']})
        if t.get('config_key'):
            if t['config_key'].startswith('splash.'):
                splash_options[t['platform']] = {'image':'./'+t['destination'],'imageWidth':t['image_width'],
                                                  'backgroundColor':ground[t['asset_id']],'resizeMode':'contain'}
            else:
                set_nested(config,t['config_key'].split('.'),'./'+t['destination'])
                if t.get('adaptive'):
                    set_nested(config,['android','adaptiveIcon','backgroundColor'],ground[t['asset_id']])
    if splash_options:
        config['plugins'] = [['expo-splash-screen',splash_options]]
    for metadata in state['metadata']:
        owner = [t['id'] for t in state['targets'] if t['asset_id']==metadata['asset_id']]
        if all(i in complete for i in owner):
            mappings.append({k:metadata[k] for k in ['destination','asset_id']} | {'source':metadata['path']})
    dump(root/'handoff'/'integration-map.json',mappings)
    generated.add('handoff/integration-map.json')
    if facts['stack'].startswith('expo'):
        dump(root/'handoff'/'expo-config-proposal.json',{'expo':config})
        generated.add('handoff/expo-config-proposal.json')
    elif 'handoff/expo-config-proposal.json' in state['files']:
        (root/'handoff/expo-config-proposal.json').unlink()
        del state['files']['handoff/expo-config-proposal.json']
    text = f"# Integration: {facts['display_name']}\n\nDelivery only. App source has not been edited by prepare/build/import/review.\n\n"
    app_root = state.get('app_root', facts['app_root'])
    text += f"App root: `{app_root}`\n\nDetected: `{facts['stack']}`; versions: `{json.dumps(facts['dependencies'],ensure_ascii=False)}`.\n\n"
    text += '## Reviewed deliverables\n\n| Pack source | Exact app destination |\n|---|---|\n'
    for m in mappings:
        text += f"| {m['source']} | {Path(app_root) / m['destination']} |\n"
    text += '\nOnly visually reviewed exports are listed. Pending/blocked assets remain in manifest.json. Preview backgrounds are never copied.\n\n'
    if facts['stack'].startswith('expo'):
        text += '## Proposed Expo configuration\n\nMerge these keys into the selected static app.json, preserving unrelated keys and existing plugin options.\n\n```json\n'+json.dumps({'expo':config},ensure_ascii=False,indent=2)+'\n```\n\n'
    if facts['dynamic_config']:
        text += 'Dynamic config was detected and was not executed. Apply the proposal manually in the selected config branch; automatic config integration is disabled.\n\n'
    if facts['stack']=='expo-native':
        text += 'Checked-in native directories were detected. App config alone may not update them. Use native profiles or the documented native synchronization process from the plan; do not run a destructive clean prebuild by default.\n\n'
    if any(t.get('splash') for t in state['targets']):
        text += 'For Expo splash, if absent, explicitly install the matching plugin with `npx expo install expo-splash-screen` in the app root, then merge the proposal. This command has not been run.\n\n'
    text += '## Usage and verification\n\n'
    for a in plan['assets']:
        first = next((t for t in state['targets'] if t['asset_id']==a['id'] and t['profile']=='rn-image' and t.get('density')==1),None)
        consumer = None
        if first:
            spec_index = int(first['id'][len(a['id'])+1:].split('-')[1])
            consumer = a['exports'][spec_index].get('consumer')
        if first and consumer:
            rel = os.path.relpath(first['destination'], str(Path(consumer).parent) or '.')
            rel = rel if rel.startswith('.') else './' + rel
            text += f"From `{consumer}`: `<Image source={{require('{rel}')}} style={{{{width: {a['display_size'][0]}, height: {a['display_size'][1]}}}}} />`. Metro selects @2x/@3x variants automatically.\n\n"
        elif first:
            text += f"From a component at the app root: `<Image source={{require('./{first['destination']}')}} style={{{{width: {a['display_size'][0]}, height: {a['display_size'][1]}}}}} />`. Adjust the relative require path to the actual consuming component. Metro selects @2x/@3x variants automatically.\n\n"
    if plan.get('third_party'):
        text += 'Third-party licenses that must ship with these assets are in `licenses/` (' + ', '.join(f"{t['name']} {t['license']}" for t in plan['third_party']) + '). Keep the notice in the app repository, e.g. next to the copied assets or in the app\'s acknowledgements.\n\n'
    text += 'For native exports, copy only the mapped resource/catalog files, retaining Contents.json and XML metadata. Confirm selected target membership and application icon/roundIcon references; an Xcode/Gradle build is still required. SVG exports need the existing SvgXml/component or transformer path, never a plain Image require unless the project config supports it.\n\n'
    text += 'Run local pack checks:\n\n```sh\n'+shlex.join([state['python'],state['script'],'validate','--pack',state['output']])+'\n```\n\n'
    text += 'Inspect `previews/` at 1x: alpha fringes, optical size, small-size meaning, masks and sibling consistency. Then record actual visual review:\n\n```sh\n'
    text += shlex.join([state['python'],state['script'],'review','--pack',state['output'],'--asset','ASSET_ID','--reviewer','TOOL_OR_PERSON','--notes','CHECKS_ACTUALLY_PERFORMED'])+'\n```\n\n'
    text += 'Rebuild the app with its existing project scripts. For Expo verify launcher/splash in a release/preview build; Expo Go is insufficient. For bare native run the selected scheme/flavor. Compare light/dark placement, density variants, launcher masks and splash device ratios. No build, simulator, device or store validation is implied by local checks.\n\n'
    text += 'Optional explicit integration (copies reviewed resources; merges static Expo keys, preserving existing plugin options; refuses differing destination files):\n\n```sh\n'
    text += shlex.join([state['python'],state['script'],'integrate','--pack',state['output']])+'\n```\n'
    for filename in ['INTEGRATION.md','integration-guide.md']:
        owned_path(root,filename).write_text(text,encoding='utf-8')
        generated.add(filename)


def review(args):
    if not args.reviewer.strip() or not args.notes.strip():
        raise ValueError('review requires reviewer identity and actual checks performed')
    output = args.pack.expanduser().resolve()
    with transaction(output) as root:
        state,manifest = read(root/STATE),read(root/'manifest.json')
        plan,facts = read(root/'asset-plan.json'),read(root/'discovery.json')
        locate(output,state,facts,getattr(args,'app_root',None))
        selected = {a['id'] for a in plan['assets']} if args.asset=='all' else {args.asset}
        if not selected <= {a['id'] for a in plan['assets']}:
            raise ValueError('unknown asset for review')
        reviewed = []
        for t,record in zip(state['targets'],manifest['assets']):
            if t['asset_id'] not in selected:
                continue
            candidate = state['candidates'].get(t['id'])
            if not candidate:
                if args.asset=='all' and record['status']=='blocked':
                    continue
                raise ValueError(f"no rendered candidate to review: {t['id']}")
            verify_file(contained_file(root,candidate['path']),t)
            if digest(root/candidate['path']) != candidate['sha256']:
                raise ValueError('candidate changed since render')
            preview = f"previews/{t['family']}/{t['asset_id']}-contact-sheet.png"
            method = f"{args.reviewer}; viewed {preview}; {args.notes}"
            record.update(status='complete',file_path=t['path'],review={'method':method,'result':'passed'})
            reviewed.append(t['id'])
        for item in state['metadata']:
            if item['asset_id'] not in selected:
                continue
            record = next(r for r in manifest['assets'] if r['id']==item['id'])
            if all(r['status']=='complete' for r in manifest['assets'] if r['id'] in {t['id'] for t in state['targets'] if t['asset_id']==item['asset_id']}):
                candidate = state['candidates'].get(item['id'])
                if not candidate:
                    raise ValueError('native metadata candidate is missing')
                verify_metadata(contained_file(root,candidate['path']))
                record.update(status='complete',file_path=candidate['path'],review={'method':f'{args.reviewer}; parsed native metadata and reviewed corresponding source exports; {args.notes}','result':'passed'})
                reviewed.append(item['id'])
        log = read(root/'review-log.json')
        log.append({'reviewer':args.reviewer,'notes':args.notes,'assets':reviewed,
                    'preview_hashes':{rel:digest(root/rel) for rel in state['files'] if rel.startswith('previews/')}})
        dump(root/'review-log.json',log)
        dump(root/'manifest.json',manifest)
        generated = {'manifest.json','review-log.json'}
        generate_handoff(root,state,manifest,plan,facts,generated)
        save_state(root,state,generated)
        validate_manifest(root)
    print(f'Recorded visual review for {len(reviewed)} exports. This records reviewer attestation, not automated aesthetic approval.')


def validate_pack(root):
    state = read(root/STATE)
    verify_owned(root,state)
    manifest = validate_manifest(root)
    targets = {t['id']:t for t in state['targets']}
    metadata = {m['id']:m for m in state['metadata']}
    for candidate_id,candidate in state['candidates'].items():
        path = contained_file(root,candidate['path'])
        if digest(path) != candidate['sha256']:
            raise ValueError('candidate checksum mismatch')
        if candidate_id in metadata:
            verify_metadata(path)
        else:
            verify_file(path,targets[candidate_id])
    for asset in manifest['assets']:
        if asset['status']=='complete':
            if asset['id'] not in state['candidates'] or asset['file_path'] != (targets|metadata)[asset['id']]['path']:
                raise ValueError('manifest deliverable differs from its validated candidate')
            if asset['id'] in metadata:
                verify_metadata(contained_file(root,asset['file_path']))
            else:
                verify_file(contained_file(root,asset['file_path']),targets[asset['id']])
    import xml.etree.ElementTree as ET
    for metadata in state['metadata']:
        p = root/metadata['path']
        if p.is_file():
            read(p) if p.suffix=='.json' else ET.parse(p)
    return manifest


def merge_config(current, patch):
    for key,value in patch.items():
        if key=='plugins':
            plugins = current.setdefault('plugins',[])
            for addition in value:
                old = next((p for p in plugins if (p if isinstance(p,str) else p[0])==addition[0]),None)
                if old is None:
                    plugins.append(copy.deepcopy(addition))
                else:
                    options = copy.deepcopy(old[1]) if isinstance(old,list) and len(old)>1 else {}
                    merge_config(options,addition[1])
                    plugins[plugins.index(old)] = [addition[0],options]
        elif isinstance(value,dict):
            merge_config(current.setdefault(key,{}),value)
        else:
            current[key] = value


def integrate(args):
    root = args.pack.expanduser().resolve()
    manifest = validate_pack(root)
    facts = read(root/'discovery.json')
    if any(a['status']!='complete' for a in manifest['assets']):
        raise ValueError('integration requires all requested exports complete; finish/review the pack first')
    app = locate(root,read(root/STATE),facts,args.app_root)
    mappings = read(root/'handoff/integration-map.json')
    proposal = root/'handoff/expo-config-proposal.json'
    patch = read(proposal)['expo'] if proposal.is_file() else {}
    if patch and facts['dynamic_config']:
        raise ValueError('dynamic Expo config requires manual integration; no files were copied')
    writes = {}
    for m in mappings:
        relative(m['destination'])
        dest = app/m['destination']
        if not dest.resolve().is_relative_to(app.resolve()):
            raise ValueError('integration destination escapes app')
        content = contained_file(root,m['source']).read_bytes()
        if dest.exists() and dest.read_bytes()!=content:
            raise ValueError(f'destination differs: {dest}; review and merge manually, no files copied')
        writes[dest] = content
    if patch:
        config_path = app/'app.json'
        current = read(config_path)
        if current != {'expo':facts['config']}:
            # Compare selected config, allowing unrelated top-level keys.
            if current.get('expo') != facts['config']:
                raise ValueError('app config changed after discovery; rediscover before integration')
        merge_config(current.setdefault('expo',{}),patch)
        writes[config_path] = (json.dumps(current,ensure_ascii=False,indent=2)+'\n').encode()
    # All conflicts checked before writes. Roll back on an OS write failure.
    previous = {p:p.read_bytes() if p.exists() else None for p in writes}
    try:
        for dest,content in writes.items():
            dest.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as file:
                file.write(content)
                temp = Path(file.name)
            try:
                temp.replace(dest)
            finally:
                temp.unlink(missing_ok=True)
    except OSError:
        for dest,content in previous.items():
            if content is None:
                dest.unlink(missing_ok=True)
            else:
                dest.write_bytes(content)
        raise
    print(f'Integrated {len(writes)} files. Run the target app build; no device/store validation was performed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command',required=True)
    probe = commands.add_parser('capabilities')
    probe.add_argument('--generator',help='Explicit adapter JSON argv; probed, never inferred from host name')
    scan = commands.add_parser('discover')
    scan.add_argument('--app-root',type=Path,required=True)
    scan.add_argument('--display-name')
    comp = commands.add_parser('compose', help='Generate SVG masters, plan.json, QA report and preview from a spec')
    comp.add_argument('--spec',type=Path,required=True)
    comp.add_argument('--out',type=Path,help='Work folder for masters/plan (default: the spec folder)')
    find = commands.add_parser('glyphs', help='Search the vendored glyph library (English or Vietnamese words)')
    find.add_argument('--search',nargs='+',required=True)
    prep = commands.add_parser('prepare')
    prep.add_argument('--app-root',type=Path,required=True)
    prep.add_argument('--plan',type=Path,required=True)
    prep.add_argument('--output-parent',type=Path)
    prep.add_argument('--folder-name')
    for name in ['build','import-master','review','validate','integrate']:
        cmd = commands.add_parser(name)
        cmd.add_argument('--pack',type=Path,required=True)
        if name in ['build','import-master','review','integrate']:
            cmd.add_argument('--app-root',type=Path,help='Selected app checkout; default is the location recorded relative to the pack')
        if name in ['build','import-master','review']:
            cmd.add_argument('--asset',required=name!='build')
        if name=='build':
            cmd.add_argument('--generator')
        if name=='import-master':
            cmd.add_argument('--source',type=Path,required=True)
            cmd.add_argument('--provenance',required=True)
        if name=='review':
            cmd.add_argument('--reviewer',required=True)
            cmd.add_argument('--notes',required=True)
    args = parser.parse_args()
    try:
        if args.command=='capabilities':
            caps = capabilities()
            if args.generator:
                caps['generator_adapter'] = probe_generator(args.generator)[1]
            print(json.dumps(caps,indent=2))
        elif args.command=='discover':
            print(json.dumps(discover(args.app_root,args.display_name),ensure_ascii=False,indent=2))
        elif args.command=='compose':
            report = compose(args.spec,args.out)
            for check in report['checks']:
                print(f"{'PASS' if check['pass'] else 'FAIL'}  {check['asset']}  {check['check']}: {check['detail']}")
            for warning in report['warnings']:
                print(f'WARN  {warning}')
            print(f"Masters and plan.json written next to {report['preview']}")
            if not report['pass']:
                parser.exit(1,'Error: compose QA failed; change the spec (glyph, weight, palette or display_size) and rerun.\n')
            print('Compose QA PASS. View the preview image before running prepare.')
        elif args.command=='glyphs':
            for hit in glyph_search(args.search):
                print(f"{hit['glyph']:<26} {hit['score']:>3}  {', '.join(hit['tags'])}")
        elif args.command=='prepare':
            prepare(args)
        elif args.command in ['build','import-master']:
            build(args)
        elif args.command=='review':
            review(args)
        elif args.command=='integrate':
            integrate(args)
        else:
            data = validate_pack(args.pack.expanduser().resolve())
            print(f"PASS: {len(data['assets'])} records; all candidates decode and pass pixel/path/checksum checks. Visual review is separately attested.")
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as error:
        parser.exit(1,f'Error: {error}\n')


if __name__=='__main__':
    main()
