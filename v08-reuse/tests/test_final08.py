import sys, tempfile, unittest, json, subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import reuse as r

class Final08(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name); self.repo=self.root/'repo'; self.src=self.root/'src'; self.src.mkdir()
  for f in ('README.md','HANDOFF.md','engine.py'): (self.src/f).write_text(f)
  meta=dict(category='engine',scope='shared',title='Test',description='camera',provenance='fixture',rights='fixture',entrypoint='engine.py',host='test',harness='0.8',status='tested',tags=['camera'],dependencies=[])
  self.pin=r.register(self.repo,self.src,'Camera','v1',meta)
  self.parent_path=r.studio.snapshot(self.repo,self.src,'P','v1',dict(title='t',harness='0.8',host='h',entrypoint='engine.py',intent='i',status='draft',qa={}))
  self.parent=dict(project_id='P',version='v1',manifest_sha256=r.studio.digest(self.parent_path/'manifest.json'))
  self.ledger={'schema':'creative-studio.approvals/1','sequence':2,'decisions':[dict(pin=self.pin,decision='approve',authorised_by='synthetic approver',evidence='test only')]}
  self.ledger_path=self.root/'ledger.json'; self.plan_path=self.root/'plan.json'
 def save_ledger(self):
  r.studio.write(self.ledger_path,self.ledger); return r.studio.digest(self.ledger_path)
 def plan(self,**kw):
  return r.derivative_plan(self.parent,[{'id':'portrait'}],'new audience',[self.pin],'P',repo=self.repo,**kw)
 def test_rollback(self):
  digest=self.save_ledger(); self.assertEqual(r.load_ledger(self.ledger_path,digest,2)['sequence'],2)
  with self.assertRaisesRegex(ValueError,'rollback'): r.load_ledger(self.ledger_path,digest,3)
 def test_missing_or_invalid_sequence(self):
  for n in (None,True,-1,1.5):
   self.ledger['sequence']=n; digest=self.save_ledger()
   with self.assertRaises(ValueError): r.load_ledger(self.ledger_path,digest,0)
 def test_minimum_required(self):
  digest=self.save_ledger()
  for n in (None,True,-1):
   with self.assertRaises(ValueError): r.load_ledger(self.ledger_path,digest,n)
 def test_no_ledger_evaluation_requires_ack(self):
  with self.assertRaisesRegex(ValueError,'acknowledgement'): r.materialize(self.repo,self.pin,'P',self.root/'out',evaluation=True)
  r.materialize(self.repo,self.pin,'P',self.root/'out',evaluation=True,allow_ungoverned_evaluation=True)
 def test_revoke_overrides_ack(self):
  self.ledger['decisions'].append(dict(pin=self.pin,decision='revoke',authorised_by='synthetic approver',evidence='fixture'))
  with self.assertRaises(ValueError): r.materialize(self.repo,self.pin,'P',self.root/'out',ledger=self.ledger,evaluation=True,allow_ungoverned_evaluation=True)
 def test_plan_missing_parent(self):
  self.parent['version']='absent'
  with self.assertRaisesRegex(ValueError,'parent snapshot missing'): self.plan(ledger=self.ledger)
 def test_plan_wrong_parent_hash(self):
  self.parent['manifest_sha256']='0'*64
  with self.assertRaisesRegex(ValueError,'parent identity mismatch'): self.plan(ledger=self.ledger)
 def test_plan_reverify_and_revocation(self):
  r.studio.write(self.plan_path,self.plan(ledger=self.ledger)); digest=r.studio.digest(self.plan_path)
  self.assertTrue(r.plan_verify(self.plan_path,self.repo,digest,ledger=self.ledger)['verified'])
  self.ledger['decisions'].append(dict(pin=self.pin,decision='revoke',authorised_by='synthetic approver',evidence='fixture'))
  with self.assertRaises(ValueError): r.plan_verify(self.plan_path,self.repo,digest,ledger=self.ledger)
 def test_plan_substitution(self):
  d=self.plan(ledger=self.ledger); r.studio.write(self.plan_path,d); digest=r.studio.digest(self.plan_path)
  d['intent']='substituted'; r.studio.write(self.plan_path,d)
  with self.assertRaisesRegex(ValueError,'Plan identity mismatch'): r.plan_verify(self.plan_path,self.repo,digest,ledger=self.ledger)
 def test_plan_corrupt_parent(self):
  r.studio.write(self.plan_path,self.plan(ledger=self.ledger)); digest=r.studio.digest(self.plan_path)
  (self.parent_path/'payload/engine.py').write_text('bad')
  with self.assertRaises(ValueError): r.plan_verify(self.plan_path,self.repo,digest,ledger=self.ledger)
 def test_evaluation_plan_reverify_requires_ack(self):
  with self.assertRaises(ValueError): self.plan(evaluation=True)
  r.studio.write(self.plan_path,self.plan(evaluation=True,allow_ungoverned_evaluation=True)); digest=r.studio.digest(self.plan_path)
  with self.assertRaises(ValueError): r.plan_verify(self.plan_path,self.repo,digest)
  self.assertTrue(r.plan_verify(self.plan_path,self.repo,digest,allow_ungoverned_evaluation=True)['evaluation_only'])
 def test_cli_minimum_sequence_and_plan_verify(self):
  digest=self.save_ledger(); r.studio.write(self.plan_path,self.plan(ledger=self.ledger)); pd=r.studio.digest(self.plan_path)
  args=[sys.executable,str(Path(r.__file__)),'plan-verify',str(self.repo),str(self.plan_path),pd,'--ledger',str(self.ledger_path),'--ledger-sha256',digest]
  self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
  self.assertNotEqual(subprocess.run(args+['--minimum-ledger-sequence','3'],capture_output=True).returncode,0)
  result=subprocess.run(args+['--minimum-ledger-sequence','2'],capture_output=True,check=True); self.assertTrue(json.loads(result.stdout)['verified'])
if __name__=='__main__': unittest.main()
