"""Offline regression. Packaged diagnostic tone, synthetic video and a bundled still only."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from array import array
import documentary as d

BASE=Path(__file__).resolve().parents[1]
def credit(name):
    return dict(source='AES local fixture',creator='AES tests',date='2026-12-24',
                credit='Diagnostic fixture',rights='Bundled test asset',reviewed=True,file=name)

class Timeline(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.plan={'seconds':2,'shots':[dict(type='map',evidence='Schematic example',**{'in':0,'out':1}),
                  dict(type='graphic',evidence='Synthetic count',**{'in':1,'out':2})],
                  'music':[{'in':0,'out':1,'cue':'Open quietly'},{'in':1,'out':2,'cue':'Resolve'}]}
        self.shots=self.plan['shots']
        self.music=self.plan['music']
    def reject(self,msg=''):
        with self.assertRaisesRegex(ValueError,msg):
            d.check(self.plan,self.root)
    def photo(self):
        shutil.copy(BASE/'examples/assets/evidence.png',self.root/'still.png')
        self.shots[1].update(type='photo',**credit('still.png'))
    def scenes(self):
        self.plan['scene_audio']='1'
        for c in self.music:
            c.update(mode='silence',purpose='Read data',change='Stay quiet')
    def sound(self):
        self.scenes()
        shutil.copy(BASE/'examples/assets/rc2-test-tone.wav',self.root/'tone.wav')
        self.music[0].update(mode='effects',offset=0,gain_db=-6,fade_in=.1,fade_out=.1,**credit('tone.wav'))
    def video(self):
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=96x64:r=12:d=2','-i',
            str(BASE/'examples/assets/rc2-test-tone.wav'),'-t','2','-c:v','libx264','-c:a','aac',str(self.root/'v.mp4')],check=True)
        self.shots[1].update(type='archive',offset=.25,**credit('v.mp4'))
    def test_legacy(self): self.assertFalse(d.check(self.plan,self.root))
    def test_strict(self): self.assertRaises(ValueError,d.check,self.plan,self.root,True)
    def test_wrong_root(self): self.assertRaises(ValueError,d.check,[],self.root)
    def test_missing_music(self): del self.plan['music'];self.reject('music')
    def test_zero(self): self.plan['seconds']=0;self.reject('positive')
    def test_infinity(self): self.plan['seconds']=float('inf');self.reject('finite')
    def test_nan(self): self.shots[0]['out']=float('nan');self.reject('finite')
    def test_bool(self): self.shots[1]['in']=True;self.reject('numeric')
    def test_wrong_kind(self): self.shots[0]['type']='blob';self.reject('type')
    def test_gap(self): self.shots[1]['in']=1.02;self.reject('gap')
    def test_overlap(self): self.shots[1]['in']=.6;self.reject('overlap')
    def test_truncated(self): self.music[1]['out']=1.7;self.reject('truncated')
    def test_evidence(self): self.shots[0]['evidence']='Describe what is visible';self.reject('evidence')
    def test_missing_cue(self): self.music[1]['cue']=' ';self.reject('cue')
    def test_placeholder_cue(self): self.music[0]['cue']='TBD';self.reject('cue')
    def test_still(self): self.photo();d.check(self.plan,self.root)
    def test_document(self): self.photo();self.shots[1]['type']='document';d.check(self.plan,self.root)
    def test_fake_photo(self):
        self.photo();(self.root/'still.png').write_bytes(b'plain text');self.reject('decodable')
    def test_damaged_still(self):
        self.photo();p=self.root/'still.png';p.write_bytes(p.read_bytes()[:105]);self.reject('decodable')
    def test_missing_photo(self): self.photo();self.shots[1]['file']='lost.jpg';self.reject('unavailable')
    def test_placeholder_rights(self):
        self.photo();self.shots[1]['rights']=' Replace with licence and evidence ';self.reject('rights')
    def test_missing_credit(self): self.photo();self.shots[1]['credit']='';self.reject('credit')
    def test_not_reviewed(self): self.photo();self.shots[1]['reviewed']=1;self.reject('review')
    def test_parent(self): self.photo();self.shots[1]['file']='../x.png';self.reject('local')
    def test_absolute(self): self.photo();self.shots[1]['file']=str(self.root/'still.png');self.reject('relative')
    def test_escape_link(self):
        self.photo();(self.root/'still.png').unlink()
        (self.root/'still.png').symlink_to(BASE/'examples/assets/evidence.png');self.reject('local')
    def test_archive_bounds(self): self.video();self.shots[1]['offset']=1.2;self.reject('outside')
    def test_negative_offset(self): self.video();self.shots[1]['offset']=-1;self.reject('outside')
    def test_bad_movie(self): self.photo();self.shots[1].update(type='archive',offset=0);self.reject()
    def test_extract(self):
        self.video();d.check(self.plan,self.root)
        d.extract(self.plan,self.root,self.root)
        out=self.root/'archive-001.mkv'
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries',
             'stream=codec_name,nb_read_frames','-of','json',str(out)]))
        self.assertEqual(info['streams'],[{'codec_name':'ffv1','nb_read_frames':'12'}])
        self.assertRaises(FileExistsError,d.extract,self.plan,self.root,self.root)
    def test_mixed_schema(self):self.music[1]['mode']='music';self.reject('mode')
    def test_silent(self):
        self.scenes();target=self.root/'silent.wav';d.bed(self.plan,self.root,target)
        with wave.open(str(target)) as w:
            self.assertEqual(w.readframes(96000),bytes(384000))
    def test_silent_source(self): self.scenes();self.music[1]['file']='t.wav';self.reject('silence')
    def test_mode(self):self.scenes();self.music[1]['mode']='other';self.reject('mode')
    def test_purpose(self):self.scenes();del self.music[0]['purpose'];self.reject('purpose')
    def test_change(self):self.scenes();self.music[0]['change']='pending';self.reject('change')
    def test_bad_gain(self):self.sound();self.music[0]['gain_db']=1;self.reject('gain')
    def test_bad_fade(self):self.sound();self.music[0]['fade_out']=1;self.reject('fade')
    def test_short_audio(self):self.sound();self.music[0]['offset']=3.5;self.reject('short')
    def test_wrong_audio(self):self.sound();(self.root/'tone.wav').write_text('bad');self.reject('decode')
    def test_audio_review(self):self.sound();self.music[0]['reviewed']=False;self.reject('review')
    def test_continuity(self):
        self.sound();self.music[1].update(self.music[0]);self.music[1].update({'in':1,'out':2,'offset':1.2})
        self.reject('continuity_reason')
        self.music[1]['continuity_reason']='One continuous demonstration';d.check(self.plan,self.root)
    def test_cut_fade_silence(self):
        self.sound();p=self.root/'edit.json';p.write_text(json.dumps(self.plan))
        out=self.root/'test.wav'
        subprocess.run([sys.executable,str(BASE/'scripts/documentary.py'),str(p),'--strict-audio','--bed',str(out)],check=True)
        with wave.open(str(out)) as w:
            self.assertEqual((w.getframerate(),w.getnchannels(),w.getnframes()),(48000,2,96000))
            x=array('h',w.readframes(48000))
            peak=max(map(abs,x))
            self.assertGreater(peak,10)
            self.assertLess(max(map(abs,x[:480]+x[-480:])),peak*.1)
            self.assertEqual(w.readframes(48000),bytes(192000))
        self.assertRaises(FileExistsError,d.bed,self.plan,self.root,out)
    def test_bundled_template(self):
        ed=json.loads((BASE/'templates/documentary.json').read_text())
        self.assertRaises(ValueError,d.check,ed,self.root,True)

    def test_scene_transition(self):
        self.sound()
        self.music[0].update({'out':.1,'fade_in':0,'fade_out':.04,'gain_db':0})
        self.music[1].update(self.music[0])
        self.music[1].update({'in':.1,'out':2,'offset':2,'gain_db':-12,'fade_out':0})
        target=self.root/'edited.wav'
        d.bed(self.plan,self.root,target)
        with wave.open(str(target)) as w:
            def peak(n):
                w.setpos(n)
                return max(map(abs,array('h',w.readframes(240))))
            loud=peak(0)
            self.assertGreater(loud,100)
            self.assertLess(peak(4560),loud*.15)
            self.assertAlmostEqual(peak(4800)/loud,10**(-12/20),delta=.01)
            self.assertEqual(peak(12000),0)
    def test_one_bed_requires_reason(self):
        self.sound()
        self.plan['music']=self.music[:1]
        self.music[0]['out']=2
        self.reject('continuity_reason')
        self.music[0]['continuity_reason']='A single uncut source illustrates both images'
        d.check(self.plan,self.root)
    def test_all_silent(self):
        self.scenes()
        self.plan['music']=[dict(self.music[0],out=2)]
        self.assertTrue(d.check(self.plan,self.root))
    def test_unknown_version(self):
        self.scenes();self.plan['scene_audio']='99';self.reject('version')
    def test_missing_change_in_later_scene(self):
        self.sound();self.music[1].pop('change');self.reject('change')
    def test_audio_placeholder(self):
        self.sound();self.music[0]['rights']='[licence]';self.reject('rights')
    def test_blank_archive_offset(self):
        self.photo();self.shots[1]['type']='archive';self.reject('offset')
    def test_template_passes_after_valid_input(self):
        self.video()
        plan=json.loads((BASE/'templates/documentary.json').read_text())
        plan['shots'][0]['evidence']='Fictional geography'
        plan['shots'][1].update(self.shots[1])
        plan['shots'][1].update({'in':6,'out':12,'offset':0})
        subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=s=96x64:r=24:d=6','-c:v','libx264',str(self.root/'v.mp4')],check=True)
        for c in plan['music']:
            c.update(mode='silence')
            for k in ['file','offset','gain_db','fade_in','fade_out']:
                c.pop(k,None)
        d.check(plan,self.root,True)
if __name__=='__main__':
    unittest.main()
