"""Direct invocation with python -BS v15-data/test_data.py. No browser or network."""
from contextlib import redirect_stdout
from io import StringIO
import json
import subprocess
import sys
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import campus as c


def read(name):
    return (c.here/name).read_bytes()


def example(name):
    return c.derive(c.parse(read(name),Path(name).suffix))


def rows(*pairs):
    return [dict(month='2024-02',room=chr(65+i),used=u,available=n)
            for i,(u,n) in enumerate(pairs)]


class DataTests(unittest.TestCase):
    def test_hours_label(self):
        c.build(self.src,self.out,article=True)
        states=json.loads((self.out/'states.json').read_text())
        self.assertEqual(states[1]['title'],'Total hours used')

    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.out=self.root/'next'
        self.src=c.here/'autumn.json'
        self.old=c.here/'spring.csv'
        self.first=c.here/'winter.csv'

    def publish_private(self,**options):
        with redirect_stdout(StringIO()):
            c.build(self.src,self.out,**options)
        return json.loads((self.out/'record.json').read_text())

    def test_web_only_and_history(self):
        with patch.object(c.subprocess,'Popen',side_effect=AssertionError('Unexpected renderer')):
            record=self.publish_private(old=self.old,earlier=self.first)
        self.assertEqual(record['formats'],['web'])
        self.assertEqual(record['version'],c.VERSION)
        self.assertEqual(len(record['flags']),10)
        self.assertIn('North Hall share reversed',' '.join(record['flags']))
        self.assertEqual((self.out/'snapshot.json').read_bytes(),self.src.read_bytes())
        self.assertEqual((self.out/'earlier.csv').read_bytes(),self.first.read_bytes())
        self.assertEqual((self.out/'previous.csv').read_bytes(),self.old.read_bytes())
        for name,h in record['sha256'].items():
            self.assertEqual(c.component.sha((self.out/name).read_bytes()),h)
        html=(self.out/'delivery/index.html').read_text(encoding='utf8').split('<script>')[0]
        for phrase in ['Studio A (90.0%)','West Lab (114 h)','Fictional data for 2026-10']:
            self.assertIn(phrase,html)
        self.assertNotIn('North Hall (90.0%)',html)
        with self.assertRaises(FileExistsError):
            self.publish_private()

    def test_mapping_and_provenance(self):
        self.src=self.root/'renamed.csv'
        self.src.write_text('Space,available,Occupied,month\nLab,10,9,2026-06\nHall,40,34,2026-06\n')
        record=self.publish_private(columns=['room=Space','used=Occupied'],source='Test Office',as_of='2026-07-02')
        self.assertEqual(record['columns']['room'],'Space')
        self.assertEqual(record['provenance']['as_of'],'2026-07-02')
        self.assertIn('Test Office as of 2026-07-02',(self.out/'delivery/index.html').read_text(encoding='utf8'))
        self.assertEqual(c.parse(read('autumn.json').replace(b'"used"',b'"Hours"'),'.json',['used=Hours'])[0]['used'],28)

    def test_mapping_refusals(self):
        for columns in [['bad=x'],['used=room'],['room=a','room=b'],['used='],['used=Time']]:
            with self.subTest(columns=columns),self.assertRaises(ValueError):
                self.publish_private(columns=columns)
        with self.assertRaises(ValueError):
            c.parse(b'month,room,used,available,room\n', '.csv')
        self.assertFalse(self.out.exists())

    def test_provenance_refusals(self):
        for name,day in [('Test',None),(None,'2025-01-01'),('A','2026-02-29'),('<script>','2026-04-01')]:
            with self.subTest(name=name,day=day),self.assertRaises(ValueError):
                self.publish_private(source=name,as_of=day)
        self.assertFalse(self.out.exists())

    def test_snapshot_limits(self):
        for raw in [b'[]',b'{}',b'null',b'[{"x":1,"x":2}]',b'[NaN]',b'[{},{}]',b'[1,2,3,4,5,6,7]']:
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                c.parse(raw,'.json')
        for field,val in [('used',x) for x in [True,1.5,'2',None,-1,12]]+[
                ('available',0),('available',697),('room','a'),('room','<svg>'),
                ('month','2024-13'),('month','2024-03')]:
            data=rows((1,696),(2,10))
            data[1][field]=val
            with self.subTest(field=field,value=val),self.assertRaises(ValueError):
                c.parse(json.dumps(data).encode(),'.json')

    def test_ties_zero_precision(self):
        a=c.derive(rows((10,100),(10,100),(9,100)))
        b=c.derive(rows((11,100),(12,100),(12,100)))
        self.assertIn('Replace earlier leader claims.',c.review(a,b))
        self.assertIn('Hours tie membership changed',c.review(a,b))
        self.assertIn('B and C tied',b['claims'][0])
        self.assertIn('zero',c.derive(rows((0,10),(0,21)))['claims'][1])
        self.assertEqual(c.derive(rows((1,695),(1,696)))['precision'],4)

    def test_rank_cross_products(self):
        rng=Random(1502)
        for _ in range(300):
            data=rows(*[(rng.randint(0,n),n) for n in
                        [rng.randint(1,696) for _ in range(rng.randint(2,6))]])
            initial=json.dumps(data)
            result=c.derive(data)
            self.assertEqual(json.dumps(data),initial)
            expected=sorted(r['room'] for r in data if all(
                r['used']*s['available']>=s['used']*r['available'] for s in data))
            self.assertEqual(result['leaderRooms'][0],expected)
            rng.shuffle(data)
            self.assertEqual(result,c.derive(data))

    def test_trend_coverage(self):
        a,b,d=map(example,['winter.csv','spring.csv','autumn.json'])
        self.assertIn('out of sequence',c.reversals(b,a,d)[0])
        flags=' '.join(c.reversals(a,b,d))
        self.assertIn('Garden Room lacks',flags)
        self.assertIn('West Lab capacity changed',flags)
        self.assertEqual((b['axis'],d['axis']),(100,120))
        with self.assertRaises(ValueError):
            self.publish_private(earlier=self.first)

    def test_missing_capability(self):
        with patch.object(c.shutil,'which',return_value=None),self.assertRaisesRegex(ValueError,'Node'):
            self.publish_private(svg=True)
        self.assertFalse(self.out.exists())
        self.publish_private()

    def test_recovery(self):
        self.src=self.root/'local.csv'
        with self.assertRaises(FileNotFoundError):
            self.publish_private()
        self.src.write_bytes(read('spring.csv'))
        original=c.component.run
        def change(*args,**kwargs):
            original(*args,**kwargs)
            self.src.write_bytes(read('winter.csv'))
        with patch.object(c.component,'run',change),self.assertRaisesRegex(ValueError,'Snapshot changed'):
            self.publish_private()
        with patch.object(c.component,'run',side_effect=InterruptedError),self.assertRaises(InterruptedError):
            self.publish_private()
        self.assertEqual(list(self.root.iterdir()),[self.src])
        self.publish_private()


    def test_article_replacement(self):
        record=self.publish_private(article=True,old=self.old,earlier=self.first)
        states=json.loads((self.out/'states.json').read_text())
        self.assertIn('article',record['formats'])
        self.assertIn('Studio A',states[0]['observation'])
        self.assertIn('West Lab',states[1]['observation'])
        self.assertIn('72 of 80',states[0]['answer'])
        self.assertIn('114 of 150',states[1]['answer'])
        self.assertEqual(record['sha256']['article.html'],c.component.sha((self.out/'article.html').read_bytes()))
    def test_article_tie(self):
        self.src=self.root/'tie.json'
        self.src.write_text(json.dumps(rows((2,4),(1,2))))
        self.publish_private(article=True)
        a,b=json.loads((self.out/'states.json').read_text())
        self.assertIn('A and B tied',a['observation'])
        self.assertNotIn('tied',b['observation'])
    def test_article_zero(self):
        self.src=self.root/'zero.json'
        self.src.write_text(json.dumps(rows((0,4),(0,2))))
        self.publish_private(article=True)
        self.assertIn('No recorded use',(self.out/'article.html').read_text())
    def test_article_opt_in(self):
        self.publish_private()
        self.assertFalse((self.out/'article.html').exists())
    def test_article_retry(self):
        with patch.object(c,'write_article',side_effect=InterruptedError),self.assertRaises(InterruptedError):self.publish_private(article=True)
        self.assertFalse(self.out.exists())
        self.publish_private(article=True)

    def run_cli(self,*args):
        return subprocess.run([sys.executable,'-BS',str(c.here/'campus.py'),
                               str(self.src),str(self.out),*args],
                              text=True,capture_output=True,timeout=30)

    def test_cli_article_location(self):
        result=self.run_cli('--article')
        self.assertEqual(result.returncode,0,result.stderr)
        article=self.out/'article.html'
        self.assertTrue(article.is_file())
        self.assertIn('Open article '+str(article.resolve()),result.stdout.splitlines())

    def test_cli_default_no_article_location(self):
        result=self.run_cli()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn('article.html',result.stdout)
        self.assertTrue((self.out/'delivery/index.html').is_file())

    def test_cli_error_no_article_location(self):
        self.out.mkdir()
        result=self.run_cli('--article')
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Build stopped',result.stderr)
        self.assertNotIn('article.html',result.stdout+result.stderr)
        self.assertFalse((self.out/'article.html').exists())

if __name__=='__main__':
    unittest.main(verbosity=2)
