from explore import *
import unittest,copy
class Checks(unittest.TestCase):
    def setUp(self):
        folder=here/'portal'
        self.src=folder/'source.json'
        self.steps=folder/'states.json'
        self.rows=read(self.src.read_bytes())['scenes']
        self.items=read(self.steps.read_bytes())
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out=Path(self.tmp.name)/'out'
    def fail_step(self,**changes):
        self.items[0].update(changes)
        with self.assertRaises(ValueError):timeline(self.rows,self.items)
    def test_unknown(self):self.fail_step(scene='missing')
    def test_boolean(self):self.fail_step(at=True)
    def test_range(self):self.fail_step(at=4.5)
    def test_duplicate(self):self.fail_step(id='compare')
    def test_incomplete(self):self.fail_step(answer=' ')
    def test_extra(self):self.fail_step(extra='unexpected')
    def test_order(self):
        with self.assertRaises(ValueError):timeline(self.rows,self.items[::-1])
    def test_missing(self):
        with self.assertRaises(ValueError):timeline(self.rows,self.items[1:])
    def test_multiple(self):
        self.items.insert(0,dict(self.items[0],id='before',at=0))
        self.assertEqual(timeline(self.rows,self.items)[1]['start'],self.items[1]["at"]/2)
    def test_numbers(self):
        for value in ('NaN','1e500','{"x":0,"x":1}'):
            with self.assertRaises(ValueError):read(value)
    def test_existing(self):
        self.out.mkdir()
        with self.assertRaises(FileExistsError):build(self.src,self.steps,self.out)
    def test_interruption(self):
        steps=self.out.with_suffix('.json')
        steps.write_text('[]')
        with self.assertRaises(ValueError):build(self.src,steps,self.out)
        self.assertFalse(self.out.exists())
    def test_escaping(self):
        self.items[1]['answer']='</script><b>@label'
        steps=self.out.with_suffix('.json')
        steps.write_text(json.dumps(self.items))
        build(self.src,steps,self.out)
        page=(self.out/'index.html').read_text()
        self.assertNotIn('</script><b>',page)
        self.assertIn('&lt;/script&gt;&lt;b&gt;@label',page)
    def test_repeat(self):
        second=self.out.with_name('second')
        self.assertEqual(build(self.src,self.steps,self.out),build(self.src,self.steps,second))
    def test_reuse(self):
        build(self.src,self.steps,self.out)
        block=(self.out/'linear/index.html').read_text().split('<script>')[1].split('</script>')[0]
        self.assertIn(block,(self.out/'index.html').read_text())

    def test_unsupported_view(self):
        for name in ['../bad','',None,'host']:
            with self.assertRaises(ValueError):build(self.src,self.steps,self.out,view=name)
        self.assertFalse(self.out.exists())
    def test_view_isolation(self):
        from concurrent.futures import ThreadPoolExecutor
        def run_view(pair):
            i,mode=pair
            out=self.out/str(i)
            rec=build(self.src,self.steps,out,view=mode)
            return rec,(out/'index.html').read_bytes(),(out/'linear/index.html').read_bytes()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(run_view,enumerate(['article','steps']*4)))
        self.assertEqual(len({l for _,_,l in results}),1)
        self.assertEqual(len({r['player'] for r,_,_ in results}),2)
        for rec,body,_ in results:
            self.assertEqual(rec['output'],c.sha(body))
            self.assertEqual(b'<article>' in body,rec['view']=='article')
            self.assertEqual(rec['states'],c.sha(self.steps.read_bytes()))
    def test_article_text(self):
        page=self.out
        build(self.src,self.steps,page,'A < B & C',view='article')
        fallback=(page/'index.html').read_text().split('<script>')[0]
        self.assertIn('A &lt; B &amp; C',fallback)
        for s in self.items:
            for k in ('title','question','observation','answer'):self.assertIn(html.escape(s[k]),fallback)
    def test_article_failure(self):
        from unittest.mock import patch
        with patch('explore.render',side_effect=ValueError('Invalid article')),self.assertRaises(ValueError):
            build(self.src,self.steps,self.out,view='article')
        self.assertFalse(self.out.exists())
        build(self.src,self.steps,self.out,view='steps')

if __name__=='__main__':unittest.main()
