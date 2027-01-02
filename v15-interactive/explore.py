"""Optional step or article view for reviewed AES native drawings. Keep the linear export."""
import sys, json, html, re, tempfile, shutil, argparse
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v14-components'))
import component as c

def read(raw):
    return json.loads(raw,object_pairs_hook=c.unique_object,parse_float=c.finite,parse_constant=c.finite)

def timeline(rows,items):
    if not isinstance(items,list) or len(items)<2:raise ValueError('Provide at least two steps')
    bounds={}
    clock=0
    for r in rows:
        if r['id'] in bounds:raise ValueError('Duplicate scene')
        bounds[r['id']]=(clock,r['duration'])
        clock+=r['duration']
    keys={'id','scene','at','title','observation','question','answer'}
    states=[]; ids=set()
    for s in items:
        if not isinstance(s,dict) or set(s)!=keys or not all(isinstance(s[k],str) and s[k].strip() for k in keys-{'at'}):
            raise ValueError('Check step fields and nonempty text')
        if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',s['id']) or s['id'] in ids:raise ValueError('Check unique step IDs')
        ids.add(s['id'])
        if s['scene'] not in bounds:raise ValueError('Unknown scene')
        start,d=bounds[s['scene']]
        if type(s['at']) not in (int,float) or not 0<=s['at']<d:raise ValueError('Step outside scene')
        t=start+s['at']
        if states and states[-1]['time']>=t:raise ValueError('Use increasing step times')
        if states and states[-1]['scene']==s['scene']:start=(states[-1]['time']+t)/2
        states.append(dict(s,time=t,start=start))
    if {s['scene'] for s in states}!=set(bounds):raise ValueError('Cover every scene for linear playback')
    return states

VIEWS={'steps':'player.html','article':'article.html'}

def render(data,items,linear,label,shell):
    """Reuse a validated, reviewed linear drawing with a bundled presentation."""
    states=timeline(data['scenes'],items)
    match=re.search(r'<script>(.*?)</script>',linear,re.S|re.I)
    if not match or not re.search(r'function\s+frame\s*\(',match[1]):raise ValueError('Use a reviewed first script with a frame function')
    e=html.escape
    opts=''.join(f'<option value="{s["id"]}">{i}. {e(s["title"])}</option>' for i,s in enumerate(states,1))
    text=''.join('<h3>'+e(s['title'])+'</h3><p>'+e(s['observation'])+'</p><p><strong>'+e(s['question'])+'</strong> '+e(s['answer'])+'</p>' for s in states)
    values=dict(title=e(data['title']),label=e(label),text=text,options=opts,drawing=match[1],duration=str(sum(r['duration'] for r in data['scenes'])),states=json.dumps(states,allow_nan=False).replace('<',r'\u003c'))
    rendered=re.sub('@('+'|'.join(values)+')',lambda m:values[m[1]],shell.decode())
    return rendered,states

def build(src,steps,out,label='Illustrative example',movie=False,*,view='steps'):
    if view not in VIEWS:raise ValueError('Choose steps or article')
    if out.exists() or out.is_symlink():raise FileExistsError('Choose a fresh destination')
    if not label.strip():raise ValueError('Supply a viewer-facing context label')
    template=src.with_name('template.html')
    paths=[src,steps,template,here/VIEWS[view]]
    raw=[p.read_bytes() for p in paths]
    data=read(raw[0])
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/'build';stage.mkdir()
        meta=c.run(src,stage/'linear',formats=['web','mp4','poster'] if movie else ['web'])
        if meta['source'][src.name]!=c.sha(raw[0]) or meta['source']['template.html']!=c.sha(raw[2]):raise ValueError('Source changed during build')
        rendered,states=render(data,read(raw[1]),(stage/'linear/index.html').read_text(encoding='utf-8'),label,raw[3])
        (stage/'index.html').write_text(rendered,encoding='utf-8')
        (stage/'states.json').write_bytes(raw[1])
        ledger=dict(view=view,schema='aes.explore/1',version=c.adapter_version(),label=label,source=meta['source'],states=c.sha(raw[1]),player=c.sha(raw[3]),output=c.sha(rendered.encode()),stops=[(s['id'],s['time']) for s in states])
        (stage/'record.json').write_text(json.dumps(ledger,indent=2))
        if out.exists() or out.is_symlink() or any(p.read_bytes()!=b for p,b in zip(paths,raw)):raise ValueError('Inputs or destination changed')
        stage.rename(out)
        return ledger

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ['source','states','out']:parser.add_argument(key,type=Path)
    parser.add_argument('--label',required=True)
    parser.add_argument('--movie',action='store_true')
    parser.add_argument('--view',choices=tuple(VIEWS),default='steps')
    a=parser.parse_args()
    try: print(json.dumps(build(a.source,a.states,a.out,a.label,a.movie,view=a.view),indent=2))
    except (OSError,ValueError,TypeError,RuntimeError,KeyError) as error:parser.error(str(error))
