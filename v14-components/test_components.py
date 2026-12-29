from pathlib import Path
from unittest import TestCase,main
import json,tempfile
from component import select,native,subset,run
here=Path(__file__).resolve().parent
examples=here.parent/'examples'

class Tests(TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out=Path(self.tmp.name)/'new'
        self.src=here/'example/source.json'
        self.data=json.loads(self.src.read_text())
        self.tmpl=(here/'example/template.html').read_text()
    def test_transcript_question(self):
        self.data['scenes'][0]['title']='How much?'
        self.assertIn('How much? ',native(self.data,self.tmpl,None,here,{}))
    def test_invalid_rows(self):
        for field in ('scenes','assets'):
            for v in (None, [1], [{}], 'abc'):
                with self.assertRaises(ValueError):
                    native(dict(self.data,**{field:v}),self.tmpl,None,here,{})
    def test_empty_transcript(self):
        self.data['scenes'][0]['fallback']=' '
        with self.assertRaises(ValueError):
            native(self.data,self.tmpl,None,here,{})
    def test_selection(self):
        rows=[{'id':i} for i in 'abcd']
        self.assertEqual(select(rows,['b','d']),rows[1::2])
    def test_reject_bad(self):
        for ids in ([],['x'],['c','a'],['a','a']):
            with self.assertRaises(ValueError):
                select([{'id':i} for i in 'abc'],ids)
    def test_template_safety(self):
        self.data['scenes'][0]['description']='</script><img>'
        markup=native(self.data,self.tmpl,None,here,{})
        self.assertNotIn('</script><img>',markup)
    def test_missing_asset(self):
        self.data['scenes'][0]['asset_ids']=['a']
        self.data['assets']=[dict(id='a',path='missing.png')]
        with self.assertRaises(ValueError):
            native(self.data,self.tmpl,None,here,{})
    def test_asset_reuse(self):
        self.data['scenes'][0]['asset_ids']=['a']
        self.data['assets']=[dict(id='a',path='assets/evidence.png')]
        hashes={}
        self.assertIn('data:image/png;base64,',native(self.data,self.tmpl,None,examples,hashes))
        self.assertIn('assets/evidence.png',hashes)
    def test_unselected_asset(self):
        self.data['assets']=[dict(id='b',path='private.png')]
        self.assertNotIn('private.png',native(self.data,self.tmpl,None,here,{}))
    def test_bad_duration(self):
        self.data['scenes'][0]['duration']=float('nan')
        with self.assertRaises(ValueError):
            native(self.data,self.tmpl,None,here,{})
    def test_legacy_cue(self):
        s=json.loads((examples/'rc2-canonical.json').read_text())
        sub=subset(s,['close'],'landscape')
        self.assertEqual(sub['cues'][0]['time'],0)
        self.assertEqual(len(s['beats']),2)
    def test_audio(self):
        with self.assertRaises(ValueError):
            subset(json.loads((examples/'rc2-canonical-audio.json').read_text()),['close'],'landscape')
    def test_legacy_asset(self):
        self.assertEqual(subset(json.loads((examples/'asset-backed-fixture.json').read_text()),['trace'],'deck')['assets'][0]['id'],'evidence')
    def test_unsupported(self):
        with self.assertRaises(ValueError):
            run(self.src,self.out,formats=['webm'])
    def test_no_overwrite(self):
        run(self.src,self.out)
        with self.assertRaises(FileExistsError):
            run(self.src,self.out)
    def test_failure_retry(self):
        from unittest.mock import patch
        with patch('component.capture',side_effect=RuntimeError('injected failure')):
            with self.assertRaises(RuntimeError):
                run(self.src,self.out,formats=['mp4'])
        self.assertFalse(self.out.exists())
        run(self.src,self.out)
        self.assertTrue((self.out/'index.html').exists())

    def test_revised_source(self):
        first=run(self.src,self.out)
        root=self.out.parent
        (root/'template.html').write_text(self.tmpl)
        self.data['scenes'][0]['rider']=4
        (root/'source.json').write_text(json.dumps(self.data))
        second=run(root/'source.json',root/'next')
        self.assertNotEqual(first['artifacts']['index.html'],second['artifacts']['index.html'])
        self.assertEqual(first['source']['template.html'],second['source']['template.html'])
    def test_mixed_revision(self):
        from unittest.mock import patch
        root=self.out.parent
        (root/'template.html').write_text(self.tmpl)
        src=root/'source.json'
        src.write_text(json.dumps(self.data))
        with patch('component.capture',side_effect=lambda *args:src.write_text('{}')):
            with self.assertRaisesRegex(ValueError,'changed'):
                run(src,self.out,formats=['poster'])
        self.assertFalse(self.out.exists())
    def test_relative_asset(self):
        from component import checked_asset
        for path in ('../test','C:/thing.png','a//b','/a.png'):
            with self.assertRaises(ValueError):
                checked_asset(here,path)
    def test_no_silent_loss(self):
        self.data['audio']=['speech.wav']
        with self.assertRaisesRegex(ValueError,'silent'):
            native(self.data,self.tmpl,None,here,{})
    def test_validate_fallback(self):
        self.data['scenes'][0]['description']=''
        with self.assertRaisesRegex(ValueError,'description'):
            native(self.data,self.tmpl,None,here,{})
    def test_portable_copy(self):
        run(examples/'asset-backed-fixture.json',self.out,['trace'],['subset'],'deck')
        self.assertEqual((examples/'assets/evidence.png').read_bytes(), (self.out/'assets/evidence.png').read_bytes())

    def test_no_script_split(self):
        for value,amount in [(0,'5.00'),(5,'0.00'),(4.25,'0.75')]:
            self.data['scenes'][0]['rider']=value
            page=native(self.data,self.tmpl,None,here,{})
            self.assertIn('Public fund $'+amount+'.',page.split('<script>')[0])
    def test_invalid_split(self):
        for value in (True,-1,5.1,0.001,'two'):
            self.data['scenes'][0]['rider']=value
            with self.assertRaises(ValueError):
                native(self.data,self.tmpl,None,here,{})
    def test_ambiguous_json(self):
        p=self.out.parent/'source.json'
        for raw in ('{"a":1,"a":2}','{"a":NaN}','{"a":1e999}'):
            p.write_text(raw)
            with self.assertRaisesRegex(ValueError,'Repeated|finite'):
                run(p,self.out)
            self.assertFalse(self.out.exists())
    def test_declared_sound(self):
        for field in ('narration','soundtrack'):
            with self.assertRaisesRegex(ValueError,'silent'):
                native(dict(self.data,**{field:'sound.wav'}),self.tmpl,None,here,{})
    def test_legacy_malformed(self):
        with self.assertRaisesRegex(ValueError,'Invalid legacy'):
            subset({'beats':None},None,'deck')
    def test_destination_race(self):
        from unittest.mock import patch
        with patch('component.capture',side_effect=lambda *args:self.out.mkdir()):
            with self.assertRaises(FileExistsError):
                run(self.src,self.out,formats=['poster'])
        self.assertFalse(list(self.out.iterdir()))

    def test_single_scene_contract(self):
        self.data['scenes'].append(dict(self.data['scenes'][0],id='second'))
        with self.assertRaisesRegex(ValueError,'one scene'):
            native(self.data,self.tmpl,None,here,{})
        self.assertIn('second',native(self.data,self.tmpl,['second'],here,{}))
    def test_version(self):
        self.assertEqual(run(self.src,self.out)['adapter'],json.loads((here.parent/'manifest.json').read_text())['version'])

if __name__=='__main__':
    main(verbosity=2)
