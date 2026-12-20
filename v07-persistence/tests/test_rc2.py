import tempfile, unittest, sys, shutil
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'persistence'))
import studio
class RC2(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.src=self.root/'src'; self.src.mkdir(); self.repo=self.root/'repo'
  for n in ('README.md','HANDOFF.md','render.py'): (self.src/n).write_text('test')
  (self.src/'data').write_bytes(bytes(range(256))*100)
  self.meta=dict(title='t',harness='rc3',host='test',entrypoint='render.py',intent='t',status='draft',qa={})
 def tearDown(self): self.tmp.cleanup()
 def snap(self): return studio.snapshot(self.repo,self.src,'P','v1',self.meta)
 def test_bundle_whole(self):
  s=self.snap(); b=studio.bundle(s,self.root/'bundle'); d=studio.unbundle(b,self.root/'restored'); self.assertEqual(studio.digest(s/'manifest.json'),studio.digest(d/'manifest.json'))
 def test_bundle_parts(self):
  s=self.snap(); b=studio.bundle(s,self.root/'bundle',100); self.assertGreater(len(studio.read(b/'TRANSPORT.json')['parts']),1); d=studio.unbundle(b,self.root/'restored'); self.assertEqual(studio.verify(d),studio.verify(s))
 def test_corrupt_transport(self):
  b=studio.bundle(self.snap(),self.root/'bundle',100); (b/'000001.part').write_bytes(b'bad'); self.assertRaises(ValueError,studio.unbundle,b,self.root/'restored'); self.assertFalse((self.root/'restored').exists())
 def test_parent_receipt(self):
  s=self.snap(); receipt=self.root/'receipt'; receipt.mkdir(); sha=studio.digest(s/'manifest.json')
  for n in ('manifest.json','COMMITTED.json'): shutil.copy(s/n,receipt/n)
  m={**self.meta,'parent_version':'v1','parent_manifest_sha256':sha}; d=studio.snapshot(self.root/'other',self.src,'P','v2',m,parent_receipt=receipt); self.assertEqual(studio.verify(d)['metadata']['parent_verification'],'manifest-only')
  self.assertRaises(ValueError,studio.snapshot,self.root/'other',self.src,'P','v3',{**m,'parent_manifest_sha256':'0'*64},0,receipt)
 def test_lock_cleanup(self):
  with patch.object(studio.tempfile,'mkdtemp',side_effect=OSError('test')): self.assertRaises(OSError,self.snap)
  self.assertFalse((self.repo/'Projects/P/.write-lock').exists()); self.snap()
 def test_extra_parts(self):
  s=self.snap(); (s/'parts').mkdir(); (s/'parts/extra').write_text('x'); self.assertRaises(ValueError,studio.verify,s)
