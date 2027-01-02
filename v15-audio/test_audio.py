import json
from pathlib import Path
import tempfile
import unittest
from audio import inject, prepare


class MixTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / 'mix'
        self.folder.mkdir()
        self.manifest = self.folder / 'test.json'
        (self.folder / 'tone.wav').write_bytes(b'audio fixture')
        self.cue = dict(start=0, end=1, text='Bird', src='tone.wav')

    def write(self, **kw):
        self.manifest.write_text(json.dumps(kw), encoding='utf8')
        return self.manifest

    def test_shared(self):
        data=prepare(self.write(bed='tone.wav', cues=[self.cue], effects=[self.cue], triggers={'bird':dict(text='Song',src='tone.wav')}))
        self.assertEqual(len(data['files']), 1)

    def test_timings(self):
        for a,b in [(-1,1),(2,1),(1,1),(0,float('nan')),(0,float('inf')),('0',1),(False,1)]:
            with self.assertRaises(ValueError):
                prepare(self.write(cues=[dict(self.cue,start=a,end=b)]))

    def test_overlap(self):
        with self.assertRaises(ValueError):
            prepare(self.write(effects=[self.cue,self.cue]))

    def test_local(self):
        (self.root/'elsewhere.wav').write_bytes(b'test')
        for src in ['../elsewhere.wav', 'no.mp3','https://example.org/test.mp3','']:
            with self.assertRaises(ValueError):
                prepare(self.write(bed=src))

    def test_duplicate(self):
        self.manifest.write_text('{"video":"video","video":"#movie"}')
        with self.assertRaises(ValueError):
            prepare(self.manifest)

    def test_caption(self):
        result=inject('<!--AES_AUDIO--><!--AES_AUDIO_JS--><b>End</b>', self.write(cues=[dict(start=0,end=1,text='</script><script>')]))
        self.assertNotIn('</script><script>', result)
        self.assertLess(result.index('id="aes-audio"'),result.index('<script>'))
        self.assertLess(result.index('</script>'),result.index('<b>'))

    def test_once(self):
        result=inject('<body></body>', self.write(video='video'))
        with self.assertRaises(ValueError):
            inject(result, self.manifest)

    def test_bad(self):
        for payload in [{}, {'triggers':{'a':{'src':'tone.wav'}}}, {'triggers': []}, {'video':'div'}, {'cue':[self.cue]}]:
            with self.assertRaises(ValueError):
                prepare(self.write(**payload))


if __name__ == '__main__':
    unittest.main()
