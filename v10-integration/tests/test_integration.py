import json, sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import integration as i

class Integration(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
 def package(self, extra=None, manifest=None):
  f=self.root/'test.zip'
  with zipfile.ZipFile(f,'w') as z:
   z.writestr('SKILL.md','---\nname: test\n---\n'); z.writestr('manifest.json',json.dumps(manifest or {'version':'1','components':[{'entry':'SKILL.md'}]}))
   for n in extra or []: z.writestr(n,'data')
  return f
 def test_root_package(self): self.assertEqual(i.inspect_package(self.package(['a/b/c']))['maximum_path_components'],3)
 def test_nested_package(self):
  with self.assertRaises(ValueError): i.inspect_package(self.package(['a/b/c/d']))
 def test_traversal(self):
  with self.assertRaises(ValueError): i.inspect_package(self.package(['../x']))
 def test_case_collision(self):
  with self.assertRaises(ValueError): i.inspect_package(self.package(['skill.md']))
 def test_missing_entry(self):
  with self.assertRaises(ValueError): i.inspect_package(self.package(manifest={'version':'1','components':[{'entry':'absent'}]}))
 def test_limit(self):
  with self.assertRaises(ValueError): i.inspect_package(self.package(),1)
 def test_route_only_selected(self):
  plan=i.p.delivery({'project_id':'P','selections':['vertical-video']}); report={'schema':'creative-studio.capabilities/1','checks':{'procedural-video':{'state':'verified','evidence':'actual local clip'}}}; out=i.route_options(plan,report)['outputs']; self.assertEqual(len(out),1); self.assertEqual(out[0]['verified_paths'],[]); self.assertIn('procedural-video',out[0]['probe_before_use']); self.assertEqual(out[0]['id'],'vertical-video')
 def test_no_verified_path(self):
  plan=i.p.delivery({'project_id':'P','selections':['presentation']}); out=i.route_options(plan,{'schema':'creative-studio.capabilities/1','checks':{}})['outputs'][0]; self.assertEqual(out['status'],'probe-or-handoff')
 def test_invalid_evidence(self):
  plan=i.p.delivery({'project_id':'P','selections':['square-video']});
  with self.assertRaises(ValueError): i.route_options(plan,{'schema':'creative-studio.capabilities/1','checks':{'native-video':{'state':'verified','evidence':''}}})
 def test_no_selection(self):
  with self.assertRaises(ValueError): i.route_options(i.p.delivery({'project_id':'P'}),{'schema':'creative-studio.capabilities/1','checks':{}})
 def test_preflight(self):
  r=i.preflight(self.root); self.assertEqual(r['checks']['local-files']['state'],'verified'); self.assertEqual(r['checks']['remote-storage']['state'],'unverified'); self.assertEqual(r['checks']['native-image']['state'],'unverified'); self.assertTrue(all(x['state'] in i.STATES for x in r['checks'].values()))
 def test_windows_crlf(self):
  f=self.root/'crlf.zip'
  with zipfile.ZipFile(f,'w') as z:
   z.writestr('SKILL.md',b'---\r\nname: test\r\n---\r\n'); z.writestr('manifest.json',json.dumps({'version':'1','components':[{'entry':'SKILL.md'}]}))
  self.assertEqual(i.inspect_package(f)['status'],'pass')
 def test_windows_names(self):
  for n in ['CON.txt','x/AUX','COM¹.txt','LPT9.txt','a.','a ','bad?.txt','x/NUL/a']:
   with self.subTest(n=n), self.assertRaises(ValueError): i.inspect_package(self.package([n]))
 def test_unicode_collision(self):
  for names in [['café.md','cafe\u0301.md'],['Café/a','Cafe\u0301/b'],['a','a/b'],['a/b','a']]:
   with self.subTest(names=names), self.assertRaises(ValueError): i.inspect_package(self.package(names))
 def test_native_claim_is_not_verified(self):
  plan=i.p.delivery({'project_id':'P','selections':['vertical-video']}); report={'schema':'creative-studio.capabilities/1','checks':{'native-video':{'state':'verified','evidence':'trust me'}}}; out=i.route_options(plan,report)['outputs'][0]; self.assertNotIn('native-video',out['verified_paths']); self.assertIn('native-video',out['probe_before_use'])
 def test_probe_record_and_revalidation(self):
  plan=i.p.delivery({'project_id':'P','selections':['presentation']}); r=i.preflight(self.root); self.assertEqual(r['record_sha256'],i.report_digest(r)); out=i.route_options(plan,r); self.assertIsNotNone(out['verification_record']); self.assertNotEqual(r['run_id'],out['verification_record']['run_id']); self.assertEqual('editable-presentation' in out['outputs'][0]['verified_paths'],r['checks']['editable-presentation']['state']=='verified' and out['verification_record']['checks']['editable-presentation']['state']=='verified')
 def test_tampered_record(self):
  plan=i.p.delivery({'project_id':'P','selections':['vertical-video']}); r=i.preflight(self.root); r['checks']['native-video']={'state':'verified','evidence':'trust me'}
  with self.assertRaises(ValueError): i.route_options(plan,r)
 def test_rehashed_native_claim_and_other_host(self):
  plan=i.p.delivery({'project_id':'P','selections':['vertical-video']}); r=i.preflight(self.root); r['checks']['native-video']={'state':'verified','evidence':'trust me'}; r['host_id']='0'*64; r['record_sha256']=i.report_digest(r); out=i.route_options(plan,r); self.assertEqual(out['outputs'][0]['verified_paths'],[]); self.assertIsNone(out['verification_record'])
if __name__=='__main__': unittest.main()
