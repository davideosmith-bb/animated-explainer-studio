import copy,json,sys,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import portable as p

class Delivery(unittest.TestCase):
 def plan(self,choices=None,**kw): return p.delivery({'project_id':'P','selections':choices if choices is not None else ['landscape-video'],**kw})
 def test_empty_requires_selection(self):
  x=self.plan([],channels=['instagram-feed']); self.assertEqual(x['outputs'],[]); self.assertEqual(x['status'],'selection-required'); self.assertEqual(len(x['channel_suggestions']['instagram-feed']),4)
 def test_landscape_only(self): self.assertEqual([x['profile'] for x in self.plan()['outputs']],['landscape-video'])
 def test_deck_is_not_video(self):
  a,b=self.plan(['presentation','landscape-video'])['outputs']; self.assertEqual(a['aspect_ratio'],b['aspect_ratio']); self.assertNotEqual(a['format'],b['format'])
 def test_vertical_channels_one_output(self): self.assertEqual(len(self.plan([{'profile':'vertical-video','channels':['tiktok','instagram-reels','youtube-shorts']}])['outputs']),1)
 def test_duplicate_rejected(self): self.assertRaises(ValueError,self.plan,['vertical-video','vertical-video'])
 def test_unknown_profile(self): self.assertRaises(ValueError,self.plan,['all'])
 def test_bad_dimension(self): self.assertRaises(ValueError,self.plan,[{'profile':'vertical-video','width':1920,'height':1080}])
 def test_boolean_dimensions(self): self.assertRaises(ValueError,self.plan,[{'profile':'vertical-video','width':True,'height':1920}])
 def test_custom_dimensions(self): self.assertEqual(self.plan([{'profile':'square-graphic','width':720,'height':720}])['outputs'][0]['width'],720)
 def test_persistence_default(self): self.assertTrue(self.plan()['preserve_editable'])
 def test_preserve_optout(self): self.assertFalse(self.plan(preserve_editable=False)['preserve_editable'])
 def spec(self): return {'outputs':[{'id':x['id'],'format':x['format'],'width':x['width'],'height':x['height']} for x in self.plan(['landscape-video','vertical-video','square-video','feed-video'])['outputs']]}
 def test_select_only_requested(self):
  s=self.spec(); r=p.select_spec(s,self.plan(['vertical-video'])); self.assertEqual(len(r['outputs']),1); self.assertEqual(r['outputs'][0]['id'],'vertical-video'); self.assertEqual(len(s['outputs']),4)
 def test_canonical_variants(self):
  s={'canonical':[], 'variants':self.spec()['outputs']}; self.assertEqual(len(p.select_spec(s,self.plan())['variants']),1)
 def test_missing_profile(self): self.assertRaises(ValueError,p.select_spec,self.spec(),self.plan(['presentation']))
 def test_wrong_geometry(self):
  s=self.spec(); s['outputs'][0]['width']=10; self.assertRaises(ValueError,p.select_spec,s,self.plan())
 def test_tampered_plan(self):
  plan=self.plan(); plan['outputs'][0]['format']='png'; self.assertRaises(ValueError,p.select_spec,self.spec(),plan)
 def test_check_outputs(self):
  r=dict(self.plan()['outputs'][0],path='Deliverables/film.mp4'); self.assertTrue(p.verify_output_inventory(self.plan(),[r]))
 def test_check_extra_outputs(self):
  r=dict(self.plan()['outputs'][0],path='film.mp4'); self.assertRaises(ValueError,p.verify_output_inventory,self.plan(),[r,dict(r,id='other')])
 def test_check_missing(self): self.assertRaises(ValueError,p.verify_output_inventory,self.plan(),[])
 def test_path_traversal(self):
  r=dict(self.plan()['outputs'][0],path='../film.mp4'); self.assertRaises(ValueError,p.verify_output_inventory,self.plan(),[r])
 def test_render_adapter_calls_selected_only(self):
  sys.path.insert(0,str(p.ROOT/'scripts'))
  with patch('portable_production.render',return_value=['vertical-video.mp4']) as render:
   p.render_selected(self.spec(),self.plan(['vertical-video']),Path('out'),Path('assets')); self.assertEqual(len(render.call_args.args[0]['outputs']),1)

class Portability(unittest.TestCase):
 def setUp(self):
  d=tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root=Path(d.name); self.repo=self.root/'repo'; src=self.root/'source'; src.mkdir()
  for n in ('README.md','HANDOFF.md','render.py'): (src/n).write_text(n)
  self.snap=p.studio.snapshot(self.repo,src,'P','v1',dict(title='fixture',harness='0.9',host='test',entrypoint='render.py',intent='test',status='draft',qa={}))
  self.digest=p.studio.digest(self.snap/'manifest.json'); self.plan=p.delivery({'project_id':'P','selections':[{'profile':'vertical-video','width':90,'height':160}]})
 def test_transfer_chunks(self):
  b=p.export_bundle(self.snap,self.root/'bundle',self.digest,300); dst=p.import_bundle(b,self.root/'copy',self.digest); self.assertEqual(p.studio.verify(dst),p.studio.verify(self.snap))
 def test_transfer_wrong_hash(self): self.assertRaises(ValueError,p.export_bundle,self.snap,self.root/'bundle','0'*64)
 def test_transfer_corruption(self):
  b=p.export_bundle(self.snap,self.root/'bundle',self.digest,300); next(b.glob('*.part')).write_bytes(b'bad'); self.assertRaises(ValueError,p.import_bundle,b,self.root/'copy',self.digest); self.assertFalse((self.root/'copy').exists())
 def test_handoff(self):
  h=p.handoff(self.snap,self.plan,'job1','sender','receiver','adapt',self.digest,'v2'); f=self.root/'h.json'; digest=p.write_new(f,h); self.assertEqual(p.verify_handoff(f,digest,self.snap),h)
 def test_handoff_wrong_project(self):
  self.plan['project_id']='Q'; self.assertRaises(ValueError,p.handoff,self.snap,self.plan,'job1','sender','receiver','adapt',self.digest,'v2')
 def test_handoff_tamper(self):
  h=p.handoff(self.snap,self.plan,'job1','sender','receiver','adapt',self.digest,'v2'); f=self.root/'h.json'; digest=p.write_new(f,h); f.write_text('{}'); self.assertRaises(ValueError,p.verify_handoff,f,digest,self.snap)
 def test_handoff_no_overwrite(self):
  f=self.root/'h.json'; p.write_new(f,{}); self.assertRaises(FileExistsError,p.write_new,f,{})
 def test_lock_contention(self):
  a=p.acquire_local(self.repo,'P','a','job1'); self.assertRaises(FileExistsError,p.acquire_local,self.repo,'P','b','job2'); self.assertTrue(p.release_local(self.repo,'P',a['token'])); self.assertEqual(p.acquire_local(self.repo,'P','b','job2')['actor'],'b')
 def test_wrong_token(self):
  p.acquire_local(self.repo,'P','a','job1'); self.assertRaises(ValueError,p.release_local,self.repo,'P','wrong'); self.assertTrue((self.repo/'Exchange/LocalLocks/P').exists())
 def test_project_lock_independent(self):
  p.acquire_local(self.repo,'P','a','job1'); self.assertEqual(p.acquire_local(self.repo,'Q','b','job2')['project_id'],'Q')
 def test_lock_failure_cleanup(self):
  with patch.object(p.studio,'write',side_effect=OSError('disk full')): self.assertRaises(OSError,p.acquire_local,self.repo,'P','a','job1')
  self.assertFalse((self.repo/'Exchange/LocalLocks/P').exists())
 def result(self,extra=False):
  h=p.handoff(self.snap,self.plan,'job1','sender','receiver','adapt',self.digest,'v2'); f=self.root/'h.json'; hd=p.write_new(f,h); p.reserve_handoff(self.repo,f,hd,self.snap)
  src=self.root/'new'; p.studio.restore(self.snap,src); (src/'Deliverables').mkdir(); subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=90x160:r=12:d=0.25','-c:v','libx264','-pix_fmt','yuv420p',str(src/'Deliverables/film.mp4')],check=True)
  if extra: (src/'Deliverables/unrequested.mp4').write_bytes(b'extra')
  child=p.studio.snapshot(self.repo,src,'P','v2',dict(title='fixture',harness='0.9',host='test',entrypoint='render.py',intent='test',status='draft',qa={},parent_version='v1'))
  return f,hd,child,p.studio.digest(child/'manifest.json'),[dict(self.plan['outputs'][0],path='Deliverables/film.mp4')]
 def test_completion_receipt(self):
  f,hd,c,d,i=self.result(); r=p.complete_handoff(f,hd,self.snap,c,d,i,{'status':'fixture only'},self.repo); self.assertEqual(r['version'],'v2'); self.assertEqual(r['deliverables'][0]['measurement']['height'],160)
 def test_completion_extra_refused(self):
  f,hd,c,d,i=self.result(True); self.assertRaises(ValueError,p.complete_handoff,f,hd,self.snap,c,d,i,{'status':'fixture'},self.repo)
 def test_completion_missing_file_refused(self):
  f,hd,c,d,i=self.result(); i[0]['path']='Deliverables/missing.mp4'; self.assertRaises(ValueError,p.complete_handoff,f,hd,self.snap,c,d,i,{'status':'fixture'},self.repo)
 def test_probe_does_not_claim_remote(self):
  r=p.probe(self.root/'probe'); self.assertTrue(r['local_file_roundtrip']); self.assertEqual(r['connector'],'unverified'); self.assertEqual(r['distributed_locking'],'unverified')
 def test_completion_replay(self):
  f,hd,c,d,i=self.result(); p.complete_handoff(f,hd,self.snap,c,d,i,{'status':'fixture'},self.repo); self.assertRaises(FileExistsError,p.complete_handoff,f,hd,self.snap,c,d,i,{'status':'fixture'},self.repo)
 def test_reservation_conflict(self):
  h=p.handoff(self.snap,self.plan,'job1','s','r','adapt',self.digest,'v2'); f=self.root/'h.json'; hd=p.write_new(f,h); p.reserve_handoff(self.repo,f,hd,self.snap); self.assertRaises(FileExistsError,p.reserve_handoff,self.repo,f,hd,self.snap)
 def test_wrong_actual_dimensions(self):
  f,hd,c,d,i=self.result(); self.assertRaises(ValueError,p.measure_snapshot_media,c,next(r for r in p.studio.verify(c)['files'] if r['path']==i[0]['path']),dict(i[0],width=1080,height=1920))
 def test_lock_token_not_stored(self):
  a=p.acquire_local(self.repo,'P','a','job1'); stored=p.studio.read(self.repo/'Exchange/LocalLocks/P/OWNER.json'); self.assertNotIn('token',stored); self.assertNotEqual(stored['token_sha256'],a['token']); self.assertRaises(ValueError,p.release_local,self.repo,'P',stored['token_sha256']); self.assertIn('pid',p.lock_status(self.repo,'P')['owner']); self.assertTrue(p.release_local(self.repo,'P',a['token']))
 def test_source_changes_reported(self):
  f,hd,c,d,i=self.result(); src=self.root/'modified'; p.studio.restore(c,src); (src/'render.py').write_text('changed'); repo=self.root/'other'; p.studio.snapshot(repo,self.root/'source','P','v1',p.studio.verify(self.snap)['metadata']); import shutil; shutil.rmtree(repo/'Projects/P/v1'); shutil.copytree(self.snap,repo/'Projects/P/v1'); c2=p.studio.snapshot(repo,src,'P','v2',p.studio.verify(c)['metadata']); r=p.complete_handoff(f,hd,self.snap,c2,p.studio.digest(c2/'manifest.json'),i,{'status':'fixture'},self.repo); self.assertIn('render.py',[x['path'] for x in r['non_deliverable_changes']])
 def test_retirement_requires_authorisation(self):
  import shutil
  src=self.root/'with-parent'; p.studio.restore(self.snap,src); (src/'Deliverables').mkdir(); (src/'Deliverables/old.mp4').write_bytes(b'old')
  parent=p.studio.snapshot(self.repo,src,'Q','v1',dict(title='fixture',harness='0.9',host='test',entrypoint='render.py',intent='test',status='draft',qa={}))
  plan=p.delivery({'project_id':'Q','selections':[{'profile':'vertical-video','width':90,'height':160}]}); source_hash=p.studio.digest(parent/'manifest.json')
  (src/'Deliverables/old.mp4').unlink(); subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=90x160:r=12:d=0.25','-c:v','libx264','-pix_fmt','yuv420p',str(src/'Deliverables/new.mp4')],check=True)
  for v,retire in [('v2',[]),('v3',['Deliverables/old.mp4'])]:
   h=p.handoff(parent,plan,'task-'+v,'s','r','adapt',source_hash,v,retire); f=self.root/(v+'.json'); hd=p.write_new(f,h); p.reserve_handoff(self.repo,f,hd,parent)
   child=p.studio.snapshot(self.repo,src,'Q',v,dict(title='fixture',harness='0.9',host='test',entrypoint='render.py',intent='test',status='draft',qa={},parent_version='v1'))
   args=(f,hd,parent,child,p.studio.digest(child/'manifest.json'),[dict(plan['outputs'][0],path='Deliverables/new.mp4')],{'status':'fixture'},self.repo)
   if not retire: self.assertRaises(ValueError,p.complete_handoff,*args)
   else: self.assertEqual(p.complete_handoff(*args)['removed_deliverables'],retire)
 def test_real_png_measurement(self):
  from PIL import Image
  path=self.root/'test.png'; Image.new('RGB',(64,64)).save(path); record=dict(p.profile('square-graphic'),width=64,height=64); self.assertEqual(p.measure_media(path,record)['width'],64); self.assertRaises(ValueError,p.measure_media,path,dict(record,width=128))
 def test_real_presentation_measurement(self):
  from pptx import Presentation
  from pptx.util import Inches
  path=self.root/'test.pptx'; d=Presentation(); d.slide_width=Inches(16); d.slide_height=Inches(9); d.slides.add_slide(d.slide_layouts[6]); d.save(path); self.assertEqual(p.measure_media(path,p.profile('presentation'))['slides'],1); self.assertRaises(ValueError,p.measure_media,path,dict(p.profile('presentation'),width=100,height=100))
if __name__=='__main__': unittest.main()
