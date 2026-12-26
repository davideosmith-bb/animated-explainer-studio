"""Offline edit-list checks, silent archive trimming and optional scene-bed editing."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import wave

RATE = 48000
PLACEHOLDER = re.compile(
    r"^(?:replace(?:\b|_)|insert\b|enter\b|describe what is visible|your (?:name|source|url|credit|licen[cs]e)\b)"
    r"|^(?:\[.*\]|<.*>|\{.*\}|[?.…-]+|none|null|n/?a|unknown|pending|unresolved|placeholder)$"
    r"|\b(?:todo|tbd|tbc|fixme|lorem ipsum)\b", re.I)
FIELDS = ('source', 'creator', 'rights', 'credit', 'file', 'date')
KINDS = {'archive','photo','map','graphic','document','title'}
MODES = {'music','ambience','silence','effects'}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def number(value, label):
    require(type(value) in (int, float) and math.isfinite(value), label+' must be finite numeric seconds or level')
    return value

def field(obj, name, label):
    value = obj.get(name)
    require(isinstance(value, str) and value.strip() and not PLACEHOLDER.search(value.strip()),
            label+' missing or unresolved '+name)
    return value.strip()

def asset(obj, root, label):
    for name in FIELDS:
        field(obj, name, label)
    require(obj.get('reviewed') is True, label+' requires explicit rights review')
    path = Path(obj['file'])
    require(not path.is_absolute() and '..' not in path.parts, label+' use a local relative file')
    path = (root/path).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(), label+' local file unavailable')
    return path

def run(args, label):
    try:
        return subprocess.run(args, check=True, capture_output=True, timeout=180).stdout
    except (OSError, subprocess.SubprocessError) as err:
        reason = (getattr(err,'stderr',None) or b'').decode(errors='replace')[:240]
        raise ValueError(label+' failed '+str(args[0])+' '+(reason or str(err)[:200])) from err

def still(path, label):
    try:
        from PIL import Image
        with Image.open(path) as im:
            require(im.format in {'PNG','JPEG','WEBP','TIFF','BMP','GIF','AVIF'}, 'unsupported still')
            im.verify()
        with Image.open(path) as im:
            require(getattr(im, 'n_frames', 1)==1, 'export one still per shot')
            im.load()
    except Exception as err:
        raise ValueError(label+' needs one decodable still (Pillow required). Export document pages as PNG. '+str(err)) from err

def probe(path, label):
    data = json.loads(run(['ffprobe','-v','error','-protocol_whitelist','file','-select_streams','v:0',
        '-show_entries','stream=width,height,duration,nb_frames,avg_frame_rate:stream_disposition=attached_pic:format=duration',
        '-of','json',str(path)], label))
    streams = data.get('streams',[])
    require(streams and not streams[0].get('disposition',{}).get('attached_pic'),label+' video stream required')
    v = streams[0]
    length = v.get('duration') or data.get('format',{}).get('duration')
    require(length and length!='N/A' and math.isfinite(float(length)),label+' missing video duration')
    require(v.get('width',0)>0 and v.get('height',0)>0 and v.get('nb_frames')!='1', label+' video required')
    rate = v.get('avg_frame_rate','0/1').split('/')
    step = float(rate[1])/float(rate[0]) if len(rate)==2 and float(rate[0])>0 else 0
    return float(length),step

def source(path, offset, duration):
    return ['ffmpeg','-nostdin','-v','error','-xerror','-n','-protocol_whitelist','file',
            '-ss',str(offset),'-i',str(path),'-t',str(duration)]

def archive(path, offset, duration, label, target=None):
    length,step=probe(path,label)
    require(offset>=0 and offset+duration<=length+.001,label+' outside archive')
    args = source(path,offset,duration)+['-map','0:v:0','-an','-progress','pipe:1','-nostats']
    args += ['-c:v','ffv1',str(target)] if target else ['-f','null','-']
    stats = dict(s.split('=',1) for s in run(args,label).decode().splitlines() if '=' in s)
    require(int(stats.get('frame',0))>0,label+' empty archive range')
    actual = stats.get('out_time_us','N/A')
    require(actual!='N/A' and int(actual)/1e6+step+.002>=duration,label+' truncated archive range')

def validate_scene(c, root, label, duration):
    mode = field(c,'mode',label)
    require(mode==c['mode'] and mode in MODES,label+' invalid mode')
    field(c,'purpose',label)
    field(c,'change',label)
    if mode=='silence':
        require(not any(k in c for k in ('file','gain_db','offset','fade_in','fade_out')), label+' silence has audio settings')
        return
    offset = number(c.get('offset',0),label)
    level = number(c.get('gain_db',0),label)
    fades = [number(c.get(k,0),label) for k in ('fade_in','fade_out')]
    require(offset>=0 and -96<=level<=0 and min(fades)>=0 and sum(fades)<=duration+1e-8,label+' offset, gain or fade bounds')
    path = asset(c,root,label)
    # Count actual decoded stereo PCM samples, even for files with misleading metadata.
    args=source(path,offset,duration)+['-map','0:a:0','-vn','-ar',str(RATE),'-ac','2','-f','s16le','-']
    with tempfile.TemporaryFile() as out:
        try:
            subprocess.run(args,stdout=out,stderr=subprocess.PIPE,timeout=180,check=True)
        except (OSError,subprocess.SubprocessError) as err:
            raise ValueError(label+' audio decode failed') from err
        require(out.tell()//4 >= max(1,round(duration*RATE)-1),label+' audio is too short')

def check(ed,root,strict=False):
    require(isinstance(ed,dict),'expected an edit object')
    end=number(ed.get('seconds'),'duration')
    require(end>0,'positive duration required')
    for section in ['shots','music']:
        items=ed.get(section)
        require(isinstance(items,list) and items,section+' needs a timeline')
        if section=='music':
            structured=strict or 'scene_audio' in ed or any(isinstance(c,dict) and
                set(c).intersection({'mode','purpose','change','file','offset','gain_db','fade_in','fade_out'}) for c in items)
            if 'scene_audio' in ed:
                require(ed['scene_audio']== '1', 'unknown scene_audio version')
            previous=None
        cursor=0
        for i,c in enumerate(items):
            label=f'{section} {i}'
            require(isinstance(c,dict),label+' object required')
            a,b=(number(c.get(k),label+' '+k) for k in ('in','out'))
            require(a>=0 and abs(a-cursor)<1e-7 and b>a and b<=end+1e-7 and round(b*RATE)>round(a*RATE),label+' gap, overlap or duration')
            cursor=b
            if section=='music':
                field(c,'cue',label)
                if structured:
                    validate_scene(c,root,label,b-a)
                    key=(c['mode'],c.get('file'),c.get('gain_db',0))
                    if (previous==key or (len(items)==1 and len(ed['shots'])>1)) and c['mode']!='silence':
                        field(c,'continuity_reason',label)
                    previous=key
                continue
            kind=field(c,'type',label)
            require(kind==c["type"] and kind in KINDS,label+' type')
            field(c,'evidence',label)
            if kind in ('archive','photo','document'):
                f=asset(c,root,label)
                if kind=='archive':
                    archive(f,number(c.get('offset'),label+' offset'),b-a,label)
                else:
                    still(f,label)
        require(abs(cursor-end)<1e-7,section+' truncated')
    return structured

def extract(ed,root,destination):
    destination.mkdir(exist_ok=True,parents=True)
    for i,c in enumerate(ed['shots']):
        if c['type']=='archive':
            label=f'shots {i}'
            target=destination/f'archive-{i:03}.mkv'
            with tempfile.TemporaryDirectory() as tmp:
                clip=Path(tmp)/'part.mkv'
                archive(asset(c,root,label),c['offset'],c['out']-c['in'],label,clip)
                copy_new(clip,target)

def copy_new(src,dest):
    import shutil
    with src.open('rb') as inp, dest.open('xb') as out:
        shutil.copyfileobj(inp,out)

def bed(ed,root,target):
    """Cut existing approved local audio only. Write a sample-aligned stereo WAV."""
    check(ed,root,strict=True)
    require(target.suffix.lower()=='.wav','choose a new .wav file')
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)/'bed.wav'
        with wave.open(str(dst),'wb') as out:
            out.setparams((2,2,RATE,0,'NONE','not compressed'))
            for i,c in enumerate(ed['music']):
                n=round(c['out']*RATE)-out.getnframes()
                if c['mode']=='silence':
                    while n>0:
                        size=min(n,RATE)
                        out.writeframesraw(bytes(size*4))
                        n-=size
                    continue
                label=f'music {i}'
                args=source(asset(c,root,label),c.get('offset',0),n/RATE)
                chain=[f'aresample={RATE}', 'aformat=sample_fmts=fltp:channel_layouts=stereo',
                       f"volume={c.get('gain_db',0)}dB"]
                for direction in ('in','out'):
                    length=round(c.get('fade_'+direction,0)*RATE)
                    if length:
                        start=0 if direction=='in' else max(0,n-length)
                        chain.append(f'afade=t={direction}:ss={start}:ns={length}')
                with tempfile.TemporaryFile() as raw:
                    try:
                        subprocess.run(args+['-map','0:a:0','-vn','-af',','.join(chain),'-f','s16le','-'],
                                       stdout=raw,stderr=subprocess.PIPE,check=True,timeout=180)
                    except (OSError,subprocess.SubprocessError) as err:
                        raise ValueError(label+' bed edit failed') from err
                    require(raw.tell()//4>=max(1,n-1),label+' shortened during edit')
                    raw.seek(0)
                    while n:
                        count=min(n,RATE)
                        out.writeframesraw(raw.read(count*4).ljust(count*4,b'\0'))
                        n-=count
            require(out.getnframes()==round(ed['seconds']*RATE),'bed sample count')
        copy_new(dst,target)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('edit',type=Path)
    p.add_argument('--extract',type=Path)
    p.add_argument('--strict-audio',action='store_true')
    p.add_argument('--bed',type=Path,help='assemble a new stereo WAV from approved local cues')
    a=p.parse_args()
    try:
        ed=json.loads(a.edit.read_text(encoding='utf-8'))
        root=a.edit.resolve().parent
        if a.bed:
            bed(ed,root,a.bed)
            structured=True
        else:
            structured=check(ed,root,a.strict_audio)
        if a.extract:
            extract(ed,root,a.extract)
    except (ValueError,OSError,OverflowError,RuntimeError) as err:
        p.error(str(err))
    print('Scene audio checked.' if structured else 'Legacy cue text only. Scene audio unverified.')
    print('Structure passed. Facts, permissions, imagery and listening require editorial review.')

if __name__=='__main__':
    main()
