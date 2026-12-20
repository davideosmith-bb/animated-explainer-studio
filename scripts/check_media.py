#!/usr/bin/env python3
"""Verify local video profile, exact decoded frame count, stream duration and full error-free decode."""
import argparse,json,subprocess,sys,shutil,math,hashlib
from pathlib import Path
from fractions import Fraction


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video');p.add_argument('--width',type=int,required=True);p.add_argument('--height',type=int,required=True);p.add_argument('--fps',required=True);p.add_argument('--frames',type=int,required=True);p.add_argument('--audio',choices=['required','absent','optional'],required=True);p.add_argument('--output');p.add_argument('--timeout',type=int,default=300);a=p.parse_args()
    report={'status':'FAIL','checks':{},'issues':[],'limits':'Technical integrity only: no listening, visual inspection, caption/voice synchronisation, or aesthetic assessment.'}
    def require(name,ok,detail):
        report['checks'][name]={'status':'PASS' if ok else 'FAIL','detail':detail}
        if not ok: report['issues'].append(name)
    try:
        path=Path(a.video).resolve(strict=True); fps=Fraction(a.fps)
        if not path.is_file() or min(a.width,a.height,a.frames,a.timeout)<=0 or fps<=0: raise ValueError('Invalid profile or path')
        if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): raise ValueError('ffmpeg and ffprobe required; use host equivalent if unavailable')
        q=subprocess.run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(path)],capture_output=True,text=True,timeout=a.timeout,check=True)
        data=json.loads(q.stdout); vs=[s for s in data['streams'] if s['codec_type']=='video']; aud=[s for s in data['streams'] if s['codec_type']=='audio']; require('video_stream',len(vs)==1,len(vs)); v=vs[0]
        report['profile']={'width':v['width'],'height':v['height'],'fps':v.get('avg_frame_rate'),'frames':v.get('nb_read_frames'),'duration':v.get('duration'),'audio_streams':len(aud),'video_codec':v.get('codec_name'),'audio_codecs':[s.get('codec_name') for s in aud]}
        require('dimensions',(v['width'],v['height'])==(a.width,a.height),[v['width'],v['height']]); require('average_fps',Fraction(v['avg_frame_rate'])==fps,v['avg_frame_rate']); require('frame_count',int(v.get('nb_read_frames','-1'))==a.frames,v.get('nb_read_frames'))
        expected=Fraction(a.frames,1)/fps; tolerance=max(float(1/fps),0.05)
        def duration(s): return float(s.get('duration','nan'))
        vd=duration(v); require('video_duration',math.isfinite(vd) and abs(vd-float(expected))<=tolerance,{'actual':vd if math.isfinite(vd) else None,'expected':float(expected),'tolerance':tolerance}); require('audio_presence',a.audio=='optional' or (bool(aud)==(a.audio=='required')),len(aud))
        if aud: require('audio_duration',all(math.isfinite(duration(s)) and abs(duration(s)-float(expected))<=max(tolerance,0.15) for s in aud),[duration(s) if math.isfinite(duration(s)) else None for s in aud])
        # Decode all video and audio with fail-on-error; preserve stderr as evidence.
        proc=subprocess.run(['ffmpeg','-v','error','-xerror','-err_detect','explode','-i',str(path),'-map','0:v','-map','0:a?','-f','null','-'],capture_output=True,text=True,timeout=a.timeout)
        require('complete_decode',proc.returncode==0 and not proc.stderr.strip(),{'returncode':proc.returncode,'stderr':proc.stderr[-4000:]}); require('probe_errors',not q.stderr.strip(),q.stderr[-4000:]); report['bytes']=path.stat().st_size
        with path.open('rb') as f: report['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
        report['status']='PASS' if not report['issues'] else 'FAIL'
    except (OSError,ValueError,KeyError,IndexError,TypeError,ZeroDivisionError,subprocess.SubprocessError) as e: report['error']=str(e)
    result=json.dumps(report,indent=2,allow_nan=False)
    if a.output: Path(a.output).write_text(result+'\n',encoding='utf-8')
    print(result);return 0 if report['status']=='PASS' else 2

if __name__=='__main__': sys.exit(main())
