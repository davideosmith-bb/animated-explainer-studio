"""Run python -BS v15-control/test_control.py from the AES root."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from unittest.mock import patch

import control as c


class ControlTests(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.src=self.root/'custom.json'
        self.out=self.root/'build'
        self.wheels=c.HERE/'wheels.json'
        self.shadow=c.HERE/'shadow.json'
        self.spec=c.read(self.wheels.read_bytes())

    def custom(self,**changes):
        self.src.write_text(json.dumps({**self.spec,**changes}),encoding='utf8')
        return c.build(self.src,self.out)

    def test_shared_controller(self):
        a=c.build(self.wheels,self.out)
        b=c.build(self.shadow,self.root/'other')
        self.assertEqual(a['inputs']['controller.js'],b['inputs']['controller.js'])
        self.assertIn('template.html',b['inputs'])
        self.assertNotIn('template.html',a['inputs'])
        self.assertEqual((self.out/'control.json').read_bytes(),self.wheels.read_bytes())
        self.assertEqual(a['output'],c.sha((self.out/'index.html').read_bytes()))
        self.assertEqual(a['output'],c.build(self.wheels,self.root/'again')['output'])

    def test_no_script_fallback(self):
        for source in [self.wheels,self.shadow]:
            out=self.root/source.stem
            c.build(source,out)
            header=(out/'index.html').read_text(encoding='utf8').split('<script>')[0]
            for token in ['<details open','<section hidden','<svg ','<label for="input">']:
                self.assertIn(token,header)
            self.assertNotIn('src=',header)

    def test_unknown_field_or_model(self):
        for kw in [dict(model='../outside'),dict(extra=1),dict(model=None),dict(title=' '),
                   dict(explanation=[]),dict(explanation=['a',''])]:
            with self.subTest(kw=kw),self.assertRaises(ValueError):
                self.custom(**kw)
        self.assertFalse(self.out.exists())

    def test_grid(self):
        for kw in [dict(max=101),dict(min=False),dict(step=0),dict(start=-1),dict(step=True)]:
            with self.subTest(kw=kw),self.assertRaises(ValueError):
                self.custom(**kw)

    def test_presets(self):
        for choices in [[],[['A',4]],['X'],[['X',0],['x',3]],[['',0]],
                        [['A',0],['B',.2]],[['A',0],['B',101]],[['reset',False]]]:
            with self.subTest(choices=choices),self.assertRaises(ValueError):
                self.custom(presets=choices)

    def test_no_html_interpolation(self):
        self.custom(title='<title>',presets=[['</script>',0]])
        body=(self.out/'index.html').read_text(encoding='utf8')
        self.assertIn('&lt;title&gt;',body)
        self.assertIn(r'\u003c/script>',body)
        self.assertEqual(body.count('</script>'),2)

    def test_ambiguous_json(self):
        for raw in [b'{"a":1,"a":2}',b'[NaN]',b'Infinity',b'null']:
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                c.validate(c.read(raw))

    def test_shadow_contract(self):
        source=(c.HERE.parent/'v15-interactive/shadow/source.json').read_bytes()
        for raw in [b'',b'<script src="x"></script>',b'<script>function frame(){}</script>']:
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                c.shadow(source,raw)

    def test_recovery(self):
        with patch.object(Path,'rename',side_effect=InterruptedError),self.assertRaises(InterruptedError):
            c.build(self.wheels,self.out)
        self.assertEqual(list(self.root.iterdir()),[])
        c.build(self.wheels,self.out)
        with self.assertRaises(FileExistsError):
            c.build(self.shadow,self.out)

    def test_mutation(self):
        rename_read=Path.read_bytes
        count=0
        def changed(path):
            nonlocal count
            if path==self.wheels:
                count+=1
                if count>1:return b'{}'
            return rename_read(path)
        with patch.object(Path,'read_bytes',changed),self.assertRaisesRegex(ValueError,'changed'):
            c.build(self.wheels,self.out)
        self.assertEqual(list(self.root.iterdir()),[])



    def test_model_requires_explicit_path(self):
        with self.assertRaises(ValueError):c.build(c.HERE/'fare/control.json',self.out)
    def test_model_reuse(self):
        root=c.HERE/'fare'
        result=c.build(root/'control.json',self.out,root)
        self.assertEqual(result['route'],'reviewed-local')
        self.assertEqual(result['inputs']['controller.js'],c.build(self.shadow,self.root/'example')['inputs']['controller.js'])
        self.assertTrue(all(k in result['inputs'] for k in ['domain.json','sample.js','drawing.js','start.svg']))
    def test_model_bad_bounds(self):
        d=c.read((c.HERE/'fare/domain.json').read_bytes())
        for changes in [dict(min=1.12),dict(start=0.01),dict(step=0),dict(step=0.0001),dict(max=1e100),dict(model='../bad'),dict(model='shadow'),dict(start=True)]:
            with self.subTest(changes),self.assertRaises(ValueError):c.grid(dict(d,**changes))
    def test_model_missing(self):
        (self.root/'domain.json').write_bytes((c.HERE/'fare/domain.json').read_bytes())
        with self.assertRaises(ValueError):c.build(c.HERE/'fare/control.json',self.out,self.root)
        self.assertFalse(self.out.exists())
    def test_local_cannot_select_bundled(self):
        with self.assertRaises(ValueError):c.build(self.shadow,self.out,c.HERE/'fare')
    def test_control_domain_revision(self):
        spec=c.read((c.HERE/'fare/control.json').read_bytes())
        spec['step']=1
        self.src.write_text(json.dumps(spec))
        with self.assertRaises(ValueError):c.build(self.src,self.out,c.HERE/'fare')

if __name__=='__main__':
    main(verbosity=2)
