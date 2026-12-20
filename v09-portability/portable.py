#!/usr/bin/env python3
"""Host-neutral delivery contracts, verified handoffs, and local coordination.
No network, cloud identity, renderer preference, or automatic execution of received code.
"""
import argparse, copy, hashlib, importlib.util, json, os, platform, secrets, shutil, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'v07-persistence/persistence'))
import studio

PROFILES={
 'presentation':('editable-deck','16:9','pptx',1920,1080),
 'landscape-video':('video','16:9','mp4',1920,1080),
 'vertical-video':('video','9:16','mp4',1080,1920),
 'square-video':('video','1:1','mp4',1080,1080),
 'feed-video':('video','4:5','mp4',1080,1350),
 'landscape-graphic':('graphic','16:9','png',1920,1080),
 'vertical-graphic':('graphic','9:16','png',1080,1920),
 'square-graphic':('graphic','1:1','png',1080,1080),
 'feed-graphic':('graphic','4:5','png',1080,1350),
}
CHANNELS={
 'presentation': ['presentation'], 'youtube-long': ['landscape-video'],
 'tiktok': ['vertical-video'], 'instagram-reels':['vertical-video'], 'youtube-shorts':['vertical-video'],
 'stories':['vertical-video','vertical-graphic'], 'instagram-feed':['feed-video','feed-graphic','square-video','square-graphic'],
 'facebook-feed':['feed-video','feed-graphic','square-video','square-graphic','landscape-video'],
 'linkedin-feed':['feed-video','feed-graphic','square-video','square-graphic','landscape-video'],
 'website':['landscape-video','landscape-graphic'],
}

def sha(s):
    if not isinstance(s,str) or len(s)!=64 or any(c not in '0123456789abcdef' for c in s): raise ValueError('Expected lowercase SHA-256')
    return s

def nonempty(s):
    if not isinstance(s,str) or not s.strip(): raise ValueError('Expected non-empty text')
    return s

def now(): return datetime.now(timezone.utc).isoformat()

def profile(kind):
    if kind not in PROFILES: raise ValueError('Unknown delivery profile: '+str(kind))
    typ,ratio,fmt,w,h=PROFILES[kind]
    return dict(profile=kind,kind=typ,aspect_ratio=ratio,format=fmt,width=w,height=h)

def delivery(request):
    """Only explicit selections become outputs; channel hints never imply all alternatives."""
    if not isinstance(request,dict): raise ValueError('Delivery request must be object')
    if set(request)-{'project_id','selections','channels','preserve_editable','notes'}: raise ValueError('Unknown request fields')
    project=studio.ident(request['project_id']); choices=request.get('selections',[]); channels=request.get('channels',[])
    if not isinstance(choices,list) or not isinstance(channels,list): raise ValueError('Expected lists')
    if not all(isinstance(c,str) and c in CHANNELS for c in channels): raise ValueError('Unknown channel; use explicit selection or discuss custom channel')
    if not choices: return dict(schema='creative-studio.delivery/1',project_id=project,status='selection-required',options=[profile(k) for k in PROFILES],channel_suggestions={c:CHANNELS[c] for c in channels},outputs=[])
    outputs=[]; ids=set(); signatures=set()
    for item in choices:
        if isinstance(item,str): item={'profile':item}
        if not isinstance(item,dict) or set(item)-{'profile','id','width','height','channels'}: raise ValueError('Invalid selection')
        p=profile(item['profile']); p['id']=studio.ident(item.get('id',p['profile']))
        w,h=item.get('width',p['width']),item.get('height',p['height'])
        if type(w) is not int or type(h) is not int or min(w,h)<2 or max(w,h)>16384: raise ValueError('Invalid dimensions')
        if Fraction(w,h)!=Fraction(p['aspect_ratio'].replace(':','/')): raise ValueError('Dimensions do not match selected aspect ratio')
        if p['format']=='mp4' and (w%2 or h%2): raise ValueError('Video dimensions must be even')
        p.update(width=w,height=h)
        dest=item.get('channels',[])
        if not isinstance(dest,list) or not all(isinstance(c,str) and c in CHANNELS for c in dest): raise ValueError('Invalid channel list')
        # Channels are advisory, not platform format restrictions.
        p['channels']=list(dict.fromkeys(dest)); signature=(p['profile'],w,h)
        if p['id'] in ids or signature in signatures: raise ValueError('Duplicate output; merge distribution channels or explicitly commission a separate treatment')
        ids.add(p['id']); signatures.add(signature); outputs.append(p)
    preserve=request.get('preserve_editable',True)
    if type(preserve) is not bool: raise ValueError('preserve_editable must be boolean')
    return dict(schema='creative-studio.delivery/1',project_id=project,status='selected',outputs=outputs,channels=list(dict.fromkeys(channels)),preserve_editable=preserve,notes=request.get('notes',''),unselected_policy='do-not-render; create later only on request')

def checked_delivery(plan):
    if not isinstance(plan,dict) or plan.get('schema')!='creative-studio.delivery/1' or plan.get('status')!='selected': raise ValueError('Explicit delivery selection required')
    selected=delivery({'project_id':plan['project_id'],'selections':[{k:o[k] for k in ('profile','id','width','height','channels')} for o in plan['outputs']], 'channels':plan.get('channels',[]),'preserve_editable':plan['preserve_editable'],'notes':plan.get('notes','')})
    if selected!=plan: raise ValueError('Delivery plan inconsistent with profile definitions')
    return plan

def select_spec(spec,plan):
    """Filter before compiling or rendering. Works on explicit outputs and canonical variants."""
    checked_delivery(plan); result=copy.deepcopy(spec); key='variants' if 'canonical' in result else 'outputs'; outputs=result[key]
    byid={o['id']:o for o in outputs}
    if len(byid)!=len(outputs): raise ValueError('Duplicate spec output IDs')
    chosen=[]
    for p in plan['outputs']:
        o=byid.get(p['id'])
        if o is None or any(o.get(k)!=p[k] for k in ('format','width','height')): raise ValueError('Missing or mismatched selected composition: '+p['id'])
        chosen.append(o)
    result[key]=chosen
    return result

def render_selected(spec,plan,out,asset_root):
    """Optional packaged-renderer adapter. Adaptive hosts use the same selection contract."""
    selected=select_spec(spec,plan)
    sys.path.insert(0,str(ROOT/'scripts'))
    from portable_production import render
    return render(selected,Path(out),Path(asset_root))

def write_new(path,record):
    """Exclusive creation of an exchange record; interrupted files are invalid, not committed."""
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as f:
        json.dump(record,f,indent=2,ensure_ascii=False); f.write('\n')
    return studio.digest(path)

def verify_output_inventory(plan,records):
    """Check deliverable inventory, not temporary previews or source; QA remains separate."""
    checked_delivery(plan)
    if not isinstance(records,list): raise ValueError('Output inventory must be list')
    expected={p['id']:p for p in plan['outputs']}; seen=set(); files=set()
    for r in records:
        p=expected.get(r.get('id'))
        if p is None: raise ValueError('Unrequested deliverable')
        if any(r.get(k)!=p[k] for k in ('format','width','height')): raise ValueError('Output profile mismatch')
        f=r.get('path'); studio.safe(Path('/unused'),f)
        if f in files or Path(f).suffix.lower()!='.'+p['format']: raise ValueError('Duplicate or invalid deliverable path')
        seen.add(r['id']); files.add(f)
    if seen!=set(expected): raise ValueError('Missing selected deliverable')
    return True

def measure_media(path, record):
    """Inspect actual file dimensions; fail closed if the reader is unavailable."""
    path=Path(path); fmt=record['format']
    try:
        if fmt=='mp4':
            tool=shutil.which('ffprobe')
            if not tool: raise ValueError('ffprobe unavailable; media not verified')
            info=json.loads(subprocess.run([tool,'-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',str(path)],check=True,capture_output=True,timeout=30).stdout)
            stream=info['streams'][0]; w,h=stream['width'],stream['height']
        elif fmt=='png':
            from PIL import Image
            with Image.open(path) as im:
                if im.format!='PNG': raise ValueError('Expected PNG content')
                w,h=im.size; im.verify()
        elif fmt=='pptx':
            from pptx import Presentation
            deck=Presentation(path); w,h=int(deck.slide_width),int(deck.slide_height)
            if not len(deck.slides): raise ValueError('Empty presentation')
            if Fraction(w,h)!=Fraction(record['width'],record['height']): raise ValueError('Presentation aspect ratio mismatch')
            return dict(method='python-pptx',width_emu=w,height_emu=h,aspect_ratio=str(Fraction(record['width'],record['height'])).replace('/',':'),slides=len(deck.slides))
        else: raise ValueError('Unsupported media format')
    except (ImportError,IndexError,KeyError,OSError,subprocess.SubprocessError) as e: raise ValueError('Media measurement failed: '+str(e)) from e
    if (w,h)!=(record['width'],record['height']): raise ValueError('Actual media dimensions mismatch')
    return dict(method='ffprobe' if fmt=='mp4' else 'Pillow',width=w,height=h)

def measure_snapshot_media(snapshot, file_record, output):
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/('media.'+output['format'])
        parts=[{'path':file_record['stored_path']}] if file_record['storage']=='whole' else file_record['parts']
        with f.open('wb') as dest:
            for part in parts:
                with studio.safe(Path(snapshot),part['path']).open('rb') as src: shutil.copyfileobj(src,dest)
        if studio.digest(f)!=file_record['sha256']: raise ValueError('Media integrity mismatch')
        return measure_media(f,output)

def probe(workspace):
    """Measured local capability only. External connected services remain unknown."""
    workspace=Path(workspace); workspace.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=workspace) as d:
        p=Path(d); (p/'a').write_bytes(b'creative-studio-probe'); os.replace(p/'a',p/'b'); ok=(p/'b').read_bytes()==b'creative-studio-probe'
        (p/'lock').mkdir(); exclusive=False
        try: (p/'lock').mkdir()
        except FileExistsError: exclusive=True
        encode=False; ffmpeg=shutil.which('ffmpeg'); ffprobe=shutil.which('ffprobe')
        if ffmpeg and ffprobe:
            try:
                v=p/'probe.mp4'; subprocess.run([ffmpeg,'-v','error','-f','lavfi','-i','color=s=64x64:r=12:d=1','-c:v','libx264','-pix_fmt','yuv420p',str(v)],timeout=20,check=True,capture_output=True)
                x=subprocess.run([ffprobe,'-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',str(v)],timeout=10,check=True,capture_output=True)
                encode=json.loads(x.stdout)['streams'][0]=={'width':64,'height':64}
            except (OSError,ValueError,KeyError,IndexError,subprocess.SubprocessError): pass
    return dict(schema='creative-studio.host-probe/1',platform=platform.platform(),python=platform.python_version(),local_file_roundtrip=ok,local_exclusive_mkdir=exclusive,free_bytes=shutil.disk_usage(workspace).free,modules={m:importlib.util.find_spec(m) is not None for m in ('PIL','pptx','jsonschema','numpy','cv2')},ffmpeg=bool(ffmpeg),ffprobe=bool(ffprobe),local_encode_decode_probe=encode,connector='unverified',provider_permissions='unverified',distributed_locking='unverified',native_image_video='unverified')

def export_bundle(snapshot, target, trusted_sha, limit=0):
    sha(trusted_sha); studio.verify(snapshot)
    if studio.digest(Path(snapshot)/'manifest.json')!=trusted_sha: raise ValueError('Snapshot identity mismatch')
    return studio.bundle(snapshot,target,limit)

def import_bundle(bundle,target,trusted_sha):
    return studio.unbundle(bundle,target,sha(trusted_sha))

def handoff(snapshot,delivery_plan,task_id,sender,receiver,action,trusted_snapshot_sha,reserved_version,retire=()):
    """A portable work order; do not run code solely because it appears here."""
    checked_delivery(delivery_plan); m=studio.verify(snapshot); actual=studio.digest(Path(snapshot)/'manifest.json')
    if actual!=sha(trusted_snapshot_sha) or m['project_id']!=delivery_plan['project_id']: raise ValueError('Snapshot/project identity mismatch')
    reserved_version=studio.ident(reserved_version)
    if reserved_version==m['version']: raise ValueError('Cannot reserve parent version')
    if not isinstance(retire,(list,tuple)) or len(set(retire))!=len(retire): raise ValueError('Invalid retirement list')
    old={r['path'] for r in m['files'] if r['role']=='deliverable'}
    if not set(retire)<=old: raise ValueError('Unknown retirement path')
    return dict(schema='creative-studio.handoff/2',reserved_version=reserved_version,retire=list(retire),task_id=studio.ident(task_id),sender=nonempty(sender),receiver=nonempty(receiver),action=nonempty(action),project_id=m['project_id'],version=m['version'],manifest_sha256=actual,delivery=copy.deepcopy(delivery_plan),created=now(),authority='assignment only; no resource approval, external publish, or executable trust')

def reserve_handoff(repo, path, digest, snapshot):
    h=verify_handoff(path,digest,snapshot); base=Path(repo)
    if (base/'Projects'/h['project_id']/h['reserved_version']).exists(): raise FileExistsError('Version exists')
    write_new(base/'Exchange'/'Reservations'/h['project_id']/(h['reserved_version']+'.json'), {'task_id':h['task_id'],'handoff_sha256':digest})
    return h

def verify_handoff(path,expected,snapshot):
    if studio.digest(path)!=sha(expected): raise ValueError('Handoff identity mismatch')
    h=studio.read(path)
    if h.get('schema')!='creative-studio.handoff/2': raise ValueError('Invalid handoff schema')
    studio.ident(h['task_id']); nonempty(h['sender']); nonempty(h['receiver']); nonempty(h['action']); checked_delivery(h['delivery'])
    m=studio.verify(snapshot)
    if (m['project_id'],m['version'],studio.digest(Path(snapshot)/'manifest.json'))!=(h['project_id'],h['version'],sha(h['manifest_sha256'])) or h['delivery']['project_id']!=m['project_id']: raise ValueError('Handoff source mismatch')
    if studio.ident(h['reserved_version'])==m['version']: raise ValueError('Cannot reserve parent version')
    if not isinstance(h['retire'],list) or len(set(h['retire']))!=len(h['retire']) or not set(h['retire'])<={r['path'] for r in m['files'] if r['role']=='deliverable'}: raise ValueError('Invalid retirement list')
    return h

def complete_handoff(record,record_sha,parent,result_snapshot,result_sha,inventory,qa,completion_repo):
    """Verify an immutable result and bind it to the original work order.
    A receipt is technical evidence, not approval or proof of the stated QA.
    Existing unchanged parent deliverables may be retained without being newly commissioned.
    """
    h=verify_handoff(record,record_sha,parent); m=studio.verify(result_snapshot)
    reservation=studio.read(Path(completion_repo)/'Exchange'/'Reservations'/h['project_id']/(h['reserved_version']+'.json'))
    if reservation!={'task_id':h['task_id'],'handoff_sha256':record_sha}: raise ValueError('Version reservation mismatch')
    if studio.digest(Path(result_snapshot)/'manifest.json')!=sha(result_sha): raise ValueError('Result identity mismatch')
    meta=m['metadata']
    if m['project_id']!=h['project_id'] or m['version']!=h['reserved_version'] or meta.get('parent_version')!=h['version'] or meta.get('parent_manifest_sha256')!=h['manifest_sha256']:
        raise ValueError('Result lineage mismatch')
    verify_output_inventory(h['delivery'],inventory)
    if not isinstance(qa,dict) or not qa: raise ValueError('QA evidence summary required')
    old={r['path']:r['sha256'] for r in studio.verify(parent)['files'] if r['role']=='deliverable'}
    new={r['path']:r for r in m['files'] if r['role']=='deliverable'}
    paths={r['path'] for r in inventory}
    if not paths<=new.keys(): raise ValueError('Reported deliverable missing from snapshot')
    changed={path for path,r in new.items() if old.get(path)!=r['sha256']}
    if not changed<=paths: raise ValueError('Unreported new or changed deliverable')
    removed=set(old)-set(new)
    if removed!=set(h['retire']): raise ValueError('Retired deliverables differ from authorised list')
    before={r['path']:r['sha256'] for r in studio.verify(parent)['files'] if r['role']!='deliverable'}
    after={r['path']:r['sha256'] for r in m['files'] if r['role']!='deliverable'}
    changes=[dict(path=k,before=before.get(k),after=after.get(k)) for k in sorted(before.keys()|after.keys()) if before.get(k)!=after.get(k)]
    measured=[dict(r,sha256=new[r['path']]['sha256'],bytes=new[r['path']]['bytes'],measurement=measure_snapshot_media(result_snapshot,new[r['path']],r)) for r in inventory]
    receipt=dict(schema='creative-studio.completion/2',removed_deliverables=sorted(removed),non_deliverable_changes=changes,task_id=h['task_id'],handoff_sha256=record_sha,project_id=m['project_id'],version=m['version'],manifest_sha256=result_sha,deliverables=measured,qa=copy.deepcopy(qa),created=now(),authority='technical receipt only; no approval or publishing authority')
    # Exclusive local coordinator registry. Cloud coordinator must use one authoritative registry.
    write_new(Path(completion_repo)/'Exchange'/'Completions'/(h['task_id']+'.json'),receipt)
    return receipt

def boot_id():
    try: return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    except OSError: return None

def lock_status(repo,project):
    f=Path(repo)/'Exchange'/'LocalLocks'/studio.ident(project)/'OWNER.json'
    if not f.exists(): return {'status':'unknown-or-unlocked'}
    r=studio.read(f); status='unknown'
    if r.get('host')==platform.node() and boot_id() and r.get('boot_id'):
        if r['boot_id']!=boot_id(): status='prior-boot'
        elif type(r.get('pid')) is int and r['pid']>0:
            try: os.kill(r['pid'],0); status='pid-present'
            except ProcessLookupError: status='pid-absent'
            except (PermissionError,OSError): pass
    return {'status':status,'owner':{k:v for k,v in r.items() if k!='token'},'note':'Advisory only; PID reuse and launcher exit possible. Never auto-remove.'}

def acquire_local(repo,project,actor,task):
    """Atomic local-filesystem coordination only. No claim about synced cloud locks."""
    project=studio.ident(project); task=studio.ident(task); nonempty(actor)
    base=Path(repo)/'Exchange'/'LocalLocks'; base.mkdir(parents=True,exist_ok=True); lock=base/project
    lock.mkdir()  # exclusive local mkdir, fail closed on existing lock
    token=secrets.token_hex(32)
    record=dict(schema='creative-studio.local-lock/2',project_id=project,actor=actor,task_id=task,token_sha256=hashlib.sha256(token.encode()).hexdigest(),created=now(),host=platform.node(),pid=os.getpid(),boot_id=boot_id(),scope='local-filesystem-only')
    try: studio.write(lock/'OWNER.json',record)
    except BaseException: shutil.rmtree(lock); raise
    return dict(record,token=token)

def release_local(repo,project,token):
    lock=Path(repo)/'Exchange'/'LocalLocks'/studio.ident(project); owner=studio.read(lock/'OWNER.json')
    if not isinstance(token,str) or not secrets.compare_digest(owner.get('token_sha256',''),hashlib.sha256(token.encode()).hexdigest()): raise ValueError('Lock owner mismatch')
    # No forced expiry; avoid removing a live writer's lock. Trusted local participants only.
    (lock/'OWNER.json').unlink(); lock.rmdir()
    return True

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('delivery'); a.add_argument('request',type=Path); a.add_argument('out',type=Path)
    a=s.add_parser('select-spec'); a.add_argument('spec',type=Path); a.add_argument('plan',type=Path); a.add_argument('out',type=Path)
    a=s.add_parser('render-selected'); a.add_argument('spec',type=Path); a.add_argument('plan',type=Path); a.add_argument('out',type=Path); a.add_argument('--asset-root',type=Path,required=True)
    a=s.add_parser('check-outputs'); a.add_argument('plan',type=Path); a.add_argument('inventory',type=Path); a.add_argument('--media-root',type=Path,required=True)
    a=s.add_parser('probe'); a.add_argument('workspace',type=Path)
    a=s.add_parser('export'); a.add_argument('snapshot',type=Path); a.add_argument('target',type=Path); a.add_argument('sha'); a.add_argument('--max-part-bytes',type=int,default=0)
    a=s.add_parser('import'); a.add_argument('bundle',type=Path); a.add_argument('target',type=Path); a.add_argument('sha')
    a=s.add_parser('handoff'); a.add_argument('snapshot',type=Path); a.add_argument('plan',type=Path); a.add_argument('task'); a.add_argument('sender'); a.add_argument('receiver'); a.add_argument('action'); a.add_argument('sha'); a.add_argument('out',type=Path); a.add_argument('--reserved-version',required=True); a.add_argument('--retire',action='append',default=[]); a.add_argument('--completion-repo',type=Path,required=True)
    a=s.add_parser('verify-handoff'); a.add_argument('record',type=Path); a.add_argument('sha'); a.add_argument('snapshot',type=Path)
    a=s.add_parser('complete'); a.add_argument('record',type=Path); a.add_argument('record_sha'); a.add_argument('parent',type=Path); a.add_argument('result',type=Path); a.add_argument('result_sha'); a.add_argument('inventory',type=Path); a.add_argument('qa',type=Path); a.add_argument('out',type=Path); a.add_argument('--completion-repo',type=Path,required=True)
    a=s.add_parser('local-lock'); a.add_argument('repo',type=Path); a.add_argument('project'); a.add_argument('actor'); a.add_argument('task')
    a=s.add_parser('local-unlock'); a.add_argument('repo',type=Path); a.add_argument('project'); a.add_argument('token')
    a=s.add_parser('local-lock-status'); a.add_argument('repo',type=Path); a.add_argument('project')
    a=p.parse_args(); c=a.cmd
    if c=='delivery': r=delivery(studio.read(a.request)); studio.write(a.out,r)
    elif c=='select-spec': r=select_spec(studio.read(a.spec),studio.read(a.plan)); studio.write(a.out,r)
    elif c=='render-selected': r=render_selected(studio.read(a.spec),studio.read(a.plan),a.out,a.asset_root)
    elif c=='check-outputs':
        inventory=studio.read(a.inventory); verify_output_inventory(studio.read(a.plan),inventory); r=[dict(item,measurement=measure_media(studio.safe(a.media_root,item['path']),item)) for item in inventory]
    elif c=='probe': r=probe(a.workspace)
    elif c=='export': r=str(export_bundle(a.snapshot,a.target,a.sha,a.max_part_bytes))
    elif c=='import': r=str(import_bundle(a.bundle,a.target,a.sha))
    elif c=='handoff':
        r=handoff(a.snapshot,studio.read(a.plan),a.task,a.sender,a.receiver,a.action,a.sha,a.reserved_version,a.retire); digest=write_new(a.out,r); reserve_handoff(a.completion_repo,a.out,digest,a.snapshot)
    elif c=='verify-handoff': r=verify_handoff(a.record,a.sha,a.snapshot)
    elif c=='complete':
        if a.out.exists(): raise FileExistsError(a.out)
        r=complete_handoff(a.record,a.record_sha,a.parent,a.result,a.result_sha,studio.read(a.inventory),studio.read(a.qa),a.completion_repo); write_new(a.out,r)
    elif c=='local-lock': r=acquire_local(a.repo,a.project,a.actor,a.task)
    elif c=='local-lock-status': r=lock_status(a.repo,a.project)
    else: r=release_local(a.repo,a.project,a.token)
    print(json.dumps(r,indent=2))
if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,TypeError,OSError) as e: print('FAIL:',e,file=sys.stderr); sys.exit(1)
