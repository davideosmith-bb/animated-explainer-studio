import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import unittest,json,copy,tempfile
from cinematic import tracks,draw_frame,compile_canonical,font_and_text
from portable_production import validate,ROOT
class Cinematic(unittest.TestCase):
 def setUp(self):
  self.s=json.loads((ROOT/'examples/rc2-canonical.json').read_text()); self.o=compile_canonical(self.s)['outputs'][0]; self.c=self.o['compositions'][0]
 def test_compile(self): self.assertTrue(validate(self.s)); self.assertEqual(len(compile_canonical(self.s)['outputs']),4)
 def test_shared_timing(self): self.assertEqual({tuple(c['seconds'] for c in o['compositions']) for o in compile_canonical(self.s)['outputs']},{(2,2)})
 def test_overrides(self): self.assertNotEqual(compile_canonical(self.s)['outputs'][0]['compositions'][0]['elements'][0]['box'],compile_canonical(self.s)['outputs'][1]['compositions'][0]['elements'][0]['box'])
 def test_reject_narrative_override(self): self.s['variants'][0]['overrides']['open']['elements']['title']['text']='different'; self.assertRaises(ValueError,compile_canonical,self.s)
 def test_easing(self): self.assertAlmostEqual(tracks([{'time':2,'x':1,'easing':'ease-in'}],1,{'x':0})['x'],.25)
 def test_camera(self): a=copy.deepcopy(self.c); a.pop('camera'); self.assertNotEqual(draw_frame(self.o,a,1, {})[0].tobytes(),draw_frame(self.o,self.c,1,{})[0].tobytes())
 def test_screen_text(self): a=copy.deepcopy(self.c); a.pop('camera'); f=lambda c:next(r['bounds'] for r in draw_frame(self.o,c,1,{})[1] if r['kind']=='text'); self.assertEqual(f(a),f(self.c))
 def test_fade_in(self): self.assertEqual(draw_frame(self.o,self.c,0,{})[1],[]); self.assertTrue(draw_frame(self.o,self.c,1.95,{})[1])
 def test_fade_out(self): c=self.o['compositions'][1]; self.assertTrue(draw_frame(self.o,c,0,{})[1]); self.assertEqual(draw_frame(self.o,c,2-1/self.o['fps'],{})[1],[])
 def test_keyframe_order(self): self.s['canonical'][0]['camera'].reverse(); self.assertRaises(ValueError,validate,self.s)
 def test_layout_records(self): self.assertTrue(all(len(r['bounds'])==4 for r in draw_frame(self.o,self.c,1,{})[1]))
 def test_rotation(self): a=copy.deepcopy(self.c); a['elements'][1]['keyframes']=[{'time':0,'rotation':45}]; self.assertNotEqual(draw_frame(self.o,a,1,{})[0].tobytes(),draw_frame(self.o,self.c,1,{})[0].tobytes())
if __name__=='__main__': unittest.main(verbosity=2)
