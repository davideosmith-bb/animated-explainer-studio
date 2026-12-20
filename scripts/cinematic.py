"""RC2 portable cinematic path. Uses existing Pillow and FFmpeg only; no installation.
Coordinates are normalized; camera x/y are offsets in viewport units. Positive depth
moves with camera, zero is screen space. Keyframe times are local seconds.
"""
import copy, json, math, subprocess, tempfile, hashlib, os
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from portable_production import asset_path, image_layer, validate
from check_layout import check

@lru_cache(maxsize=48)
def cached_image(path,w,h,fit):
    return image_layer(Path(path),w,h,fit)

def ease(q,kind):
    return {'linear':lambda:q,'ease-in':lambda:q*q,'ease-out':lambda:1-(1-q)**2,'ease-in-out':lambda:q*q*(3-2*q)}[kind]()

def tracks(keys,t,defaults):
    result=dict(defaults)
    for name,initial in defaults.items():
        seq=[(0,initial,'linear')]+[(k['time'],k[name],k.get('easing','ease-in-out')) for k in keys if name in k]
        for i,(at,v,mode) in enumerate(seq):
            if t>=at: result[name]=v; continue
            prev,pv,_=seq[i-1]; q=ease((t-prev)/(at-prev),mode); result[name]=pv+(v-pv)*q; break
    return result

def compile_canonical(s):
    """Shared beats and elements by stable ID; explicit format overrides, never crop."""
    if 'canonical' not in s: return copy.deepcopy(s)
    s=copy.deepcopy(s); canonical=s.pop('canonical'); outputs=s.pop('variants'); s['outputs']=[]
    for v in outputs:
        overrides=v.pop('overrides',{}); comps=[]
        if set(overrides)-{c['beat'] for c in canonical}: raise ValueError('unknown beat override')
        for c in canonical:
            c=copy.deepcopy(c); ov=overrides.get(c['beat'],{}); eo=ov.get('elements',{})
            if set(ov)-{'elements','camera','background'}: raise ValueError('variant cannot change timing or narrative')
            if set(eo)-{e.get('id') for e in c['elements']}: raise ValueError('unknown element override')
            for e in c['elements']:
                patch=eo.get(e.get('id'),{})
                if set(patch)-{'box','font','asset','align','wrap','keyframes','depth','role','fit'}: raise ValueError('variant cannot alter canonical content')
                e.update(patch)
            c.update({k:x for k,x in ov.items() if k!='elements'}); comps.append(c)
        v['compositions']=comps; s['outputs'].append(v)
    return s

def font_and_text(e,w,h,W,H):
    face=e.get('font_family','DejaVuSans'); face={'DejaVuSans':'DejaVuSans','DejaVuSerif':'DejaVuSerif','DejaVuSansMono':'DejaVuSansMono'}[face]
    font=ImageFont.truetype(face+('-Bold' if e.get('weight')=='bold' else '')+'.ttf',max(1,round(e['font']*min(W,H))))
    d=ImageDraw.Draw(Image.new('L',(1,1))); spacing=round(e.get('line_spacing',.006)*min(W,H)); text=e['text']
    if e.get('wrap')=='auto':
        lines=[]
        for paragraph in text.split('\n'):
            line=''
            for word in paragraph.split():
                candidate=(line+' '+word).strip()
                if line and d.textlength(candidate,font=font)>w: lines.append(line); line=word
                else: line=candidate
            lines.append(line)
        text='\n'.join(lines)
    b=d.multiline_textbbox((0,0),text,font=font,spacing=spacing,align=e.get('align','left'))
    tw,th=b[2]-b[0],b[3]-b[1]
    if tw>w or th>h: raise ValueError('text overflow: '+text)
    return font,text,b,spacing

def draw_frame(o,c,t,assets, fade=True):
    W,H=o['width'],o['height']; bg=Image.new('RGBA',(W,H),c['background']); im=bg.copy(); records=[]; warnings=[]
    cam=tracks(c.get('camera',[]),t,{'x':0,'y':0,'zoom':1,'rotation':0})
    for i,e in enumerate(c['elements']):
        if t<e.get('reveal',0): continue
        x,y,w,h=[round(v*n) for v,n in zip(e['box'],(W,H,W,H))]; w=max(1,w); h=max(1,h)
        layer=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(layer); kind=e['kind']; role=e.get('role','text' if kind=='text' else 'artwork')
        if kind=='image': layer=cached_image(str(assets[e['asset']]),w,h,e.get('fit','contain')).copy()
        elif kind=='text':
            f,txt,b,spacing=font_and_text(e,w,h,W,H); align=e.get('align','left'); tw=b[2]-b[0]; offset={'left':0,'center':(w-tw)//2,'right':w-tw}[align]; d.multiline_text((offset-b[0],-b[1]),txt,font=f,fill=e['color'],spacing=spacing,align=align)
        else:
            # Supersample vector shapes for antialiasing, capped at 4x pixel count.
            layer=Image.new('RGBA',(w*2,h*2)); d=ImageDraw.Draw(layer); b=(0,0,w*2-1,h*2-1)
            if kind=='rect': d.rectangle(b,fill=e['color'])
            elif kind=='ellipse': d.ellipse(b,fill=e['color'])
            elif kind=='line': d.line(b,fill=e['color'],width=max(1,round(e.get('stroke',.006)*min(W,H)*2)))
            layer=layer.resize((w,h),Image.Resampling.LANCZOS)
        m=e.get('motion'); opacity=1
        if m:
            q=ease(max(0,min(1,(t-e.get('reveal',0))/m['duration'])),'ease-in-out')
            if m['type']=='fade': opacity=q
            elif m['type']=='slide-up': y+=round(H*.06*(1-q))
            elif m['type']=='slide-left': x+=round(W*.06*(1-q))
        tr=tracks(e.get('keyframes',[]),t,{'x':0,'y':0,'scale':1,'rotation':0,'opacity':1}); depth=e.get('depth',0 if kind=='text' else 1)
        opacity*=tr['opacity']; cx=x+w/2+tr['x']*W; cy=y+h/2+tr['y']*H; zoom=1+(cam['zoom']-1)*depth; scale=tr['scale']*zoom
        theta=math.radians(cam['rotation']*depth); dx=(cx-W/2)*zoom; dy=(cy-H/2)*zoom
        cx=W/2+dx*math.cos(theta)-dy*math.sin(theta)-cam['x']*W*depth; cy=H/2+dx*math.sin(theta)+dy*math.cos(theta)-cam['y']*H*depth
        if scale<=0 or scale>8: raise ValueError('invalid effective scale')
        if abs(scale-1)>1e-8: layer=layer.resize((max(1,round(w*scale)),max(1,round(h*scale))),Image.Resampling.BICUBIC)
        angle=tr['rotation']+cam['rotation']*depth
        if angle: layer=layer.rotate(-angle,expand=True,resample=Image.Resampling.BICUBIC)
        if opacity<1: layer.putalpha(layer.getchannel('A').point(lambda v:round(v*opacity)))
        px,py=round(cx-layer.width/2),round(cy-layer.height/2); b=layer.getchannel('A').getbbox()
        if b:
            im.alpha_composite(layer,(px,py)); records.append({'id':c['beat']+':'+e.get('id',str(i)),'kind':role,'bounds':[px+b[0],py+b[1],px+b[2],py+b[3]],'protected':kind=='text' or e.get('protected',False),'visible':True,'clip':[0,0,W,H]})
    if fade:
        fi=c.get('transition_in',0); fo=c.get('transition_out',0); last=c['seconds']-1/o['fps']; q=min(1,t/fi if fi else 1,max(0,(last-t)/fo) if fo else 1)
        if q<1: im=Image.blend(bg,im,q)
        if q==0: records=[]
    return im.convert('RGB'),records

PRESETS={'standard':dict(left=.05,top=.05,right=.05,bottom=.05),'vertical-ui':dict(left=.06,top=.10,right=.15,bottom=.20)}
def render_video(o,s,out,assets,asset_root):
    cached_image.cache_clear(); W,H=o['width'],o['height']; fps=o.get('fps',24); o=dict(o,fps=fps); n=sum(round(c['seconds']*fps) for c in o['compositions']); duration=n/fps
    if any(abs(c['seconds']*fps-round(c['seconds']*fps))>1e-6 for c in o['compositions']): raise ValueError('beat durations must align to frame grid')
    if n*W*H>8_000_000_000: raise ValueError('render budget exceeded; use preview or smaller segments')
    name=o['id']; p=out/(name+'.mp4'); log=out/(name+'.layout.jsonl'); report=out/(name+'.qa.json'); sheet=out/(name+'.contact.png')
    if any(x.exists() for x in (p,log,report,sheet)): raise ValueError('output collision')
    safe=o.get('safe_area',PRESETS[o.get('safe_preset','standard')]); schedule=[]; offset=0
    for c in o['compositions']:
        count=round(c['seconds']*fps)
        for i,e in enumerate(c['elements']):
            if e['kind']=='text' or e.get('protected'):
                start=offset+math.ceil(max(e.get('reveal',0),c.get('transition_in',0))*fps)+ (1 if e.get('motion',{}).get('type')=='fade' else 0); end=offset+count-1-math.ceil(c.get('transition_out',0)*fps)
                if start<=end: schedule.append({'id':c['beat']+':'+e.get('id',str(i)),'start':start,'end':end})
        offset+=count
    header={'type':'layout_header','width':W,'height':H,'expected_frames':n,'safe_area':safe,'required_visibility':schedule,'allowed_overlaps':o.get('allowed_overlaps',[])}
    thumbs=[]; index=0
    with tempfile.TemporaryDirectory() as td:
        raw=Path(td)/'silent.mp4'; cmd=['ffmpeg','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(fps),'-i','pipe:0','-c:v','libx264','-preset','veryfast','-threads','2','-pix_fmt','yuv420p',str(raw)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            with log.open('w') as f:
                f.write(json.dumps(header)+'\n')
                for c in o['compositions']:
                    count=round(c['seconds']*fps)
                    for j in range(count):
                        im,rows=draw_frame(o,c,j/fps,assets); proc.stdin.write(im.tobytes()); f.write(json.dumps({'frame':index,'elements':rows})+'\n'); index+=1
                        if j in {0,count//2,count-1}:
                            im.thumbnail((320,240)); thumbs.append(im.copy())
            proc.stdin.close(); err=proc.stderr.read(); rc=proc.wait(timeout=max(60,n));
            if rc: raise RuntimeError(err.decode())
        finally:
            if proc.poll() is None: proc.kill(); proc.wait()
        audio=s.get('audio',[])
        if audio:
            cmd=['ffmpeg','-v','error','-i',str(raw)]; filters=[]
            for i,a in enumerate(audio,1):
                cmd+=['-i',str(asset_path(asset_root,a['path']))]; filters.append(f'[{i}:a]aresample=48000,volume={a.get("gain",1)},adelay={round(a.get("start",0)*1000)}:all=1,apad,atrim=duration={duration}[a{i}]')
            filters.append(''.join(f'[a{i}]' for i in range(1,len(audio)+1))+f'amix=inputs={len(audio)}:normalize=0,alimiter=limit=0.95:latency=1,atrim=duration={duration}[mix]'); cmd+=['-filter_complex',';'.join(filters),'-map','0:v','-map','[mix]','-c:v','copy','-c:a','aac','-t',str(duration),'-movflags','+faststart',str(p)]; subprocess.run(cmd,check=True,timeout=max(60,n),capture_output=True)
        else: os.replace(raw,p)
    qa=check(log); qa['cues']=s.get('cues',[]); qa['human_review']='NOT TESTED'; report.write_text(json.dumps(qa,indent=2)); cols=3; canvas=Image.new('RGB',(cols*320,math.ceil(len(thumbs)/cols)*240),'#151515')
    for i,im in enumerate(thumbs): canvas.paste(im,((i%cols)*320+(320-im.width)//2,(i//cols)*240+(240-im.height)//2))
    canvas.save(sheet)
    media=out/(name+'.media.json'); cmd=[os.sys.executable,str(Path(__file__).with_name('check_media.py')),str(p),'--width',str(W),'--height',str(H),'--fps',str(fps),'--frames',str(n),'--audio','required' if s.get('audio') else 'absent','--output',str(media)]; subprocess.run(cmd,check=True,capture_output=True,timeout=max(90,n)); return [x.name for x in (p,log,report,sheet,media)]
