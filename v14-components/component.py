"""AES private component exporter. Use reviewed local templates only."""
from pathlib import Path
from decimal import Decimal
import math, shutil, argparse, base64, hashlib, html, json, subprocess, sys, tempfile, time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from portable_production import asset_path

def adapter_version():
    manifest=json.loads((Path(__file__).resolve().parents[1]/'manifest.json').read_text(encoding='utf8'))
    version=manifest['version']
    if [c['version'] for c in manifest['components'] if c['name']=='presentation-web-adapter']!=[version]:
        raise ValueError('Adapter version mismatch in manifest')
    return version

def sha(b):
    return hashlib.sha256(b).hexdigest()

def select(rows, ids):
    keys=[r['id'] for r in rows]
    if not keys or len(keys)!=len(set(keys)) or not all(isinstance(k,str) and k.strip() for k in keys):
        raise ValueError('Expected unique, nonempty scene IDs')
    if ids is None:
        return rows
    chosen=[r for r in rows if r['id'] in ids]
    if not ids or [r['id'] for r in chosen]!=ids:
        raise ValueError('Use known, distinct IDs in story order')
    return chosen

def subset(data, ids, variant):
    """Use existing strict renderer without weakening its whole-story invariant."""
    from cinematic import compile_canonical
    from portable_production import validate
    if data.get('audio'):
        raise ValueError('Retiming audio needs manual review')
    from jsonschema.exceptions import ValidationError
    try:
        validate(data)
    except (ValidationError,AttributeError,IndexError,TypeError,KeyError) as exc:
        raise ValueError('Invalid legacy source. Check beats, output profiles and assets.') from exc
    s=compile_canonical(data)
    s['beats']=select(s['beats'],ids)
    wanted=[b['id'] for b in s['beats']]
    output,=select(s['outputs'],[variant])
    s['outputs']=[output]
    comp=[c for c in output['compositions'] if c['beat'] in wanted]
    output['compositions']=comp
    cursor=0
    starts={}
    for c in comp:
        starts[c['beat']]=cursor
        cursor+=c.get('seconds',0)
    if 'cues' in s:
        cues=[dict(c,time=starts[c['beat']]) for c in s.pop('cues') if c['beat'] in wanted and cursor]
        if cues:
            s['cues']=cues
    used={e['asset'] for c in comp for e in c['elements'] if 'asset' in e}
    s['assets']=[a for a in s['assets'] if a['id'] in used]
    validate(s)
    return s

def checked_asset(root, name):
    if not isinstance(name,str) or any(c in name for c in ('\\',':')) or any(k in ('','.','..') for k in name.split('/')):
        raise ValueError('Require a portable relative asset path')
    return asset_path(root,name)

def summary_text(row):
    text=row.get('fallback',row['description'])
    if 'split_summary' not in row:
        return text
    split=row['split_summary']
    if not isinstance(split,dict):
        raise ValueError('Expected split summary object')
    labels=split.get('labels')
    unit=split.get('unit','')
    if not isinstance(labels,list) or len(labels)!=3 or not all(isinstance(k,str) and k.strip() for k in labels) or not isinstance(unit,str):
        raise ValueError('Supply three split labels and a unit string')
    values=[row.get(split.get(k)) for k in ('total','part')]
    if not all(type(v) in (int,float) and 0<=v<=9999.99 and Decimal(str(v))==Decimal(str(v)).quantize(Decimal('.01')) for v in values):
        raise ValueError('Expected amounts from 0 to 9999.99 with at most two decimal places')
    total,part=map(lambda x:Decimal(str(x)),values)
    if total<=0 or part>total:
        raise ValueError('Split requires a positive total covering the part')
    return text+' '+' '.join(f'{label} {unit}{amount:.2f}.' for label,amount in zip(labels,[total,part,total-part]))

def unique_object(pairs):
    obj=dict(pairs)
    if len(obj)!=len(pairs):
        raise ValueError('Repeated JSON field')
    return obj

def finite(value):
    result=float(value)
    if not math.isfinite(result):
        raise ValueError('Expected finite numbers')
    return result

def native(data, template, ids, root, hashes):
    for key in ('scenes','assets'):
        values=data.get(key,[])
        if not isinstance(values,list) or not all(isinstance(v,dict) and isinstance(v.get('id'),str) and v['id'].strip() for v in values):
            raise ValueError(key+' must be an array of objects with string IDs')
    if any(k in obj and obj[k] not in (None,[],{}) for obj in [data,*data['scenes']] for k in ('audio','narration','soundtrack')):

        raise ValueError('This adapter exports silent media. Review audio separately.')
    if not isinstance(data.get('title'),str) or not data['title'].strip():
        raise ValueError('Missing production title')
    rows=data['scenes']=select(data['scenes'],ids)
    if '<!-- AES:single-scene -->' in template and len(rows)!=1:
        raise ValueError('This template renders one scene. Select one ID or supply a sequence template.')
    for r in rows:
        if any(not isinstance(r.get(k),str) or not r[k].strip() for k in ('title','description')):
            raise ValueError('Every scene needs a title and description')
        if not isinstance(r.get('asset_ids',[]),list) or not all(isinstance(k,str) and k for k in r.get('asset_ids',[])):
            raise ValueError('Expected a list of asset IDs')
        if 'fallback' in r and (not isinstance(r['fallback'],str) or not r['fallback'].strip()):
            raise ValueError('Invalid fallback text')
        if type(r['duration']) not in (float,int) or not (0<r['duration']<=120):
            raise ValueError('Invalid duration')
    if sum(r['duration'] for r in rows)>120:
        raise ValueError('Use a shorter component')
    inventory={a['id']:a for a in data.get('assets',[])}
    needed={key for row in rows for key in row.get('asset_ids',[])}
    if len(inventory)!=len(data.get('assets',[])) or needed-set(inventory):
        raise ValueError('Duplicate asset or unresolved scene asset')
    if 'assets' in data:
        data['assets']=[a for k,a in inventory.items() if k in needed]
    for a in data.get('assets',[]):
        path=checked_asset(root,a['path'])
        if path.suffix.lower() not in ('.png','.jpeg','.jpg','.webp'):
            raise ValueError('Use a PNG, JPG or WebP asset')
        mime={'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'}[path.suffix.lower()]
        blob=path.read_bytes()
        hashes[a['path']]=sha(blob)
        a['src']='data:'+mime+';base64,'+base64.b64encode(blob).decode()
    if template.count('__AES_DATA__')!=1 or '__AES_FALLBACK__' not in template:
        raise ValueError('Template needs data and fallback slots')
    summary=html.escape(' '.join(r['title'].rstrip()+(' ' if r['title'].rstrip().endswith(('.', '!', '?', '…')) else '. ')+summary_text(r) for r in rows))
    payload=json.dumps(data,allow_nan=False).replace('<',r'\u003c')
    left,right=template.split('__AES_DATA__')
    return left.replace('__AES_FALLBACK__',summary)+payload+right.replace('__AES_FALLBACK__',summary)

def capture(out,duration,formats,width,height,fps):
    for program in (['node','ffmpeg'] if 'mp4' in formats else ['node']):
        if not shutil.which(program):
            raise RuntimeError('Missing '+program+'. Export web only or hand off to a capable host.')
    js=['node',str(Path(__file__).with_name('capture.cjs')),str(out),str(duration),str(width),str(height),str(fps),','.join(formats)]
    if 'mp4' not in formats:
        subprocess.run(js,check=True,timeout=90)
        return
    cmd=['ffmpeg','-v','error','-f','image2pipe','-framerate',str(fps),'-i','-','-an','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'video.mp4')]
    with subprocess.Popen(js,stdout=subprocess.PIPE) as proc:
        try:
            enc=subprocess.run(cmd,stdin=proc.stdout,timeout=600)
            proc.stdout.close()
            status=proc.wait(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
        if status or enc.returncode:
            raise RuntimeError('Frame rendering or encoding failed')

def run(source,out,ids=None,formats=('web',),variant=None,width=1280,height=720,fps=24):
    start=time.monotonic()
    if out.exists() or out.is_symlink():
        raise FileExistsError('Keep previous versions. Choose a new output directory.')
    if not formats or set(formats)-{'web','poster','mp4','subset'}:
        raise ValueError('Unsupported format')
    if any(v%2 or not 64<=v<=4096 for v in (width,height)) or not 1<=fps<=60:
        raise ValueError('Use even dimensions 64–4096, fps 1–60')
    raw=source.read_bytes()
    data=json.loads(raw,object_pairs_hook=unique_object,parse_constant=finite,parse_float=finite)
    if not isinstance(data,dict):
        raise ValueError('Expected a production object')
    if 'subset' not in formats and (variant or 'scenes' not in data):
        raise ValueError('For portable beats use --formats subset --variant OUTPUT. Native export needs scene artwork.')
    hashes={source.name:sha(raw)}
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work=Path(tmp)/'build'
        work.mkdir()
        if 'subset' in formats:
            if set(formats)!={'subset'} or not variant:
                raise ValueError('Choose only subset and supply a legacy output ID via --variant')
            sub=subset(data,ids,variant)
            for a in sub['assets']:
                original=checked_asset(source.parent,a['path'])
                if Path(a['path']).parts[0].casefold() in ('subset.json','build.json'):
                    raise ValueError('Reserved asset location')
                target=work/a['path']
                target.parent.mkdir(parents=True,exist_ok=True)
                blob=original.read_bytes()
                hashes[a['path']]=sha(blob)
                target.write_bytes(blob)
            (work/'subset.json').write_text(json.dumps(sub,indent=2))
            meta={'variant':variant,'ids':[b['id'] for b in sub['beats']]}
        else:
            if source.with_name('template.html').is_symlink():
                raise ValueError('Use a reviewed local template file')
            template=source.with_name('template.html').read_bytes()
            hashes['template.html']=sha(template)
            markup=native(data,template.decode(),ids,source.parent,hashes)
            index=work/'index.html'
            index.write_text(markup,encoding='utf8')
            duration=sum(r['duration'] for r in data['scenes'])
            meta={'seconds':duration,'ids':[r['id'] for r in data['scenes']]}
            if set(formats)&{'mp4','poster'}:
                capture(work,duration,formats,width,height,fps)
                meta.update(width=width,height=height,fps=fps)
            if 'web' in formats:
                title=html.escape(data['title'])
                embed=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>body{{max-width:64rem;margin:4% auto;padding:0 1rem;font:1.1rem/1.5 system-ui;color:#183453}}iframe{{width:100%;height:calc(min(57vw,37rem) + 9rem);border:0}}@media(max-width:720px){{iframe{{height:calc(149vw + 8rem)}}}}</style>
<main><h1>{title}</h1><iframe title="{title}" src="index.html" sandbox="allow-scripts"></iframe><p><a href="index.html">Open the animation on its own</a></p></main></html>'''
                (work/'embed.html').write_text(embed,encoding='utf8')
            else:
                index.unlink()
        for name,digest in hashes.items():
            if sha((source.parent/name).read_bytes())!=digest:
                raise ValueError('Input changed while building. Retry with a stable source snapshot.')
        meta.update(schema='aes.component-build/1',adapter=adapter_version(),source=hashes,formats=formats,elapsed_seconds=round(time.monotonic()-start,3),
                    artifacts={p.relative_to(work).as_posix():sha(p.read_bytes()) for p in sorted(work.rglob('*')) if p.is_file()})
        (work/'build.json').write_text(json.dumps(meta,indent=2))
        if out.exists() or out.is_symlink():
            raise FileExistsError('Destination appeared during export. Choose another path.')
        work.rename(out)
        return meta

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--ids',nargs='+')
    parser.add_argument('--formats',nargs='+',default=['web'])
    parser.add_argument('--variant')
    for k,v in [('width',1280),('height',720),('fps',24)]:
        parser.add_argument('--'+k,type=int,default=v)
    try:
        print(json.dumps(run(**vars(parser.parse_args())),indent=2))
    except (ValueError,OSError,RuntimeError,TypeError,KeyError,subprocess.SubprocessError) as exc:
        parser.error(str(exc))
