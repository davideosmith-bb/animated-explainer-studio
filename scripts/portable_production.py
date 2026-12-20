#!/usr/bin/env python3
"""Constrained reference renderer; never installs dependencies. No network."""
import argparse, json, importlib.util, shutil, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def probe():
    r={m:importlib.util.find_spec(m) is not None for m in ('PIL','pptx','jsonschema')}
    r['ffmpeg']=bool(shutil.which('ffmpeg')); r['ffprobe']=bool(shutil.which('ffprobe'))
    r['encode_probe']=False
    if r['ffmpeg']:
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'probe.mp4'; subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x320:r=12:d=1','-c:v','libx264','-pix_fmt','yuv420p',str(p)],check=True,timeout=15,capture_output=True); r['encode_probe']=p.stat().st_size>0
        except (OSError,subprocess.SubprocessError): pass
    return r

def asset_path(root, value):
    base=Path(root).resolve(); rel=Path(value)
    if rel.is_absolute() or '..' in rel.parts: raise ValueError('unsafe asset path')
    path=(base/rel).resolve()
    if not path.is_relative_to(base) or not path.is_file(): raise ValueError('missing or unsafe asset')
    if path.stat().st_size>20*1024*1024: raise ValueError('asset too large')
    return path

def validate(s):
    if 'canonical' in s:
        from cinematic import compile_canonical
        s=compile_canonical(s)
    from jsonschema import Draft202012Validator
    Draft202012Validator(json.loads((ROOT/'convergence/production.schema.json').read_text())).validate(s)
    ids=[b['id'] for b in s['beats']]; outs=[o['id'] for o in s['outputs']]
    if len(set(ids))!=len(ids) or len(set(outs))!=len(outs): raise ValueError('duplicate IDs')
    assets=[a['id'] for a in s['assets']]
    if len(set(assets))!=len(assets): raise ValueError('duplicate asset IDs')
    for o in s['outputs']:
        if len(o['compositions'])>40: raise ValueError('too many compositions')
        if o['format']=='mp4' and sum(c.get('seconds',0) for c in o['compositions'])>120: raise ValueError('video duration exceeds 120 seconds')
        if [c['beat'] for c in o['compositions']]!=ids: raise ValueError('each output must cover all beats in order')
        if o['format']=='mp4' and (o['width']%2 or o['height']%2): raise ValueError('video dimensions must be even')
        for c in o['compositions']:
            if o['format']=='mp4' and 'seconds' not in c: raise ValueError('motion requires duration')
            if o['format']=='mp4':
                duration=c['seconds'];
                if c.get('transition_in',0)+c.get('transition_out',0)>duration: raise ValueError('fade exceeds beat')
                for keys in [c.get('camera',[])]+[e.get('keyframes',[]) for e in c['elements']]:
                    times=[k['time'] for k in keys]
                    if times!=sorted(set(times)) or any(t>duration for t in times): raise ValueError('invalid keyframe times')
            for e in c['elements']:
                if e['kind']=='image' and not any(a['id']==e['asset'] and a.get('path') for a in s['assets']): raise ValueError('unknown or unbound image asset')
                if o['format']=='mp4' and e.get('motion') and e.get('reveal',0)+e['motion']['duration']>c['seconds']: raise ValueError('motion exceeds beat')
                x,y,w,h=e['box']
                if w<=0 or h<=0 or x+w>1.00000001 or y+h>1.00000001: raise ValueError('element outside viewport')
                if o['format']=='mp4' and e.get('reveal',0)>=c['seconds']: raise ValueError('reveal outside beat')
    for o in s['outputs']:
        if o['format']!='mp4': continue
        duration=sum(c['seconds'] for c in o['compositions']); cursor=0; starts={}
        for c in o['compositions']:
            starts[c['beat']]=cursor; cursor+=c['seconds']
        for cue in s.get('cues',[]):
            if cue['beat'] not in starts or abs(cue['time']-starts[cue['beat']])>1e-6: raise ValueError('cue must match canonical beat start')
        for a in s.get('audio',[]):
            if a.get('start',0)>=duration: raise ValueError('audio starts outside production')
    return True

def image_layer(path,w,h,fit):
    from PIL import Image,ImageOps
    with Image.open(path) as src:
        if src.width*src.height>25_000_000: raise ValueError('image pixel limit')
        im=ImageOps.exif_transpose(src).convert('RGBA')
        if fit=='cover': return ImageOps.fit(im,(w,h),Image.Resampling.LANCZOS)
        im.thumbnail((w,h),Image.Resampling.LANCZOS); layer=Image.new('RGBA',(w,h)); layer.paste(im,((w-im.width)//2,(h-im.height)//2)); return layer

def frame(o,c,t=None,assets=None):
    from PIL import Image,ImageDraw,ImageFont,ImageColor
    W,H=o['width'],o['height']; im=Image.new('RGBA',(W,H),c['background']); assets=assets or {}
    for e in c['elements']:
        if t is not None and t<e.get('reveal',0): continue
        layer=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(layer); opacity=1
        x,y,w,h=[round(v*size) for v,size in zip(e['box'],(W,H,W,H))]
        if min(w,h)<1: raise ValueError('subpixel element')
        m=e.get('motion')
        if t is not None and m:
            q=max(0,min(1,(t-e.get('reveal',0))/m['duration'])); q=q*q*(3-2*q)
            if m['type']=='fade': opacity=q
            if m['type']=='slide-up': y+=round(min(H*.06,H-y-h)*(1-q))
            if m['type']=='slide-left': x+=round(min(W*.06,W-x-w)*(1-q))
        b=(x,y,x+w-1,y+h-1)
        if e['kind']=='rect': d.rectangle(b,fill=e['color'])
        elif e['kind']=='ellipse': d.ellipse(b,fill=e['color'])
        elif e['kind']=='line': d.line((x,y,x+w-1,y+h-1),fill=e['color'],width=max(1,round(e.get('stroke',.006)*min(W,H))))
        elif e['kind']=='image':
            layer.alpha_composite(image_layer(assets[e['asset']],w,h,e.get('fit','contain')),(x,y))
        else:
            font=ImageFont.truetype('DejaVuSans.ttf',max(1,round(e['font']*min(W,H))))
            bounds=d.multiline_textbbox((0,0),e['text'],font=font,spacing=4)
            if bounds[2]-bounds[0]>w or bounds[3]-bounds[1]>h: raise ValueError('text overflow: '+e['text'])
            d.multiline_text((x-bounds[0],y-bounds[1]),e['text'],font=font,fill=e['color'],spacing=4)
        if opacity<1: layer.putalpha(layer.getchannel('A').point(lambda v:round(v*opacity)))
        im.alpha_composite(layer)
    if t is not None and c.get('transition')=='fade-through-background':
        q=min(1,t/.3,max(0,(c['seconds']-t)/.3)); im=Image.blend(Image.new('RGBA',(W,H),c['background']),im,q)
    return im.convert('RGB')

def render(s,out,asset_root=ROOT):
    from cinematic import compile_canonical,render_video
    s=compile_canonical(s); validate(s); assets={a["id"]:asset_path(asset_root,a["path"]) for a in s["assets"] if "path" in a}; out.mkdir(parents=True,exist_ok=True); results=[]
    # Refuse ambiguous output filenames and accidental overwrite.
    names=[f"{o['id']}-{c['beat']}.png" for o in s['outputs'] if o['format']=='png' for c in o['compositions']]+[f"{o['id']}.{o['format']}" for o in s['outputs'] if o['format']!='png']
    if len(names)!=len(set(names)) or any((out/n).exists() for n in names): raise ValueError('output collision; use a fresh directory')
    for o in s['outputs']:
        W,H=o['width'],o['height']; ident=o['id']; fmt=o['format']
        if fmt=='mp4' and ('fps' in o or 'audio' in s or any('camera' in c or 'transition_in' in c or 'transition_out' in c or any('keyframes' in e for e in c['elements']) for c in o['compositions'])):
            results.extend(render_video(o,s,out,assets,asset_root)); continue
        # Validate the fully revealed composition before producing any output for this profile.
        for c in o['compositions']: frame(o,c,assets=assets)
        if fmt=='png':
            for c in o['compositions']:
                p=out/f"{ident}-{c['beat']}.png"; frame(o,c,assets=assets).save(p); results.append(p.name)
        elif fmt=='pptx':
            from pptx import Presentation
            from pptx.util import Inches,Pt
            from pptx.enum.shapes import MSO_SHAPE
            from pptx.dml.color import RGBColor
            r=Presentation(); r.slide_width=Inches(10); r.slide_height=Inches(10*H/W)
            rgb=lambda v:RGBColor.from_string(v[1:])
            for c in o['compositions']:
                sl=r.slides.add_slide(r.slide_layouts[6]); sl.background.fill.solid(); sl.background.fill.fore_color.rgb=rgb(c['background'])
                for e in c['elements']:
                    x,y,w,h=e['box']; box=[int(v*k) for v,k in zip((x,y,w,h),(r.slide_width,r.slide_height,r.slide_width,r.slide_height))]
                    if e['kind']=='text':
                        sh=sl.shapes.add_textbox(*box); tf=sh.text_frame; tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0; tf.word_wrap=False; tf.text=e['text']
                        for p in tf.paragraphs:
                            p.font.name='DejaVu Sans'; p.font.size=Pt(e['font']*min(W,H)/W*720); p.font.color.rgb=rgb(e['color'])
                    elif e['kind']=='image':
                        from io import BytesIO
                        b=BytesIO(); image_layer(assets[e['asset']],max(1,round(w*W)),max(1,round(h*H)),e.get('fit','contain')).save(b,format='PNG'); b.seek(0); sl.shapes.add_picture(b,*box)
                    elif e['kind']=='line':
                        from pptx.enum.shapes import MSO_CONNECTOR
                        sh=sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,box[0],box[1],box[0]+box[2],box[1]+box[3]); sh.line.color.rgb=rgb(e['color']); sh.line.width=Pt(e.get('stroke',.006)*min(W,H)/W*720)
                    else:
                        sh=sl.shapes.add_shape(MSO_SHAPE.RECTANGLE if e['kind']=='rect' else MSO_SHAPE.OVAL,*box); sh.fill.solid(); sh.fill.fore_color.rgb=rgb(e['color']); sh.line.fill.background()
            p=out/f'{ident}.pptx'; r.save(p); results.append(p.name)
        else:
            p=out/f'{ident}.mp4'; fps=12
            with tempfile.TemporaryDirectory() as d:
                n=0
                for c in o['compositions']:
                    for i in range(round(c['seconds']*fps)):
                        frame(o,c,i/fps,assets).save(Path(d)/f'{n:06d}.png'); n+=1
                subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(fps),'-i',str(Path(d)/'%06d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(p)],check=True,timeout=120,capture_output=True)
            results.append(p.name)
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['probe','validate','render']); p.add_argument('spec',nargs='?',type=Path); p.add_argument('--asset-root',type=Path,default=None,help='Approved asset directory; paths in spec are relative to this root (default: spec directory)'); p.add_argument('--out',type=Path,default=Path('out')); a=p.parse_args()
    if a.action=='probe': print(json.dumps(probe(),indent=2))
    elif a.spec is None: p.error('spec required')
    else:
        s=json.loads(a.spec.read_text()); print(json.dumps(validate(s) if a.action=='validate' else render(s,a.out,a.asset_root or a.spec.parent),indent=2))
