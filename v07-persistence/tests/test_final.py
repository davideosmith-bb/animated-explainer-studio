import tempfile, unittest, sys, subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'persistence'))
import studio
class Final(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.r=Path(self.tmp.name); self.src=self.r/'src'; self.src.mkdir(); self.repo=self.r/'repo'
  for n in ('README.md','HANDOFF.md','render.py'): (self.src/n).write_text('original')
  self.meta=dict(title='t',harness='rc3',host='test',entrypoint='render.py',intent='t',status='draft',qa={})
  self.s=studio.snapshot(self.repo,self.src,'P','v1',self.meta); self.sha=studio.digest(self.s/'manifest.json')
 def test_expected_valid(self):
  b=studio.bundle(self.s,self.r/'bundle',100); d=studio.unbundle(b,self.r/'out',self.sha); self.assertEqual(studio.digest(d/'manifest.json'),self.sha)
 def test_substitution(self):
  (self.src/'render.py').write_text('substituted'); other=studio.snapshot(self.r/'other',self.src,'P','v1',self.meta); b=studio.bundle(other,self.r/'bundle'); self.assertRaises(ValueError,studio.unbundle,b,self.r/'out',self.sha); self.assertFalse((self.r/'out').exists())
 def test_invalid_expected_hash(self):
  b=studio.bundle(self.s,self.r/'bundle'); self.assertRaises(ValueError,studio.unbundle,b,self.r/'out','bad')
 def test_cli_requires_hash(self):
  b=studio.bundle(self.s,self.r/'bundle'); p=subprocess.run([sys.executable,studio.__file__,'unbundle',str(b),str(self.r/'out')],capture_output=True); self.assertNotEqual(p.returncode,0); self.assertFalse((self.r/'out').exists())
 def test_catalogue_mode(self):
  studio.snapshot(self.repo,self.src,'P','v2',{**self.meta,'parent_version':'v1'}); m=studio.catalogue(self.repo)['entries']; self.assertIsNone(m[0]['parent_verification']); self.assertEqual(m[1]['parent_verification'],'full-local')
