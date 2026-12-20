#!/usr/bin/env python3
"""Run offline unit tests for the layout checker; no network or media dependencies."""
from pathlib import Path
import json,tempfile,unittest,copy,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_layout import check

class Layout(unittest.TestCase):
    def setUp(self):
        self.h={'type':'layout_header','width':1280,'height':720,'expected_frames':3,'required_visibility':[{'id':'title','start':0,'end':2}]}
        self.r=[{'frame':i,'elements':[{'id':'title','kind':'text','bounds':[100,100,400,150],'container':'panel','padding_px':10},{'id':'panel','kind':'container','bounds':[80,80,430,190]},{'id':'object','kind':'subject','bounds':[500,200,900,600]}]} for i in range(3)]
    def runlog(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.jsonl';p.write_text('\n'.join(json.dumps(x) for x in [self.h,*self.r]));return check(p)
    def failcode(self,code):
        r=self.runlog();self.assertEqual(r['status'],'FAIL');self.assertIn(code,[e['code'] for e in r['issues']])
    def test_pass(self): self.assertEqual(self.runlog()['status'],'PASS')
    def test_mid_frame_clip(self): self.r[1]['elements'][0]['bounds']=[100,100,1300,150];self.failcode('SAFE_BOUNDS')
    def test_overflow(self): self.r[0]['elements'][0]['bounds']=[100,100,420,190];self.failcode('CONTAINER_OVERFLOW')
    def test_clip_mask(self): self.r[0]['elements'][0]['clip']=[100,100,200,150];self.failcode('CLIP')
    def test_collision(self): self.r[1]['elements'][2]['bounds']=[300,100,900,600];self.failcode('OVERLAP')
    def test_missing_frame(self): self.r.pop(1);self.failcode('FRAME_COUNT')
    def test_missing_visible(self): self.r[1]['elements'].pop(0);self.failcode('REQUIRED_CONTENT_MISSING')
    def test_empty_schedule(self): self.h['required_visibility']=[];self.failcode('NO_VISIBILITY_SCHEDULE')
    def test_unprotected_text(self): self.r[1]['elements'][0]['protected']=False;self.failcode('UNPROTECTED_TEXT')
    def test_scoped_exception(self):
        self.r[1]['elements'][2]['bounds']=[300,100,900,600]
        self.h['allowed_overlaps']=[{'ids':['object','title'],'start':1,'end':1,'reason':'Synthetic test only'},{'ids':['object','panel'],'start':1,'end':1,'reason':'Synthetic test only'}]
        self.assertEqual(self.runlog()['status'],'PASS');self.r[2]['elements'][2]['bounds']=[300,100,900,600];self.failcode('OVERLAP')

if __name__=='__main__': unittest.main(verbosity=2)
