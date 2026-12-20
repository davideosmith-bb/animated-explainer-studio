import unittest, tempfile, sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'persistence'))
import studio
class TestPersistence(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.src=self.root/'source'; self.src.mkdir(); self.repo=self.root/'repo'
  for n,v in [('README.md','read'),('HANDOFF.md','handoff'),('render.py','print(1)'),('binary.bin','0123456789')]: (self.src/n).write_text(v)
  self.meta={'title':'test','harness':'RC3','host':'local','entrypoint':'render.py','intent':'test','status':'draft','qa':{}}
 def tearDown(self): self.tmp.cleanup()
 def snap(self,limit=0,version='v1',meta=None): return studio.snapshot(self.repo,self.src,'test',version,meta or self.meta,limit)
 def test_whole_restore(self):
  s=self.snap(); d=studio.restore(s,self.root/'restored'); self.assertEqual(studio.digest(d/'binary.bin'),studio.digest(self.src/'binary.bin'))
 def test_chunks_restore(self):
  s=self.snap(4); m=studio.verify(s); r=next(x for x in m['files'] if x['path']=='binary.bin'); self.assertEqual(len(r['parts']),3); self.assertEqual((studio.restore(s,self.root/'r')/'binary.bin').read_bytes(),b'0123456789')
 def test_corrupt_chunk(self):
  s=self.snap(4); p=next((s/'parts').rglob('*.part')); p.write_bytes(b'x'); self.assertRaises(ValueError,studio.verify,s)
 def test_no_overwrite(self):
  s=self.snap(); self.assertRaises(FileExistsError,self.snap); d=studio.restore(s,self.root/'r'); self.assertRaises(FileExistsError,studio.restore,s,d)
 def test_lineage_catalogue(self):
  s=self.snap(); original=studio.digest(s/'manifest.json'); (self.src/'render.py').write_text('print(2)'); self.snap(version='v2',meta={**self.meta,'parent_version':'v1'}); self.assertEqual(studio.digest(s/'manifest.json'),original); self.assertEqual(len(studio.catalogue(self.repo)['entries']),2)
 def test_invalid_parent(self): self.assertRaises(FileNotFoundError,self.snap,0,'v2',{**self.meta,'parent_version':'missing'})
 def test_path_escape(self): self.assertRaises(ValueError,studio.safe,self.root,'../outside')
 def test_missing_entrypoint(self): self.assertRaises(ValueError,self.snap,0,'v1',{**self.meta,'entrypoint':'missing.py'})
 def test_manifest_corruption(self):
  s=self.snap(); (s/'manifest.json').write_text('{}'); self.assertRaises(ValueError,studio.verify,s)
 def test_lock(self):
  studio.init(self.repo); (self.repo/'Projects/test/.write-lock').mkdir(parents=True); self.assertRaises(FileExistsError,self.snap)
if __name__=='__main__': unittest.main()
