import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import reuse as r
class Reuse(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); self.repo=self.root/'repo'; self.src=self.root/'src'; self.src.mkdir()
  for n in ['README.md','HANDOFF.md','engine.py']: (self.src/n).write_text('resource '+n)
  self.ledger={'schema':'creative-studio.approvals/1','sequence':1,'decisions':[]}
  self.meta=dict(category='engine',scope='shared',title='Camera',description='cinematic parallax engine',provenance='fixture',rights='test-only',entrypoint='engine.py',host='test',harness='0.8',status='approved',approved_by='synthetic test',approval_evidence='fixture',tags=['camera','motion'],dependencies=[])
 def reg(self,rid='Camera',ver='v1',**kw):
  meta={**self.meta,**kw}; approve=meta['status']=='approved'
  if approve:
   r.check_meta(meta); meta['status']='tested'
  p=r.register(self.repo,self.src,rid,ver,meta,ledger=self.ledger)
  if approve: self.ledger['decisions'].append(dict(pin=p,decision='approve',authorised_by='synthetic test',evidence='fixture'))
  return p
 def test_roundtrip(self):
  p=self.reg(); r.materialize(self.repo,p,'ProjectA',self.root/'out',ledger=self.ledger); self.assertEqual(r.inventory(self.src),r.inventory(self.root/'out'))
 def test_transport_compatible(self):
  p=self.reg(); path=r.location(self.repo,p); b=r.studio.bundle(path,self.root/'bundle',100); d=r.studio.unbundle(b,self.root/'restored',p['manifest_sha256']); self.assertEqual(r.studio.digest(d/'manifest.json'),p['manifest_sha256'])
 def test_version_immutable(self):
  self.reg(); self.assertRaises(FileExistsError,self.reg); self.reg(ver='v2')
 def test_approval_required(self): self.assertRaises(ValueError,self.reg,approved_by='')
 def test_draft_not_discovered(self):
  p=self.reg(status='draft'); self.assertEqual(r.search(r.catalogue(self.repo),'camera','ProjectA'),[]); self.assertRaises(ValueError,r.resolve,self.repo,p,'ProjectA',ledger=self.ledger)
 def test_search_scope(self):
  self.reg('Private',scope='ProjectA'); self.reg('Shared'); cat=r.catalogue(self.repo,'ProjectA',ledger=self.ledger); self.assertEqual(len(r.search(cat,'camera','ProjectA')),2); self.assertEqual(len(r.search(r.catalogue(self.repo,'ProjectB',ledger=self.ledger),'camera','ProjectB')),1)
 def test_scope_rejected(self):
  p=self.reg(scope='ProjectA'); self.assertRaises(ValueError,r.resolve,self.repo,p,'ProjectB',ledger=self.ledger)
 def test_dependency_scope(self):
  p=self.reg(scope='ProjectA'); self.assertRaises(ValueError,self.reg,'Another',dependencies=[p]); self.reg('Another',scope='ProjectA',dependencies=[p])
 def test_pin_mismatch(self):
  p=self.reg(); p['manifest_sha256']='0'*64; self.assertRaises(ValueError,r.resolve,self.repo,p,'ProjectA',ledger=self.ledger)
 def test_transitive_integrity(self):
  p=self.reg(); q=self.reg('Other',dependencies=[p]); (r.location(self.repo,p)/'payload/engine.py').write_text('corrupt'); self.assertRaises(ValueError,r.resolve,self.repo,q,'ProjectA',ledger=self.ledger); self.assertEqual(len(r.catalogue(self.repo)['rejected']),1)
 def test_brand(self):
  p=self.reg(); (self.src/'brand.json').write_text(json.dumps(dict(identity={'name':'Test'},usage_rules=['approved colors'],roles={'motion':p}))); q=self.reg('Brand',category='brand',entrypoint='brand.json',dependencies=[p]); r.resolve(self.repo,q,'ProjectA',ledger=self.ledger)
 def test_unpinned_brand_role(self):
  p=self.reg(); (self.src/'brand.json').write_text(json.dumps(dict(identity={},usage_rules=[],roles={'motion':p}))); self.assertRaises(ValueError,self.reg,'Brand',category='brand',entrypoint='brand.json')
 def test_recipe(self):
  (self.src/'recipe.json').write_text(json.dumps(dict(intent='Explain',instructions=['adapt'],output_profiles=[{'id':'square'}],roles={}))); self.reg('Recipe',category='recipe',entrypoint='recipe.json')
 def test_derivative_plan(self):
  p=self.reg(); snap=r.studio.snapshot(self.repo,self.src,'P','v1',dict(title='t',harness='0.8',host='h',entrypoint='engine.py',intent='i',status='draft',qa={})); d=r.derivative_plan(dict(project_id='P',version='v1',manifest_sha256=r.studio.digest(snap/'manifest.json')),[{'id':'square'}],'New audience',[p],'ProjectA',repo=self.repo,ledger=self.ledger); self.assertEqual(d['status'],'planned')
 def test_plan_duplicate(self): self.assertRaises(ValueError,r.derivative_plan,dict(project_id='P',version='v1',manifest_sha256='a'*64),[{'id':'x'},{'id':'x'}],'intent',[],'P')
 def contract(self): return dict(task='shot',scope='P',environment={'python':'3.11'},parameters={'size':1080},dependency_boundary='complete isolated shot',deterministic=True)
 def test_cache_hit(self):
  k=r.task_key(self.src,self.contract()); r.cache_put(self.root/'cache',k,self.src,4); hit=r.cache_get(self.root/'cache',k,self.root/'out'); self.assertTrue(hit['hit']); self.assertEqual(r.inventory(self.src),r.inventory(self.root/'out'))
 def test_input_invalidation(self):
  k=r.task_key(self.src,self.contract()); (self.src/'engine.py').write_text('new'); self.assertNotEqual(k,r.task_key(self.src,self.contract()))
 def test_environment_invalidation(self):
  c=self.contract(); k=r.task_key(self.src,c); c['environment']['python']='3.12'; self.assertNotEqual(k,r.task_key(self.src,c))
 def test_parameter_invalidation(self):
  c=self.contract(); k=r.task_key(self.src,c); c['parameters']['size']=270; self.assertNotEqual(k,r.task_key(self.src,c))
 def test_scope_invalidation(self):
  c=self.contract(); k=r.task_key(self.src,c); c['scope']='Other'; self.assertNotEqual(k,r.task_key(self.src,c))
 def test_nondeterministic(self):
  c=self.contract(); c['deterministic']=False; self.assertRaises(ValueError,r.task_key,self.src,c)
 def test_corrupt_cache(self):
  k=r.task_key(self.src,self.contract()); p=r.cache_put(self.root/'cache',k,self.src,4); (p/'outputs/engine.py').write_text('corrupt'); self.assertRaises(ValueError,r.cache_get,self.root/'cache',k,self.root/'out'); self.assertFalse((self.root/'out').exists())
 def test_cache_miss(self): self.assertFalse(r.cache_get(self.root/'cache','a'*64,self.root/'out')['hit'])
 def test_telemetry(self):
  p=self.root/'log'; r.telemetry(p,dict(action='reuse',elapsed_s=1,model_usage=None)); self.assertIsNone(json.loads(p.read_text())['model_usage'])
 def test_symlink(self):
  (self.src/'link').symlink_to(self.src/'engine.py'); self.assertRaises(ValueError,r.task_key,self.src,self.contract())
if __name__=='__main__': unittest.main()
