import unittest,tempfile,json
from pathlib import Path
from build import build,ART
class Scene(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
  self.out=Path(t.name)/'scene.html';self.opt=self.out.with_suffix('.json')
 def render(self,**kw):
  build('island',self.out,**kw);return self.out.read_text(encoding='utf8')
 def test_designs(self):
  for n in ART:
   f=self.out.with_name(n+'.html');build(n,f);self.assertNotIn('@@',f.read_text(encoding='utf8'))
 def test_no_overwrite(self):
  old=self.render()
  with self.assertRaises(FileExistsError):self.render()
  self.assertEqual(old,self.out.read_text(encoding='utf8'))
 def test_unknown(self):
  with self.assertRaises(ValueError):build('../island',self.out)
 def test_name(self):self.assertIn('data-sender="A &amp; B"',self.render(from_name='A & B'))
 def test_invalid(self):
  for n in ['x'*29,'<script>','A\nB','A\u202eB']:
   with self.assertRaises(ValueError):self.render(from_name=n)
 def test_duration(self):
  for v in [0,True,99999]:
   self.opt.write_text(json.dumps({'duration':v}))
   with self.assertRaises(ValueError):self.render(override=self.opt)
 def test_no_scripts_in_copy(self):
  self.opt.write_text(json.dumps({'message':'</script><img src=x>'}))
  s=self.render(override=self.opt);self.assertNotIn('</script><img',s);self.assertEqual(1,s.count('</script>'))
 def test_extra(self):
  self.opt.write_text('{"script":"x"}')
  with self.assertRaises(ValueError):self.render(override=self.opt)
 def test_self_contained(self):
  s=self.render();self.assertNotIn('src=',s);self.assertNotIn('fetch(',s);self.assertIn('Happy New Year!',s)
if __name__=='__main__':unittest.main()
