import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import copy,json,unittest
from portable_production import ROOT,validate,frame
class Portable(unittest.TestCase):
    def setUp(self): self.s=json.loads((ROOT/'examples/convergence-fixture.json').read_text())
    def test_valid(self): self.assertTrue(validate(self.s))
    def test_duplicate(self): self.s['outputs'].append(copy.deepcopy(self.s['outputs'][0])); self.assertRaises(ValueError,validate,self.s)
    def test_outside(self): self.s['outputs'][0]['compositions'][0]['elements'][0]['box']=[.9,.1,.4,.2]; self.assertRaises(ValueError,validate,self.s)
    def test_missing_beat(self): self.s['outputs'][0]['compositions'].pop(); self.assertRaises(ValueError,validate,self.s)
    def test_odd_video(self): self.s['outputs'][-1]['width']=961; self.assertRaises(ValueError,validate,self.s)
    def test_late_reveal(self): self.s['outputs'][-1]['compositions'][0]['elements'][0]['reveal']=4; self.assertRaises(ValueError,validate,self.s)
    def test_overflow(self): o=self.s['outputs'][0]; c=o['compositions'][0]; c['elements'][0]['box']=[.1,.1,.01,.01]; self.assertRaises(ValueError,frame,o,c)
    def test_reveal_changes_frame(self): o=self.s['outputs'][-1]; c=o['compositions'][1]; self.assertNotEqual(frame(o,c,0).tobytes(),frame(o,c,2).tobytes())
if __name__=='__main__': unittest.main(verbosity=2)
