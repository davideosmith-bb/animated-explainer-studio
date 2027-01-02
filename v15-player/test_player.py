import unittest,tempfile
from pathlib import Path
from player import validate,build
class Player(unittest.TestCase):
 def setUp(self):
    self.item=dict(label='A',x=12,y=87,at=1,detail='Observation',url='https://example.com',source='Author')
    self.data=[dict(title='First',start=0,items=[self.item]),dict(title='Second',start=3,items=[])]
 def test_valid(self):validate(self.data)
 def test_start(self):
    for v in [-1,True,0,float('nan')]:
        self.data[1]['start']=v
        self.assertRaises(ValueError,validate,self.data)
 def test_limits(self):
    for k,v in [('x',101),('at',3),('until',.3),('url','javascript:x'),('source','')]:
        self.setUp();self.item[k]=v
        self.assertRaises(ValueError,validate,self.data)
 def test_safe(self):
    import json
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'t.mp4';f.write_bytes(b'test')
        c=f.with_suffix('.json');o=f.with_suffix('.html')
        self.item['detail']='</script><img src=x>';c.write_text(json.dumps(self.data))
        build(f,c,o,'Movie');self.assertNotIn('</script><img',o.read_text())
        self.assertRaises(FileExistsError,build,f,c,o,'Movie')

class Linked(unittest.TestCase):
 def setUp(self):
    Player.setUp(self)
    self.c=self.data[0];self.c['explore']=dict(title='Title',invite='Explore',keys=['house'])
    self.scene=Path(__file__).with_name('relief.html')
 def test_embed(self):
    from player import scene_parts
    shell,js=scene_parts(self.data,self.scene)
    self.assertIn('relief-house',shell);self.assertIn('mountExploration',js)
 def test_mapping(self):
    from player import scene_parts
    for keys in ([],['house','house'],[' bad']):
        self.c['explore']['keys']=keys
        self.assertRaises(ValueError,scene_parts,self.data,self.scene)
 def test_missing(self):
    from player import scene_parts
    self.assertRaises(ValueError,scene_parts,self.data,None)
    self.assertRaises(FileNotFoundError,scene_parts,self.data,self.scene.with_suffix('.absent'))
 def test_missing_drawing_api(self):
    from player import scene_parts
    self.assertRaises(ValueError,scene_parts,self.data,self.scene.with_name('README.md'))
 def test_old_chapter(self):
    from player import scene_parts
    del self.c['explore']
    self.assertEqual(scene_parts(self.data,None),('',''))
if __name__=='__main__':unittest.main()
