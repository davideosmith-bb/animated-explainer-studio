#!/usr/bin/env python3
"""Integrated release checks and evidence-based host routing; offline, no external actions."""
import argparse, hashlib, json, os, platform, shutil, subprocess, sys, tempfile, time, zipfile, unicodedata, re, socket, uuid
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'v09-portability'))
import portable as p

CAPS=('local-files','procedural-video','raster-graphics','editable-presentation','native-image','native-video','connected-renderer','remote-storage','provider-permissions','distributed-locking')
STATES={'verified','failed','unverified'}

def digest(path): return p.studio.digest(Path(path))
def dump(path, obj): return p.write_new(path,obj)
def read(path): return p.studio.read(path)

def inspect_package(path, max_bytes=None):
    """Validate root skill, shallow paths, duplicates/case collisions, manifest entry points and ZIP integrity."""
    path=Path(path)
    if max_bytes is not None and (type(max_bytes) is not int or max_bytes<=0): raise ValueError('Invalid package limit')
    if max_bytes is not None and path.stat().st_size>max_bytes: raise ValueError('Package exceeds measured host limit')
    with zipfile.ZipFile(path) as z:
        names=set(); folded=set(); files=[]; prefixes={}; filekeys=set()
        for item in z.infolist():
            n=item.filename.rstrip('/'); q=PurePosixPath(n)
            if not n or q.is_absolute() or '\\' in n or any(x in ('','.','..') for x in n.split('/')) or ':' in n: raise ValueError('Unsafe archive path')
            if len(q.parts)>3: raise ValueError('Archive path exceeds three components')
            for part in q.parts:
                if part.endswith(('.', ' ')) or any(ord(c)<32 or c in '<>"|?*' for c in part): raise ValueError('Windows-incompatible archive path')
                stem=part.split('.')[0].rstrip(' ').upper()
                if re.fullmatch(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³]',stem): raise ValueError('Windows-reserved name')
            key=lambda x: unicodedata.normalize('NFC',unicodedata.normalize('NFC',x).casefold())
            k=key(n)
            if k in folded: raise ValueError('Duplicate/case/Unicode-conflicting archive path')
            folded.add(k); names.add(n)
            for j in range(1,len(q.parts)+1):
                prefix='/'.join(q.parts[:j]); pk=key(prefix)
                if pk in prefixes and prefixes[pk]!=prefix: raise ValueError('Conflicting directory spelling')
                prefixes[pk]=prefix
                if j<len(q.parts) and pk in filekeys: raise ValueError('File/directory collision')
            if not item.is_dir():
                if any(x.startswith(k+'/') for x in prefixes): raise ValueError('File/directory collision')
                filekeys.add(k)
            if (item.external_attr>>16)&0o170000==0o120000: raise ValueError('Symlink forbidden')
            if not item.is_dir():
                if len(q.parts)>3: raise ValueError('Archive path exceeds three components')
                files.append(n)
        if 'SKILL.md' not in files or 'manifest.json' not in files: raise ValueError('Root skill and manifest required')
        if not z.read('SKILL.md').replace(b'\r\n',b'\n').startswith(b'---\n'): raise ValueError('Skill front matter missing')
        m=json.loads(z.read('manifest.json'))
        for component in m['components']:
            for key in ('entry','cli','index'):
                if key in component and component[key] not in files: raise ValueError('Missing component path: '+component[key])
            if 'tests' in component and not any(n.startswith(component['tests'].rstrip('/')+'/') for n in files): raise ValueError('Missing test directory')
        if z.testzip() is not None: raise ValueError('ZIP CRC failure')
    return dict(schema='creative-studio.package-check/1',version=m['version'],files=len(files),maximum_path_components=max(len(PurePosixPath(n).parts) for n in files),bytes=path.stat().st_size,sha256=digest(path),status='pass')

LOCAL_CAPS={'local-files','procedural-video','raster-graphics','editable-presentation'}
def host_identity():
    # Pseudonymous process-host fingerprint, not an authentication credential.
    return hashlib.sha256((socket.gethostname()+'|'+platform.platform()+'|'+sys.executable+'|'+platform.python_version()).encode()).hexdigest()
def report_digest(report):
    return hashlib.sha256(json.dumps({k:v for k,v in report.items() if k!='record_sha256'},sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def preflight(workspace):
    """Small, actual local media production probes; no installation/network or native tool claims."""
    workspace=Path(workspace); workspace.mkdir(parents=True,exist_ok=True)
    checks={k:dict(state='unverified',evidence='not exercised by offline probe') for k in CAPS}
    def exercise(name,fn):
        start=time.monotonic()
        try: evidence=fn(); checks[name]=dict(state='verified',evidence=evidence,elapsed_seconds=round(time.monotonic()-start,4))
        except Exception as e: checks[name]=dict(state='failed',evidence=f'{type(e).__name__}: {e}',elapsed_seconds=round(time.monotonic()-start,4))
    with tempfile.TemporaryDirectory(dir=workspace) as d:
        t=Path(d)
        def files():
            a=t/'probe'; a.write_bytes(b'creative-studio'); b=t/'renamed'; os.replace(a,b)
            if b.read_bytes()!=b'creative-studio': raise ValueError('Round trip mismatch')
            return 'local write, rename and exact readback'
        def video():
            tool=shutil.which('ffmpeg'); inspect=shutil.which('ffprobe')
            if not tool or not inspect: raise ValueError('ffmpeg or ffprobe missing')
            output=t/'probe.mp4'; subprocess.run([tool,'-v','error','-f','lavfi','-i','testsrc2=size=160x90:rate=12:duration=1','-c:v','libx264','-pix_fmt','yuv420p',str(output)],check=True,capture_output=True,timeout=20)
            measurement=p.measure_media(output,dict(format='mp4',width=160,height=90)); subprocess.run([tool,'-v','error','-i',str(output),'-f','null','-'],check=True,capture_output=True,timeout=20)
            return dict(measurement=measurement,sha256=digest(output),decode='pass')
        def graphic():
            from PIL import Image,ImageDraw
            f=t/'probe.png'; im=Image.new('RGB',(160,90)); ImageDraw.Draw(im).ellipse((30,10,100,80),fill='white'); im.save(f)
            return dict(measurement=p.measure_media(f,dict(format='png',width=160,height=90)),sha256=digest(f))
        def slides():
            from pptx import Presentation
            from pptx.util import Inches
            r=Presentation(); r.slide_width=Inches(16); r.slide_height=Inches(9); s=r.slides.add_slide(r.slide_layouts[6]); s.shapes.add_textbox(Inches(1),Inches(1),Inches(8),Inches(1)).text='Editable test'; f=t/'probe.pptx'; r.save(f)
            return dict(measurement=p.measure_media(f,dict(format='pptx',width=160,height=90)),sha256=digest(f))
        for k,fn in [('local-files',files),('procedural-video',video),('raster-graphics',graphic),('editable-presentation',slides)]: exercise(k,fn)
    record=dict(schema='creative-studio.capabilities/2',platform=platform.platform(),python=platform.python_version(),host_id=host_identity(),probe_sha256=digest(__file__),run_id=str(uuid.uuid4()),created=datetime.now(timezone.utc).isoformat(),checks=checks,scope='local process only; native and provider tests require actual authorised tools')
    record['record_sha256']=report_digest(record)
    return record

def route_options(plan, report):
    """Report feasible verified paths, not creative preference; unverified paths require an actual test."""
    p.checked_delivery(plan)
    if report.get('schema') not in ('creative-studio.capabilities/1','creative-studio.capabilities/2'): raise ValueError('Invalid capability report')
    checks=report['checks']
    for k,v in checks.items():
        if k not in CAPS or v.get('state') not in STATES or not v.get('evidence'): raise ValueError('Invalid capability evidence')
    # Historical or self-asserted reports are suggestions only. A matching digest
    # detects mutation, not authorship; independently execute local probes again.
    verified_record=None
    if report['schema']=='creative-studio.capabilities/2':
        if report.get('record_sha256')!=report_digest(report): raise ValueError('Capability record digest mismatch')
        try:
            age=(datetime.now(timezone.utc)-datetime.fromisoformat(report['created'])).total_seconds()
            uuid.UUID(report['run_id'])
        except (KeyError,ValueError,TypeError) as e: raise ValueError('Invalid probe identity or time') from e
        if report.get('host_id')==host_identity() and report.get('probe_sha256')==digest(__file__) and 0<=age<=3600:
            with tempfile.TemporaryDirectory() as d: verified_record=preflight(d)
    effective={}
    for k in CAPS:
        claimed=checks.get(k,{}).get('state','unverified')
        # A remote/native claim can never become verified via this offline CLI.
        actual=verified_record['checks'][k]['state'] if verified_record and k in LOCAL_CAPS else 'unverified'
        effective[k]={'state':actual if claimed=='verified' else claimed}
    checks=effective
    candidates={'video':['procedural-video','native-video','connected-renderer'],'graphic':['raster-graphics','native-image','connected-renderer'],'editable-deck':['editable-presentation','connected-renderer']}
    result=[]
    for o in plan['outputs']:
        options=candidates[o['kind']]; verified=[k for k in options if checks.get(k,{}).get('state')=='verified']; pending=[k for k in options if checks.get(k,{}).get('state','unverified')=='unverified']
        result.append(dict(id=o['id'],verified_paths=verified,probe_before_use=pending,status='choose-by-creative-suitability' if verified else 'probe-or-handoff',fallback='preserve source and issue work order if no suitable verified path; never silently substitute output'))
    return dict(schema='creative-studio.routing/1',project_id=plan['project_id'],outputs=result,verification_record=verified_record,warning='Local verified routes require a fresh same-host execution. Self-asserted native/remote routes and older reports require an actual authorised probe; no authentication or production-scale guarantee.')

def run_regression(seconds=180):
    if type(seconds) is not int or seconds<1: raise ValueError('Invalid timeout')
    suites=[('creative',['-m','unittest','discover','-s','scripts','-p','test*.py']),('layout',['scripts/self_test.py']),('persistence',['-m','unittest','discover','-s','v07-persistence/tests']),('reuse',['-m','unittest','discover','-s','v08-reuse/tests']),('portability',['-m','unittest','discover','-s','v09-portability/tests']),('integration',['-m','unittest','discover','-s','v10-integration/tests'])]
    suites.append(('components',['v14-components/test_components.py']))
    suites.extend([('interactive',['v15-interactive/test_explore.py']),('snapshots',['v15-data/test_data.py'])])
    suites.append(('controls',['v15-control/test_control.py']))
    suites.append(('player',['v15-player/test_player.py']))
    suites.append(('web-audio',['v15-audio/test_audio.py']))
    suites.append(('scene',['v15-scene/test_scene.py']))
    results=[]
    for name,args in suites:
        start=time.monotonic()
        try:
            r=subprocess.run([sys.executable,*args],cwd=ROOT,timeout=seconds,capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}); results.append(dict(suite=name,status='pass' if r.returncode==0 else 'fail',returncode=r.returncode,output=r.stdout+r.stderr,elapsed_seconds=round(time.monotonic()-start,3)))
        except subprocess.TimeoutExpired: results.append(dict(suite=name,status='timeout',elapsed_seconds=round(time.monotonic()-start,3)))
    return dict(schema='creative-studio.regression/1',results=results,status='pass' if all(r['status']=='pass' for r in results) else 'incomplete-or-failed')

def main():
    a=argparse.ArgumentParser(); s=a.add_subparsers(dest='command',required=True)
    q=s.add_parser('package-check'); q.add_argument('zip'); q.add_argument('--max-bytes',type=int)
    q=s.add_parser('preflight'); q.add_argument('workspace'); q.add_argument('report')
    q=s.add_parser('route'); q.add_argument('delivery'); q.add_argument('capabilities'); q.add_argument('report')
    q=s.add_parser('regression'); q.add_argument('report'); q.add_argument('--timeout',type=int,default=180)
    x=a.parse_args()
    if x.command=='package-check': result=inspect_package(x.zip,x.max_bytes); print(json.dumps(result,indent=2)); return
    if x.command=='preflight': result=preflight(x.workspace)
    elif x.command=='route': result=route_options(read(x.delivery),read(x.capabilities))
    else: result=run_regression(x.timeout)
    dump(x.report,result); print(json.dumps(result,indent=2))
    if x.command=='regression' and result['status']!='pass': sys.exit(1)
if __name__=='__main__': main()
