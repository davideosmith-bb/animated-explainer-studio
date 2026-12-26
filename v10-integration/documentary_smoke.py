"""Local scene-audio and visual cut fixture. Uses the two existing diagnostic pulses."""
import argparse
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from array import array

ROOT=Path(__file__).resolve().parents[1]
def run(*args):
    return subprocess.run(list(map(str,args)),check=True,timeout=120,capture_output=True).stdout

def test(folder):
    folder.mkdir(parents=True,exist_ok=False)
    for f in ('evidence.png','rc2-test-tone.wav'):
        shutil.copy(ROOT/'examples/assets'/f,folder/f)
    def asset(name):
        return dict(source='AES local test',creator='AES test suite',rights='Local technical fixture',
                    credit='AES diagnostic assets',date='2026-12-24',reviewed=True,file=name)
    def interval(a,b):
        return {'in':a,'out':b}
    run('ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=480x270:rate=24:duration=4',
        '-i',folder/'rc2-test-tone.wav','-c:v','libx264','-c:a','aac',folder/'sample.mp4')
    first=asset('rc2-test-tone.wav')
    plan={'seconds':4,'scene_audio':'1','shots':[
        dict(interval(0,2),type='archive',offset=1,evidence='Synthetic motion pattern',**asset('sample.mp4')),
        dict(interval(2,4),type='photo',evidence='Test image',**asset('evidence.png'))],
        'music':[
        dict(interval(0,1),mode='effects',purpose='Opening sync',cue='First pulse',change='Open',offset=0,gain_db=0,fade_out=.1,**first),
        dict(interval(1,2),mode='silence',purpose='Test gap',cue='Quiet',change='Clear track'),
        dict(interval(2,4),mode='effects',purpose='Picture change',cue='Second pulse',change='Lower level at cut',offset=2,gain_db=-12,**first)]}
    spec=folder/'edit.json'
    spec.write_text(json.dumps(plan,indent=2))
    run(sys.executable,ROOT/'scripts/documentary.py',spec,'--strict-audio','--extract',folder/'clips','--bed',folder/'bed.wav')
    clip=folder/'clips/archive-000.mkv'
    streams=json.loads(run('ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,nb_read_frames','-of','json',clip))['streams']
    if streams!=[dict(codec_name='ffv1',nb_read_frames='48')]:
        raise ValueError(streams)
    with wave.open(str(folder/'bed.wav')) as wav:
        if (wav.getnchannels(),wav.getframerate(),wav.getnframes())!=(2,48000,192000):
            raise ValueError('PCM format or length')
        if sys.byteorder!='little':
            raise RuntimeError('This measurement expects little-endian PCM')
        pcm=array('h',wav.readframes(192000))
        peaks=[max(map(abs,pcm[i:i+96000])) for i in range(0,len(pcm),96000)]
        if not (peaks[0]>100 and peaks[1]==peaks[3]==0 and .24<peaks[2]/peaks[0]<.26):
            raise ValueError(peaks)
    out=folder/'sync.mp4'
    run('ffmpeg','-v','error','-i',clip,'-loop','1','-framerate',24,'-t',2,'-i',folder/'evidence.png','-i',folder/'bed.wav',
        '-filter_complex','[0:v]setsar=1,format=yuv420p,setpts=PTS-STARTPTS[a];[1:v]scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]',
        '-map','[v]','-map','2:a:0','-r',24,'-c:v','libx264','-c:a','aac',out)
    run(sys.executable,ROOT/'scripts/check_media.py',out,'--width',480,'--height',270,'--fps',24,'--frames',96,'--audio','required','--output',folder/'media.json')
    decoded=array('h',run('ffmpeg','-v','error','-i',out,'-map','0:a:0','-ac',1,'-ar',48000,'-f','s16le','-'))
    starts=[next(i for i in range(s,s+10800) if abs(decoded[i])>peaks[0]*.05)/48000 for s in (0,90000)]
    if max(abs(a-b) for a,b in zip(starts,[0,2]))>1/24 or max(map(abs,decoded[48000:94000]))>20:
        raise ValueError('Compressed audio timing or quiet interval')
    frames=run('ffmpeg','-v','error','-i',out,'-vf','scale=40:24,format=gray','-f','rawvideo','-')
    def diff(i,j):
        return sum(abs(a-b) for a,b in zip(frames[i*960:(i+1)*960],frames[j*960:(j+1)*960]))/960
    if not (diff(47,48)>15 and diff(48,49)<4):
        raise ValueError('Missing cut at two seconds')
    result=dict(status='pass',archive=streams,pcm_peaks_by_second=peaks,decoded_pulse_seconds=starts,cut_frame=48,
                measured_change=diff(47,48),scope='Technical only. No listening or creative approval.')
    (folder/'result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    test(cli.parse_args().folder.resolve())
