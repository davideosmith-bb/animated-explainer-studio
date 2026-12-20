import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import copy,json,tempfile,unittest
from pathlib import Path
from portable_production import ROOT,validate,frame,asset_path,render
class Release(unittest.TestCase):
    def setUp(self):
        self.s=json.loads((ROOT/'examples/asset-backed-fixture.json').read_text()); self.o=self.s['outputs'][-1]; self.c=self.o['compositions'][-1]; self.assets={'evidence':ROOT/'examples/assets/evidence.png'}
    def test_valid(self): self.assertTrue(validate(self.s))
    def test_static(self): self.s['storytelling_mode']='static'; self.assertTrue(validate(self.s))
    def test_unknown_asset(self): self.s['assets']=[]; self.assertRaises(ValueError,validate,self.s)
    def test_duplicate_asset(self): self.s['assets']*=2; self.assertRaises(ValueError,validate,self.s)
    def test_unbound_asset(self): del self.s['assets'][0]['path']; self.assertRaises(ValueError,validate,self.s)
    def test_traversal(self): self.assertRaises(ValueError,asset_path,ROOT,'../outside')
    def test_absolute(self): self.assertRaises(ValueError,asset_path,ROOT,'/etc/passwd')
    def test_missing(self): self.assertRaises(ValueError,asset_path,ROOT,'missing.png')
    def test_motion_bounds(self): self.c['elements'][-1]['motion']['duration']=5; self.assertRaises(ValueError,validate,self.s)
    def test_motion_frames(self): self.assertNotEqual(frame(self.o,self.c,1, self.assets).tobytes(),frame(self.o,self.c,2,self.assets).tobytes())
    def test_static_final(self): self.assertEqual(frame(self.o,self.c,assets=self.assets).size,(self.o['width'],self.o['height']))
    def test_output_collision(self):
        with tempfile.TemporaryDirectory() as d:
            o=self.s['outputs'][0]; (Path(d)/f"{o['id']}-{o['compositions'][0]['beat']}.png").touch(); self.assertRaises(ValueError,render,self.s,Path(d),ROOT/'examples')
if __name__=='__main__': unittest.main(verbosity=2)
