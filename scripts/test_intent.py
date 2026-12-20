import unittest, json, copy
from pathlib import Path
from validate_intent import validate
class Intent(unittest.TestCase):
    def setUp(self): self.d=json.loads((Path(__file__).resolve().parent.parent/'examples/rc3-adaptive-intent.json').read_text())
    def test_different_shot_counts(self): self.assertTrue(validate(self.d)); self.assertNotEqual(len(self.d['outputs'][0]['shots']),len(self.d['outputs'][1]['shots']))
    def test_extension(self): self.d['outputs'][0]['shots'][0]['custom_camera']={'spline':[1,2]}; self.assertTrue(validate(self.d))
    def test_unknown_beat(self): self.d['outputs'][0]['shots'][0]['beats'].append('unknown'); self.assertRaises(ValueError,validate,self.d)
    def test_missing_beat(self): self.d['outputs'][1]['shots'].pop(); self.assertRaises(ValueError,validate,self.d)
    def test_reordered(self): self.d['outputs'][1]['shots'].reverse(); self.assertRaises(ValueError,validate,self.d)
    def test_duplicate(self): self.d['outputs'].append(copy.deepcopy(self.d['outputs'][0])); self.assertRaises(ValueError,validate,self.d)
if __name__=='__main__': unittest.main(verbosity=2)
