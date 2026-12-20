#!/usr/bin/env python3
"""Additive reuse tools; no renderer, connector, or automatic executable loading."""
import argparse, hashlib, json, re, shutil, sys, tempfile, time, platform, os, importlib.metadata
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v07-persistence'/'persistence'))
import studio
CATEGORIES={'engine':'Engines','asset':'Library','brand':'Brands','recipe':'Recipes'}

def nonempty(x): return isinstance(x,str) and bool(x.strip())
def require(ok,msg):
    if not ok: raise ValueError(msg)
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def hashobj(x): return hashlib.sha256(canonical(x)).hexdigest()
def sha(x): return isinstance(x,str) and bool(re.fullmatch('[0-9a-f]{64}',x))
def scope(x):
    require(isinstance(x,str),'Scope required');
    if x!='shared': studio.ident(x)
    return x

def permitted(resource_scope,project_scope): return resource_scope=='shared' or resource_scope==project_scope

def pin(p):
    require(isinstance(p,dict) and set(p)=={'category','id','version','manifest_sha256'} and p.get('category') in CATEGORIES and sha(p.get('manifest_sha256')) and nonempty(p.get('id')) and nonempty(p.get('version')),'Invalid resource pin')
    studio.ident(p['id']); studio.ident(p['version']); return p

def location(repo,p):
    pin(p); return studio.safe(repo,f"{CATEGORIES[p['category']]}/{p['id']}/{p['version']}")

def check_meta(m):
    require(isinstance(m,dict),'Resource metadata must be object')
    require(m.get('category') in CATEGORIES,'Unknown category'); scope(m.get('scope'))
    for k in ('title','description','provenance','rights','entrypoint','host','harness'):
        require(nonempty(m.get(k)),f'Missing {k}')
    require(m.get('status') in ('draft','tested','approved'),'Invalid status')
    if m['status']=='approved':
        require(nonempty(m.get('approved_by')) and nonempty(m.get('approval_evidence')),'Explicit approval evidence required')
    require(isinstance(m.get('tags'),list) and all(nonempty(t) for t in m['tags']),'Tags must be strings')
    require(isinstance(m.get('dependencies'),list),'Dependencies must be list')
    for p in m['dependencies']: pin(p)
    return m

def load_ledger(path,expected_sha256,minimum_sequence):
    require(sha(expected_sha256),'Independently trusted approval ledger SHA-256 required')
    raw=Path(path).read_bytes(); require(hashlib.sha256(raw).hexdigest()==expected_sha256,'Approval ledger identity mismatch')
    doc=json.loads(raw); ledger_entries(doc); require(type(minimum_sequence) is int and minimum_sequence>=0,'Independently trusted minimum ledger sequence required'); require(doc.get('sequence',-1)>=minimum_sequence,'Approval ledger rollback rejected'); return doc

def ledger_entries(ledger):
    # The caller must obtain this file from an independently authorised, protected source.
    if ledger is None: return {}
    require(isinstance(ledger,dict),'Supply a verified ledger object; use load_ledger for files')
    doc=ledger
    require(doc.get('schema')=='creative-studio.approvals/1' and isinstance(doc.get('decisions'),list),'Invalid approval ledger')
    require(type(doc.get('sequence')) is int and doc['sequence']>=0,'Invalid or missing approval ledger sequence')
    result={}
    for row in doc['decisions']:
        require(isinstance(row,dict) and 'pin' in row,'Invalid approval decision')
        p=pin(row['pin']); require(row.get('decision') in ('approve','revoke','deprecate') and nonempty(row.get('authorised_by')) and nonempty(row.get('evidence')),'Invalid approval decision')
        result[canonical(p)]=row['decision']
    return result

def resolve(repo,p,project_scope,trail=None,*,ledger=None,evaluation=False,_memo=None,_decisions=None):
    """Verify each unique pin/scope once per operation; never execute source."""
    scope(project_scope); p=pin(p); path=location(repo,p); trail=set() if trail is None else set(trail)
    key=(p['category'],p['id'],p['version']); require(key not in trail,'Dependency cycle'); trail.add(key)
    memo={} if _memo is None else _memo; decisions=ledger_entries(ledger) if _decisions is None else _decisions
    mk=(canonical(p),project_scope,evaluation)
    if mk in memo: return memo[mk]
    m=studio.verify(path); require(studio.digest(path/'manifest.json')==p['manifest_sha256'],'Resource pin mismatch')
    require((m['project_id'],m['version'])==(p['id'],p['version']),'Resource identity mismatch')
    meta=check_meta(m['metadata']['resource']); require(meta['category']==p['category'],'Resource category mismatch')
    decision=decisions.get(canonical(p)); require(permitted(meta['scope'],project_scope),'Resource outside requested scope')
    require(meta['status'] in ('tested','approved') and decision not in ('revoke','deprecate') and (evaluation or decision=='approve'),'Resource not authorised for requested use')
    for dep in meta['dependencies']:
        resolve(repo,dep,meta['scope'],trail,evaluation=evaluation,_memo=memo,_decisions=decisions)
    memo[mk]=(path,m); return path,m

def register(repo,source,rid,version,meta,limit=0,*,ledger=None):
    """Use the same v0.7 snapshot/transport format in the resource namespaces."""
    repo=Path(repo).resolve(); source=Path(source).resolve(); studio.init(repo)
    studio.ident(rid); studio.ident(version); check_meta(meta)
    require(meta['status'] in ('draft','tested'),'Register draft/tested only; approval is an external ledger decision')
    require(not source.is_relative_to(repo) and not repo.is_relative_to(source),'Stage resource outside repository')
    memo={}; decisions=ledger_entries(ledger)
    for dep in meta['dependencies']: resolve(repo,dep,meta['scope'],evaluation=True,_memo=memo,_decisions=decisions)
    if meta['category'] in ('brand','recipe'):
        doc=studio.read(studio.safe(source,meta['entrypoint']))
        validate_definition(meta['category'],doc,meta['dependencies'])
    parent=studio.safe(repo,f"{CATEGORIES[meta['category']]}/{rid}"); parent.mkdir(parents=True,exist_ok=True); dest=parent/version
    if dest.exists(): raise FileExistsError(dest)
    lock=parent/'.write-lock'; lock.mkdir()
    try:
        with tempfile.TemporaryDirectory(prefix='.resource-',dir=parent) as tmp:
            snap=studio.snapshot(Path(tmp)/'repo',source,rid,version,dict(title=meta['title'],harness=meta['harness'],host=meta['host'],entrypoint=meta['entrypoint'],intent=meta['description'],status=meta['status'],qa=meta.get('qa',{}),resource=meta),limit)
            if dest.exists(): raise FileExistsError(dest)
            snap.rename(dest)
    finally: lock.rmdir()
    return {'category':meta['category'],'id':rid,'version':version,'manifest_sha256':studio.digest(dest/'manifest.json')}

def validate_definition(category,doc,deps):
    require(isinstance(doc,dict),'Definition must be an object')
    required={'brand':('identity','usage_rules','roles'),'recipe':('intent','instructions','output_profiles','roles')}[category]
    for k in required: require(k in doc,f'Missing definition field: {k}')
    require(isinstance(doc['roles'],dict),'Roles must be an object')
    pins={canonical(pin(p)) for p in deps}
    for role,p in doc['roles'].items():
        require(nonempty(role) and canonical(pin(p)) in pins,'Role must reference a pinned dependency')
    if category=='brand': require(isinstance(doc['identity'],dict) and isinstance(doc['usage_rules'],list) and all(nonempty(v) for v in doc['usage_rules']),'Invalid brand definition')
    else: require(nonempty(doc['intent']) and isinstance(doc['instructions'],list) and all(nonempty(v) for v in doc['instructions']) and isinstance(doc['output_profiles'],list) and bool(doc['output_profiles']),'Invalid recipe definition')

def catalogue(repo,project_scope="shared",*,ledger=None):
    repo=Path(repo); scope(project_scope); entries=[]; rejected=[]; decisions=ledger_entries(ledger); memo={}
    for cat,folder in CATEGORIES.items():
        for path in sorted((repo/folder).glob('*/*/manifest.json')):
            if any(x.startswith('.') for x in path.relative_to(repo).parts): continue
            try:
                m=studio.verify(path.parent); meta=check_meta(m['metadata']['resource']); rid,ver=path.parent.parent.name,path.parent.name
                require((m['project_id'],m['version'],meta['category'])==(rid,ver,cat),'Inventory identity mismatch')
                if not permitted(meta['scope'],project_scope): continue
                p=dict(category=cat,id=rid,version=ver,manifest_sha256=studio.digest(path)); decision=decisions.get(canonical(p))
                effective='approved' if decision=='approve' and meta['status'] in ('tested','approved') else ('tested' if meta['status']=='approved' else meta['status'])
                if decision in ('revoke','deprecate'): effective=decision
                if effective in ('approved','tested'):
                    try: resolve(repo,p,project_scope,_memo=memo,_decisions=decisions,evaluation=effective=='tested')
                    except (ValueError,KeyError,TypeError,OSError): effective='blocked'
                if effective=='blocked': continue
                entries.append(dict(**p,**{k:meta[k] for k in ('title','description','tags','scope','provenance','rights','dependencies')},status=effective))
            except (ValueError,KeyError,TypeError,OSError) as e: rejected.append({'reason':'Invalid resource omitted'})
    return {'schema':'creative-studio.resources/1','scope':project_scope,'entries':entries,'rejected':rejected}

def search(cat,query,project_scope,category=None):
    """Search catalogue only: results are candidates, not proof of payload integrity."""
    scope(project_scope); require(cat.get('schema')=='creative-studio.resources/1','Invalid catalogue')
    require(category is None or category in CATEGORIES,'Invalid category')
    words=set(query.lower().split()); hits=[]
    for e in cat['entries']:
        if e['status']!='approved' or not permitted(e['scope'],project_scope) or (category and e['category']!=category): continue
        text=' '.join([e['title'],e['description'],e['id'],*e['tags']]).lower(); score=sum(w in text for w in words)
        if not words or score: hits.append((score,e))
    return [e for _,e in sorted(hits,key=lambda x:(-x[0],x[1]['id'],x[1]['version']))]

def evaluation_guard(ledger,evaluation,allow_ungoverned_evaluation):
    require(not evaluation or ledger is not None or allow_ungoverned_evaluation is True,'Ungoverned evaluation requires explicit acknowledgement; revocation status unknown')

def materialize(repo,p,project_scope,dest,*,ledger=None,evaluation=False,allow_ungoverned_evaluation=False):
    evaluation_guard(ledger,evaluation,allow_ungoverned_evaluation)
    path,_=resolve(repo,p,project_scope,ledger=ledger,evaluation=evaluation); return studio.restore(path,dest)

def derivative_plan(parent,profiles,intent,pins,project_scope,repo=None,ledger=None,evaluation=False,allow_ungoverned_evaluation=False):
    require(isinstance(parent,dict) and sha(parent.get('manifest_sha256')),'Trusted parent digest required')
    studio.ident(parent['project_id']); studio.ident(parent['version']); scope(project_scope)
    require(isinstance(profiles,list) and bool(profiles) and all(isinstance(p,dict) and nonempty(p.get('id')) for p in profiles),'Output profiles required')
    require(len({p['id'] for p in profiles})==len(profiles),'Duplicate profiles'); require(nonempty(intent),'New communicative intent required')
    require(isinstance(pins,list),'Resource pins required'); [pin(p) for p in pins]
    require(repo is not None,'Repository required to verify parent and plan pins')
    evaluation_guard(ledger,evaluation,allow_ungoverned_evaluation)
    path=studio.safe(repo,f"Projects/{parent['project_id']}/{parent['version']}")
    require(path.is_dir(),'Plan parent snapshot missing')
    m=studio.verify(path); require((m['project_id'],m['version'])==(parent['project_id'],parent['version']) and studio.digest(path/'manifest.json')==parent['manifest_sha256'],'Plan parent identity mismatch')
    memo={}
    for p in pins: resolve(repo,p,project_scope,ledger=ledger,evaluation=evaluation,_memo=memo)
    return {'schema':'creative-studio.derivative-plan/1','parent':parent,'scope':project_scope,'intent':intent,'profiles':profiles,'resources':pins,'status':'planned','evaluation_only':evaluation,'requires':['fresh creative direction','format-specific composition','rights and QA review','new immutable snapshot']}

def plan_verify(path,repo,expected_plan_sha256,*,ledger=None,allow_ungoverned_evaluation=False):
    """Validate the persisted exact plan, parent payload and current resource decisions."""
    path=Path(path); require(sha(expected_plan_sha256),'Trusted plan SHA-256 required')
    raw=path.read_bytes(); require(hashlib.sha256(raw).hexdigest()==expected_plan_sha256,'Plan identity mismatch')
    doc=json.loads(raw); require(isinstance(doc,dict) and doc.get('schema')=='creative-studio.derivative-plan/1' and doc.get('status')=='planned' and type(doc.get('evaluation_only')) is bool,'Invalid persisted plan')
    checked=derivative_plan(doc['parent'],doc['profiles'],doc['intent'],doc['resources'],doc['scope'],repo=repo,ledger=ledger,evaluation=doc['evaluation_only'],allow_ungoverned_evaluation=allow_ungoverned_evaluation)
    require(doc==checked,'Unexpected or altered plan fields')
    return {'verified':True,'plan_sha256':expected_plan_sha256,'parent':checked['parent'],'evaluation_only':checked['evaluation_only'],'resources':checked['resources']}

def inventory(root):
    root=Path(root); require(root.is_dir() and not root.is_symlink(),'Directory required'); result=[]; seen=set()
    for p in sorted(root.rglob('*')):
        require(not p.is_symlink(),'Symlink not allowed')
        if p.is_dir(): continue
        require(p.is_file(),'Unsupported filesystem item'); rel=p.relative_to(root).as_posix(); studio.safe(root,rel)
        require(rel.casefold() not in seen,'Case collision'); seen.add(rel.casefold())
        result.append({'path':rel,'bytes':p.stat().st_size,'sha256':studio.digest(p)})
    require(bool(result),'Empty inventory'); return result

def runtime_fingerprint():
    packages=sorted((d.metadata.get('Name','').lower(),d.version) for d in importlib.metadata.distributions())
    executables={}
    for name in ('ffmpeg','ffprobe'):
        path=shutil.which(name); executables[name]=studio.digest(Path(path)) if path else None
    return {'python':sys.version,'python_executable':studio.digest(Path(sys.executable).resolve()),'platform':platform.platform(),'machine':platform.machine(),'packages':packages,'executables':executables,'environment':{k:os.environ.get(k) for k in ('LANG','LC_ALL','TZ','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','PYTHONHASHSEED','CUDA_VISIBLE_DEVICES')}}

def task_key(inputs,contract):
    """Exact whole-task or independently renderable segment reuse, never automatic splicing."""
    require(isinstance(contract,dict) and contract.get('deterministic') is True,'Task not declared deterministic')
    for k in ('task','scope','environment','parameters','dependency_boundary'):
        require(k in contract,f'Missing task contract: {k}')
    scope(contract['scope']); require(nonempty(contract['task']) and nonempty(contract['dependency_boundary']),'Task and dependency boundary required')
    require(isinstance(contract['environment'],dict) and bool(contract['environment']) and isinstance(contract['parameters'],dict),'Environment/parameters required')
    return hashobj({'schema':'creative-studio.task/2','runtime':runtime_fingerprint(),'contract':contract,'inputs':inventory(inputs)})

def cache_path(cache,key):
    require(sha(key),'Invalid task key'); return studio.safe(cache,key)

def verify_cache(path,key):
    require(path.is_dir() and not path.is_symlink() and not (path/'receipt.json').is_symlink(),'Unsafe cache entry'); m=studio.read(path/'receipt.json'); require(m.get('schema')=='creative-studio.cache/1' and m.get('key')==key,'Cache identity mismatch')
    require(set(p.name for p in path.iterdir())=={'receipt.json','outputs'},'Unexpected cache entries')
    require(inventory(path/'outputs')==m['outputs'],'Cached output integrity mismatch'); return m

def cache_put(cache,key,outputs,elapsed_s):
    require(type(elapsed_s) in (int,float) and 0<=elapsed_s<float('inf'),'Invalid measured duration')
    cache=Path(cache).resolve(); outputs=Path(outputs).resolve(); require(not cache.is_relative_to(outputs) and not outputs.is_relative_to(cache),'Separate output staging required'); cache.mkdir(parents=True,exist_ok=True); dest=cache_path(cache,key)
    if dest.exists(): raise FileExistsError(dest)
    lock=cache/(key+'.lock'); lock.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=cache,prefix='.cache-') as t:
            p=Path(t)/'entry'; p.mkdir(); rows=inventory(outputs); shutil.copytree(outputs,p/'outputs')
            studio.write(p/'receipt.json',{'schema':'creative-studio.cache/1','key':key,'outputs':rows,'render_elapsed_s':elapsed_s})
            verify_cache(p,key)
            if dest.exists(): raise FileExistsError(dest)
            p.rename(dest)
    finally: lock.rmdir()
    return dest

def cache_get(cache,key,dest):
    start=time.perf_counter(); path=cache_path(cache,key); dest=Path(dest).resolve()
    require(not path.is_symlink(),'Unsafe cache entry')
    if not path.exists(): return {'hit':False,'key':key,'lookup_s':time.perf_counter()-start}
    if dest.exists() or dest.is_relative_to(Path(cache).resolve()): raise FileExistsError(dest)
    m=verify_cache(path,key); dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.cache-restore-') as t:
        stage=Path(t)/'out'; shutil.copytree(path/'outputs',stage); require(inventory(stage)==m['outputs'],'Restored cache mismatch')
        if dest.exists(): raise FileExistsError(dest)
        stage.rename(dest)
    return {'hit':True,'key':key,'restore_s':time.perf_counter()-start,'prior_render_s':m['render_elapsed_s'],'bytes_reused':sum(x['bytes'] for x in m['outputs']),'files_reused':len(m['outputs'])}

def quarantine(cache,key):
    cache=Path(cache).resolve(); path=cache_path(cache,key); require(path.is_dir() and not path.is_symlink(),'Cache entry required')
    lock=cache/(key+'.lock'); lock.mkdir()
    try:
        try: verify_cache(path,key)
        except (ValueError,KeyError,TypeError,OSError): pass
        else: raise ValueError('Refusing to quarantine valid entry')
        q=cache/'.quarantine'; q.mkdir(exist_ok=True); require(not q.is_symlink(),'Unsafe quarantine')
        dest=q/(key+'-'+str(time.time_ns())); path.rename(dest); return dest
    finally: lock.rmdir()

def telemetry(path,event):
    require(isinstance(event,dict) and set(event)<= {'action','elapsed_s','bytes','connector_calls','model_usage','project_id','task','resource','resource_pins','notes'},'Unexpected telemetry field')
    require(event.get('action') in ('generate','reuse','adapt','render','transfer','cache-hit','cache-miss'),'Unknown action')
    for k in ('elapsed_s','bytes','connector_calls','model_usage'):
        if event.get(k) is not None: require(type(event[k]) in (int,float) and 0<=event[k]<float('inf'),f'Invalid {k}')
    for k in ('bytes','connector_calls'):
        if event.get(k) is not None: require(type(event[k]) is int,f'{k} must be an integer')
    for k in ('project_id','task','resource','notes'):
        if event.get(k) is not None: require(isinstance(event[k],str),f'Invalid {k}')
    if 'resource_pins' in event:
        require(isinstance(event['resource_pins'],list),'resource_pins must be a list'); [pin(p) for p in event['resource_pins']]
    with Path(path).open('a',encoding='utf-8') as f: f.write(canonical({'time':studio.now(),**event}).decode()+'\n')

def dedup_plan(parent,child,expected_parent,expected_child):
    """Read-only potential logical payload savings. Not a transport format."""
    parent=Path(parent); child=Path(child)
    require(sha(expected_parent) and sha(expected_child),'Trusted manifest hashes required')
    a=studio.verify(parent); b=studio.verify(child)
    require(studio.digest(parent/'manifest.json')==expected_parent and studio.digest(child/'manifest.json')==expected_child,'Snapshot identity mismatch')
    require(a['project_id']==b['project_id'] and b['metadata'].get('parent_version')==a['version'] and b['metadata'].get('parent_manifest_sha256')==expected_parent,'Direct parent lineage required')
    # Only direct same-project parent, no cross-client blob pooling. Logical files, including chunked ones.
    available={(x['sha256'],x['bytes']):x['path'] for x in a['files']}; reused=[]; new=[]
    for row in b['files']:
        match=available.get((row['sha256'],row['bytes']))
        item={k:row[k] for k in ('path','sha256','bytes')}
        if match is None: new.append(item)
        else: reused.append(dict(item,parent_path=match))
    total=sum(x['bytes'] for x in b['files']); saved=sum(x['bytes'] for x in reused)
    return {'schema':'creative-studio.dedup-estimate/1','project_id':a['project_id'],'parent_manifest_sha256':expected_parent,'child_manifest_sha256':expected_child,'parent_version':a['version'],'child_version':b['version'],'logical_bytes':total,'matching_parent_bytes':saved,'new_logical_bytes':total-saved,'matching_files':reused,'new_files':new,'transport_saving_measured':False,'requires':'Verified matching parent bytes already available; not a delta archive or a remote transfer measurement'}

def main():
    p=argparse.ArgumentParser(); sp=p.add_subparsers(dest='cmd',required=True)
    def sub(name,args):
        q=sp.add_parser(name)
        for a in args: q.add_argument(a)
        return q
    q=sub('register',['repo','source','id','version','metadata']); q.add_argument('--max-part-bytes',type=int,default=0); q.add_argument('--ledger')
    q=sub('catalogue',['repo','output']); q.add_argument('--scope',default='shared'); q.add_argument('--ledger'); q=sub('search',['catalogue','query','scope']); q.add_argument('--category',choices=CATEGORIES)
    q=sub('materialize',['repo','pin','scope','dest']); q.add_argument('--ledger'); q=sub('evaluate',['repo','pin','scope','dest']); q.add_argument('--ledger'); q=sub('plan',['request','output']); q.add_argument('--repo'); q.add_argument('--ledger'); q.add_argument('--evaluation',action='store_true'); sub('quarantine',['cache','key']); sub('dedup-plan',['parent','child','parent_sha256','child_sha256','output']); sub('runtime',[]); sub('task-key',['inputs','contract']); sub('cache-put',['cache','key','outputs','elapsed_s']); sub('cache-get',['cache','key','dest']); sub('telemetry',['log','event'])
    q=sub('plan-verify',['repo','plan','expected_plan_sha256']); q.add_argument('--ledger')
    for command in ('register','catalogue','materialize','evaluate','plan','plan-verify'):
        sp.choices[command].add_argument('--ledger-sha256'); sp.choices[command].add_argument('--minimum-ledger-sequence',type=int)
    for command in ('evaluate','plan','plan-verify'): sp.choices[command].add_argument('--allow-ungoverned-evaluation',action='store_true')
    a=p.parse_args(); c=a.cmd
    ledger_path=getattr(a,'ledger',None); expected=getattr(a,'ledger_sha256',None)
    require(bool(ledger_path)==bool(expected),'Supply both --ledger and independently trusted --ledger-sha256')
    minimum=getattr(a,'minimum_ledger_sequence',None)
    require((minimum is not None)==bool(ledger_path),'Supply independently trusted --minimum-ledger-sequence with ledger')
    ledger=load_ledger(ledger_path,expected,minimum) if ledger_path else None
    if c=='register': out=register(a.repo,a.source,a.id,a.version,studio.read(a.metadata),a.max_part_bytes,ledger=ledger)
    elif c=='catalogue': out=catalogue(a.repo,a.scope,ledger=ledger); studio.write(a.output,out)
    elif c=='search': out=search(studio.read(a.catalogue),a.query,a.scope,a.category)
    elif c in ('materialize','evaluate'): out=str(materialize(a.repo,studio.read(a.pin),a.scope,a.dest,ledger=ledger,evaluation=c=='evaluate',allow_ungoverned_evaluation=getattr(a,'allow_ungoverned_evaluation',False)))
    elif c=='plan': out=derivative_plan(**studio.read(a.request),repo=a.repo,ledger=ledger,evaluation=a.evaluation,allow_ungoverned_evaluation=a.allow_ungoverned_evaluation); studio.write(a.output,out)
    elif c=='plan-verify': out=plan_verify(a.plan,a.repo,a.expected_plan_sha256,ledger=ledger,allow_ungoverned_evaluation=a.allow_ungoverned_evaluation)
    elif c=='task-key': out=task_key(a.inputs,studio.read(a.contract))
    elif c=='cache-put': out=str(cache_put(a.cache,a.key,a.outputs,float(a.elapsed_s)))
    elif c=='cache-get': out=cache_get(a.cache,a.key,a.dest)
    elif c=='quarantine': out=str(quarantine(a.cache,a.key))
    elif c=='runtime': out=runtime_fingerprint()
    elif c=='dedup-plan': out=dedup_plan(a.parent,a.child,a.parent_sha256,a.child_sha256); studio.write(a.output,out)
    elif c=='telemetry': telemetry(a.log,studio.read(a.event)); out={'recorded':True}
    print(json.dumps(out,indent=2))
if __name__=='__main__': main()
