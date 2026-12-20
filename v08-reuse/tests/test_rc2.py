import sys, tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import reuse as r
class RC2(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name); self.repo=self.root/'repo'; self.src=self.root/'src'; self.src.mkdir()
  for f in ('README.md','HANDOFF.md','engine.py'): (self.src/f).write_text(f)
  self.meta=dict(category='engine',scope='shared',title='Test',description='camera',provenance='fixture',rights='fixture',entrypoint='engine.py',host='test',harness='0.8',status='tested',tags=['camera'],dependencies=[])
  self.ledger={'schema':'creative-studio.approvals/1','sequence':1,'decisions':[]}
 def reg(self,id='E',**kw): return r.register(self.repo,self.src,id,'v1',{**self.meta,**kw},ledger=self.ledger)
 def decide(self,p,decision='approve'): self.ledger['decisions'].append(dict(pin=p,decision=decision,authorised_by='synthetic fixture',evidence='test only'))
 def test_candidate_evaluate(self):
  p=self.reg(); r.materialize(self.repo,p,'P',self.root/'out',evaluation=True,allow_ungoverned_evaluation=True); self.assertRaises(ValueError,r.resolve,self.repo,p,'P')
 def test_approval_external(self):
  self.assertRaises(ValueError,self.reg,status='approved',approved_by='self',approval_evidence='self'); p=self.reg(); self.assertRaises(ValueError,r.resolve,self.repo,p,'P'); self.decide(p); r.resolve(self.repo,p,'P',ledger=self.ledger)
 def test_revoke(self):
  p=self.reg(); self.decide(p); r.resolve(self.repo,p,'P',ledger=self.ledger); self.decide(p,'revoke'); self.assertRaises(ValueError,r.resolve,self.repo,p,'P',ledger=self.ledger); self.assertRaises(ValueError,r.resolve,self.repo,p,'P',ledger=self.ledger,evaluation=True)
 def test_deprecate(self):
  p=self.reg(); self.decide(p); self.decide(p,'deprecate'); self.assertEqual(r.search(r.catalogue(self.repo,ledger=self.ledger),'','P'),[])
 def test_candidate_dependency(self):
  p=self.reg(); q=self.reg('Q',dependencies=[p]); r.resolve(self.repo,q,'P',evaluation=True); self.decide(q); self.assertRaises(ValueError,r.resolve,self.repo,q,'P',ledger=self.ledger); self.decide(p); r.resolve(self.repo,q,'P',ledger=self.ledger)
 def test_diamond(self):
  a=self.reg(); b=self.reg('B',dependencies=[a]); c=self.reg('C',dependencies=[a]); d=self.reg('D',dependencies=[b,c]);
  with patch.object(r.studio,'verify',wraps=r.studio.verify) as v:
   r.resolve(self.repo,d,'shared',evaluation=True); self.assertEqual(v.call_count,4)
 def test_scope_catalogue(self):
  self.reg(scope='ClientA'); self.assertEqual(r.catalogue(self.repo)['entries'],[]); self.assertEqual(len(r.catalogue(self.repo,'ClientA')['entries']),1)
 def test_plan_missing_repo(self):
  p=self.reg(); snap=r.studio.snapshot(self.repo,self.src,'P','v1',dict(title='t',harness='0.8',host='h',entrypoint='engine.py',intent='i',status='draft',qa={})); parent={'project_id':'P','version':'v1','manifest_sha256':r.studio.digest(snap/'manifest.json')}; self.assertRaises(ValueError,r.derivative_plan,parent,[{'id':'sq'}],'intent',[p],'P'); self.assertTrue(r.derivative_plan(parent,[{'id':'sq'}],'intent',[p],'P',repo=self.repo,evaluation=True,allow_ungoverned_evaluation=True)['evaluation_only'])
 def test_runtime_change(self):
  c=dict(task='shot',scope='P',environment={'declared':'same'},parameters={},dependency_boundary='all',deterministic=True)
  with patch.object(r,'runtime_fingerprint',return_value={'runtime':'1'}): a=r.task_key(self.src,c)
  with patch.object(r,'runtime_fingerprint',return_value={'runtime':'2'}): b=r.task_key(self.src,c)
  self.assertNotEqual(a,b)
 def test_quarantine(self):
  cache=self.root/'cache'; key='a'*64; p=r.cache_put(cache,key,self.src,1); self.assertRaises(ValueError,r.quarantine,cache,key); (p/'outputs/engine.py').write_text('broken'); self.assertTrue(r.quarantine(cache,key).exists()); r.cache_put(cache,key,self.src,1)
 def test_telemetry(self):
  for e in (dict(action='reuse',elapsed_s=True),dict(action='reuse',bogus=1)): self.assertRaises(ValueError,r.telemetry,self.root/'log',e)
 def test_ledger_digest(self):
  p=self.reg(); self.decide(p); path=self.root/'ledger.json'; r.studio.write(path,self.ledger); sha=r.studio.digest(path); doc=r.load_ledger(path,sha,1); r.resolve(self.repo,p,'P',ledger=doc); self.decide(p,'revoke'); r.studio.write(path,self.ledger); self.assertRaises(ValueError,r.load_ledger,path,sha,1)
 def test_revoked_dependency_blocks_discovery(self):
  p=self.reg(); q=self.reg('Q',dependencies=[p]); self.decide(p); self.decide(q); self.decide(p,'revoke'); self.assertEqual(r.search(r.catalogue(self.repo,ledger=self.ledger),'','P'),[])
 def test_dedup_plan(self):
  meta=dict(title='t',harness='0.8',host='h',entrypoint='engine.py',intent='i',status='draft',qa={})
  a=r.studio.snapshot(self.repo,self.src,'P','v1',meta); (self.src/'engine.py').write_text('changed'); b=r.studio.snapshot(self.repo,self.src,'P','v2',{**meta,'parent_version':'v1'}); pa=r.studio.digest(a/'manifest.json'); pb=r.studio.digest(b/'manifest.json'); d=r.dedup_plan(a,b,pa,pb); self.assertEqual(len(d['matching_files']),2); self.assertEqual(len(d['new_files']),1); self.assertRaises(ValueError,r.dedup_plan,a,b,'0'*64,pb)
 def test_revocation_alias_rejected(self):
  p=self.reg(); self.decide(p,'revoke'); self.assertRaises(ValueError,r.resolve,self.repo,{**p,'alias':'x'},'P',ledger=self.ledger,evaluation=True)
 def test_forged_pin(self):
  p=self.reg(); self.decide(p); q={**p,'manifest_sha256':'0'*64}; self.assertRaises(ValueError,r.resolve,self.repo,q,'P',ledger=self.ledger)
if __name__=='__main__': unittest.main()
