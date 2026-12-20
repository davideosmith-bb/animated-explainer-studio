#!/usr/bin/env python3
"""Portable, stdlib-only persistence for Creative Studio; no cloud credentials required."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

FOLDERS=('Studio','Engines','Library','Brands','Recipes','Projects','Catalogue','Exchange','Archive')
ROLES={'Brief':'brief','Source':'source','Assets':'asset','Audio':'audio','Configuration':'configuration','Deliverables':'deliverable','Documentation':'documentation','QA':'qa'}
SKIP={'__pycache__','.git','.DS_Store','.pytest_cache'}

def now(): return datetime.now(timezone.utc).isoformat()
def digest(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,obj):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.tmp-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(obj,f,indent=2,ensure_ascii=False); f.write('\n')
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def ident(s):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}',s) or s in ('.','..'): raise ValueError(f'Invalid identifier: {s}')
    return s
def safe(root,rel):
    p=PurePosixPath(rel)
    if p.is_absolute() or not p.parts or p.as_posix()!=rel or '\\' in rel or any(x in ('.','..') or ':' in x for x in p.parts): raise ValueError(f'Unsafe relative path: {rel}')
    root=Path(root).resolve(); target=root.joinpath(*p.parts)
    if not target.resolve().is_relative_to(root): raise ValueError(f'Path escapes root: {rel}')
    return target

def init(repo):
    repo=Path(repo); repo.mkdir(parents=True,exist_ok=True)
    for f in FOLDERS: (repo/f).mkdir(exist_ok=True)
    if not (repo/'repository.json').exists(): write(repo/'repository.json',{'schema':'creative-studio.repository/1','created':now(),'storage':'ordinary-files','policy':'immutable committed snapshots; single writer per project'})

def parent_identity(root, project, version, expected=None):
    root=Path(root); m=read(root/'manifest.json'); c=read(root/'COMMITTED.json'); sha=digest(root/'manifest.json')
    if m.get('schema')!='creative-studio.snapshot/1' or m.get('project_id')!=project or m.get('version')!=version or c.get('manifest_sha256')!=sha or (expected is not None and expected!=sha):
        raise ValueError('Parent identity or digest mismatch')
    return sha

def snapshot(repo, source, project, version, meta, limit=0, parent_receipt=None):
    project,version=ident(project),ident(version); source=Path(source).resolve(); repo=Path(repo).resolve(); init(repo)
    if not source.is_dir() or repo.is_relative_to(source) or source.is_relative_to(repo): raise ValueError('Source must be a separate staging directory outside repository')
    if limit<0: raise ValueError('limit must be nonnegative')
    parent=repo/'Projects'/project; dest=parent/version
    if dest.exists(): raise FileExistsError(dest)
    if not isinstance(meta,dict): raise ValueError('metadata must be an object')
    for k in ('title','harness','host','entrypoint','intent','status','qa'):
        if k not in meta: raise ValueError(f'Missing metadata: {k}')
    if meta['status'] not in ('draft','tested','approved'): raise ValueError('Invalid status')
    meta=dict(meta)
    if meta.get('parent_version'):
        pv=ident(meta['parent_version'])
        if pv==version: raise ValueError('Self parent')
        prev=parent/pv
        if parent_receipt is None:
            verify(prev); mode='full-local'
        else:
            if not meta.get('parent_manifest_sha256'): raise ValueError('Receipt requires independently recorded parent manifest hash')
            prev=Path(parent_receipt); mode='manifest-only'
        meta['parent_manifest_sha256']=parent_identity(prev,project,pv,meta.get('parent_manifest_sha256'))
        meta['parent_verification']=mode
    elif parent_receipt is not None or meta.get('parent_manifest_sha256'): raise ValueError('Parent version required')
    parent.mkdir(parents=True,exist_ok=True)
    lock=parent/'.write-lock'; lock.mkdir()
    stage=None
    try:
        stage=Path(tempfile.mkdtemp(prefix='.stage-',dir=parent))
        records=[]; seen=set()
        for p in sorted(source.rglob('*')):
            rel=p.relative_to(source).as_posix()
            if any(x in SKIP for x in PurePosixPath(rel).parts): continue
            if p.is_symlink(): raise ValueError(f'Symlink not allowed: {rel}')
            if not p.is_file(): continue
            key=rel.casefold()
            if key in seen: raise ValueError(f'Case collision: {rel}')
            seen.add(key); safe(stage,rel)
            if rel in ('manifest.json','COMMITTED.json') or rel.startswith('payload/') or rel.startswith('parts/'): raise ValueError(f'Reserved path: {rel}')
            size=p.stat().st_size; sha=digest(p); role=ROLES.get(rel.split('/')[0],'other')
            rec={'path':rel,'bytes':size,'sha256':sha,'role':role}
            if limit and size>limit:
                rec['storage']='parts'; rec['parts']=[]
                with p.open('rb') as f:
                    i=0
                    while data:=f.read(limit):
                        i+=1; name=f'parts/{sha}/{i:06d}.part'; target=safe(stage,name); target.parent.mkdir(parents=True,exist_ok=True)
                        if not target.exists(): target.write_bytes(data)
                        rec['parts'].append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
            else:
                rec['storage']='whole'; rec['stored_path']='payload/'+rel; target=safe(stage,rec['stored_path']); target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(p,target)
            records.append(rec)
        if not records: raise ValueError('No files')
        paths={r['path'] for r in records}
        for required in ('README.md','HANDOFF.md'):
            if required not in paths: raise ValueError(f'Missing {required}')
        if meta['entrypoint'] not in paths: raise ValueError('Entrypoint missing from source')
        m={'schema':'creative-studio.snapshot/1','project_id':project,'version':version,'created':now(),'metadata':meta,'files':records}
        write(stage/'manifest.json',m); write(stage/'COMMITTED.json',{'manifest_sha256':digest(stage/'manifest.json'),'created':now()}); verify(stage)
        if dest.exists(): raise FileExistsError(dest)
        stage.rename(dest)
        return dest
    finally:
        try:
            if stage is not None and stage.exists(): shutil.rmtree(stage)
        finally:
            lock.rmdir()
            # Do not remove the project directory: another local writer may acquire its lock.


def verify(snapshot_dir):
    root=Path(snapshot_dir); m=read(root/'manifest.json'); c=read(root/'COMMITTED.json')
    if m.get('schema')!='creative-studio.snapshot/1' or digest(root/'manifest.json')!=c['manifest_sha256']: raise ValueError('Manifest integrity failure')
    ident(m['project_id']); ident(m['version']); seen=set(); expected={'manifest.json','COMMITTED.json'}
    for r in m['files']:
        safe(root,r['path']); key=r['path'].casefold()
        if key in seen: raise ValueError('Duplicate path')
        seen.add(key); h=hashlib.sha256(); total=0
        if r['storage']=='whole': parts=[{'path':r['stored_path'],'bytes':r['bytes'],'sha256':r['sha256']}]
        elif r['storage']=='parts' and r['parts']: parts=r['parts']
        else: raise ValueError('Invalid storage')
        for part in parts:
            physical=part['path']; expected.add(physical)
            if not physical.startswith('payload/' if r['storage']=='whole' else 'parts/'): raise ValueError('Invalid physical storage path')
            p=safe(root,physical); ph=hashlib.sha256(); n=0
            with p.open('rb') as f:
                while data:=f.read(1024*1024): h.update(data); ph.update(data); n+=len(data)
            if n!=part['bytes'] or ph.hexdigest()!=part['sha256']: raise ValueError(f'Part integrity failure: {part["path"]}')
            total+=n
        if total!=r['bytes'] or h.hexdigest()!=r['sha256']: raise ValueError(f'File integrity failure: {r["path"]}')
    actual=set()
    for p in root.rglob('*'):
        if p.is_symlink(): raise ValueError(f'Symlink in snapshot: {p}')
        if p.is_file(): actual.add(p.relative_to(root).as_posix())
        elif not p.is_dir(): raise ValueError(f'Unsupported filesystem item: {p}')
    if actual!=expected: raise ValueError(f'Snapshot inventory mismatch: extra={sorted(actual-expected)} missing={sorted(expected-actual)}')
    return m

def restore(snapshot_dir,dest):
    root=Path(snapshot_dir).resolve(); dest=Path(dest).resolve()
    if dest.exists() or dest.is_relative_to(root): raise FileExistsError(dest)
    m=verify(root); dest.parent.mkdir(parents=True,exist_ok=True); stage=Path(tempfile.mkdtemp(prefix='.restore-',dir=dest.parent))
    try:
        for r in m['files']:
            out=safe(stage,r['path']); out.parent.mkdir(parents=True,exist_ok=True)
            parts=[{'path':r['stored_path']}] if r['storage']=='whole' else r['parts']
            with out.open('wb') as f:
                for part in parts:
                    with safe(root,part['path']).open('rb') as src: shutil.copyfileobj(src,f)
            if digest(out)!=r['sha256']: raise ValueError(f'Restore integrity failure: {r["path"]}')
        if dest.exists(): raise FileExistsError(dest)
        stage.rename(dest); return dest
    finally:
        if stage.exists(): shutil.rmtree(stage)

def catalogue(repo):
    repo=Path(repo); init(repo); entries=[]; rejected=[]
    for p in sorted((repo/'Projects').glob('*/*/manifest.json')):
        if any(x.startswith('.') for x in p.relative_to(repo).parts): continue
        try:
            m=verify(p.parent)
            if p.parent.name!=m['version'] or p.parent.parent.name!=m['project_id']: raise ValueError('Path mismatch')
            entries.append({'project_id':m['project_id'],'version':m['version'],'title':m['metadata']['title'],'status':m['metadata']['status'],'path':p.parent.relative_to(repo).as_posix(),'manifest_sha256':digest(p),'parent_version':m['metadata'].get('parent_version'),'parent_manifest_sha256':m['metadata'].get('parent_manifest_sha256'),'parent_verification':m['metadata'].get('parent_verification')})
        except Exception as e: rejected.append({'path':p.parent.relative_to(repo).as_posix(),'error':str(e)})
    result={'schema':'creative-studio.catalogue/1','generated':now(),'entries':entries,'rejected':rejected}; write(repo/'Catalogue'/'projects.json',result); return result

def bundle(snapshot_dir, destination, limit=0):
    """Transport a verified snapshot as one ZIP or bounded byte slices. Never overwrite."""
    root=Path(snapshot_dir).resolve(); dest=Path(destination).resolve(); m=verify(root)
    if limit<0 or dest.exists() or dest.is_relative_to(root): raise ValueError('Invalid bundle destination or limit')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        t=Path(tmp); out=t/'transport'; out.mkdir(); archive=t/'snapshot.zip'
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for p in sorted(root.rglob('*')):
                if p.is_file(): z.write(p,p.relative_to(root).as_posix())
        size=archive.stat().st_size; parts=[]
        if limit and size>limit:
            with archive.open('rb') as f:
                i=0
                while data:=f.read(limit):
                    i+=1; p=out/f'{i:06d}.part'; p.write_bytes(data); parts.append({'path':p.name,'bytes':len(data),'sha256':digest(p)})
        else:
            p=out/'snapshot.zip'; shutil.copyfile(archive,p); parts=[{'path':p.name,'bytes':size,'sha256':digest(p)}]
        write(out/'TRANSPORT.json',{'schema':'creative-studio.transport/1','project_id':m['project_id'],'version':m['version'],'manifest_sha256':digest(root/'manifest.json'),'bytes':size,'sha256':digest(archive),'parts':parts})
        if dest.exists(): raise FileExistsError(dest)
        out.rename(dest)
    return dest

def unbundle(bundle_dir,destination,expect_manifest_sha256=None):
    root=Path(bundle_dir).resolve(); dest=Path(destination).resolve(); m=read(root/'TRANSPORT.json')
    if m.get('schema')!='creative-studio.transport/1' or not m.get('parts'): raise ValueError('Invalid transport manifest')
    if expect_manifest_sha256 is not None:
        if not re.fullmatch(r'[0-9a-f]{64}',expect_manifest_sha256): raise ValueError('Invalid expected manifest SHA-256')
        if m.get('manifest_sha256')!=expect_manifest_sha256: raise ValueError('Expected manifest SHA-256 mismatch')
    if dest.exists() or dest.is_relative_to(root): raise FileExistsError(dest)
    names=[p['path'] for p in m['parts']]
    if names!=['snapshot.zip'] and names!=[f'{i:06d}.part' for i in range(1,len(names)+1)]: raise ValueError('Invalid transport part sequence')
    if {p.name for p in root.iterdir()}!=set(names)|{'TRANSPORT.json'}: raise ValueError('Unexpected transport entries')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        t=Path(tmp); archive=t/'snapshot.zip'; stage=t/'snapshot'; stage.mkdir()
        with archive.open('wb') as f:
            for part in m['parts']:
                p=safe(root,part['path'])
                if p.is_symlink() or p.stat().st_size!=part['bytes'] or digest(p)!=part['sha256']: raise ValueError('Transport part integrity failure')
                with p.open('rb') as src: shutil.copyfileobj(src,f)
        if archive.stat().st_size!=m['bytes'] or digest(archive)!=m['sha256']: raise ValueError('Transport archive integrity failure')
        with zipfile.ZipFile(archive) as z:
            seen=set()
            for item in z.infolist():
                rel=item.filename; p=safe(stage,rel)
                if item.is_dir() or rel.casefold() in seen or (item.external_attr>>16)&0o170000==0o120000: raise ValueError('Unsafe ZIP entry')
                seen.add(rel.casefold()); p.parent.mkdir(parents=True,exist_ok=True)
                with z.open(item) as src,p.open('xb') as f: shutil.copyfileobj(src,f)
        verified=verify(stage)
        if verified['project_id']!=m['project_id'] or verified['version']!=m['version'] or digest(stage/'manifest.json')!=m['manifest_sha256']: raise ValueError('Transport snapshot identity mismatch')
        if dest.exists(): raise FileExistsError(dest)
        stage.rename(dest)
    return dest

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('init'); a.add_argument('repo',type=Path)
    a=sub.add_parser('snapshot'); a.add_argument('repo',type=Path); a.add_argument('source',type=Path); a.add_argument('project'); a.add_argument('version'); a.add_argument('--metadata',type=Path,required=True); a.add_argument('--max-part-bytes',type=int,default=0); a.add_argument('--parent-receipt',type=Path)
    a=sub.add_parser('verify'); a.add_argument('snapshot',type=Path)
    a=sub.add_parser('restore'); a.add_argument('snapshot',type=Path); a.add_argument('destination',type=Path)
    a=sub.add_parser('catalogue'); a.add_argument('repo',type=Path)
    a=sub.add_parser('bundle'); a.add_argument('snapshot',type=Path); a.add_argument('destination',type=Path); a.add_argument('--max-part-bytes',type=int,default=0)
    a=sub.add_parser('unbundle'); a.add_argument('bundle',type=Path); a.add_argument('destination',type=Path); a.add_argument('--expect-manifest-sha256',required=True,help='Independently trusted snapshot manifest SHA-256')
    a=p.parse_args()
    if a.cmd=='init': init(a.repo); print(a.repo)
    elif a.cmd=='snapshot': print(snapshot(a.repo,a.source,a.project,a.version,read(a.metadata),a.max_part_bytes,a.parent_receipt))
    elif a.cmd=='verify': print(json.dumps({'verified':len(verify(a.snapshot)['files'])}))
    elif a.cmd=='restore': print(restore(a.snapshot,a.destination))
    elif a.cmd=='bundle': print(bundle(a.snapshot,a.destination,a.max_part_bytes))
    elif a.cmd=='unbundle': print(unbundle(a.bundle,a.destination,a.expect_manifest_sha256))
    elif a.cmd=='catalogue': print(json.dumps(catalogue(a.repo),indent=2))
if __name__=='__main__': main()
