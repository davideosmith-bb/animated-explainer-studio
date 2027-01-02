"""Pack a trusted local 16:9 movie and reviewed stops into offline HTML."""
import argparse,json,re,base64,math,html
from pathlib import Path
from urllib.parse import urlsplit
HERE=Path(__file__).resolve().parent
def validate(ch):
    if not isinstance(ch,list) or not ch:raise ValueError('Empty chapter list')
    def valid(v):return type(v) in (float,int) and math.isfinite(v) and v>=0
    prior=-1
    for i,c in enumerate(ch):
        if not isinstance(c,dict) or not valid(c.get('start')) or c['start']<=prior or (not i and c['start']!=0):raise ValueError('Chapter start')
        prior=c['start']
        if not isinstance(c.get('title'),str) or not c['title'].strip() or not isinstance(c.get('items'),list):raise ValueError('Title or items')
        for a in c['items']:
            if not isinstance(a,dict) or any(not isinstance(a.get(k),str) or not a[k].strip() for k in ['label','detail','url','source']):raise ValueError('Incomplete explanation')
            u=urlsplit(a['url'])
            if u.scheme!='https' or not u.hostname or u.username is not None:raise ValueError('HTTPS sources only')
            if any(not valid(a.get(k)) or a[k]>100 for k in ['x','y']):raise ValueError('Position')
            if not valid(a.get('at')) or a['at']<prior:raise ValueError('Frame precedes chapter')
            if 'until' in a and (not valid(a['until']) or a['until']<=a['at']):raise ValueError('Invalid marker window')
        if i and any(a['at']>=prior for a in ch[i-1]['items']):raise ValueError('Frame beyond chapter')
def scene_parts(ch,scene):
    links=[c for c in ch if 'explore' in c]
    if not links and scene is None:return '',''
    if len(links)!=1 or scene is None:raise ValueError('One interactive chapter and one trusted scene are required')
    c=links[0];meta=c['explore']
    if not isinstance(meta,dict) or any(not isinstance(meta.get(k),str) or not meta[k].strip() for k in ('title','invite')):raise ValueError('Scene description')
    keys=meta.get('keys')
    if not isinstance(keys,list) or not keys or len(keys)!=len(c['items']) or any(not isinstance(k,str) or not re.fullmatch('[a-z][a-z0-9-]{0,50}',k) for k in keys) or len(set(keys))!=len(keys):raise ValueError('Map one unique key to each item')
    fragment=scene.read_text(encoding='utf8')
    scripts='\n'.join(re.findall(r'<script\b[^>]*>(.*?)</script\s*>',fragment,re.S|re.I))
    if not re.search(r'window\.aesShow\s*=',scripts) or not re.search(r'window\.aesSelect\s*\(',scripts):raise ValueError('Missing drawing interface')
    read=lambda n:(HERE/n).read_text(encoding='utf8')
    return read('scene-shell.html').replace('%%FRAGMENT%%',fragment),read('exploration.js')+'\n'+read('connect.js')
def build(movie,chapters,out,title,subtitle='',alternate=None,poster=None,scene=None):
    ch=json.loads(chapters.read_text(encoding='utf8'))
    validate(ch)
    shell,js=scene_parts(ch,scene)
    def uri(f,types):
        mime=types[f.suffix.lower()]
        b=f.read_bytes()
        if not b:raise ValueError('Empty media')
        return 'data:'+mime+';base64,'+base64.b64encode(b).decode()
    types={'.webm':'video/webm','.mp4':'video/mp4'}
    media=''.join('<source type="'+types[f.suffix.lower()]+'" src="'+uri(f,types)+'">' for f in (movie,alternate) if f)
    pic='poster="'+uri(poster,{'.jpg':'image/jpeg','.png':'image/png'})+'"' if poster else ''
    notes=''.join('<h2>'+html.escape(c['title'])+'</h2>'+''.join('<p>'+html.escape(t['label']+' — '+t['detail'])+'</p>' for t in c['items']) for c in ch)
    params=dict(SCENE=shell,CONNECT=js,TITLE=html.escape(title),NOTE=html.escape(subtitle),MEDIA=media,POSTER=pic,NOTES=notes,DATA=json.dumps(ch).replace('<',r'\u003c'),JS=(HERE/'chapters.js').read_text(encoding='utf8'))
    payload=re.sub('@@([A-Z]+)@@',lambda m:params[m[1]],(HERE/'player.html').read_text(encoding='utf8'))
    with out.open('x',encoding='utf8') as f:f.write(payload)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for name in ('movie','chapters','out'):a.add_argument(name,type=Path)
    a.add_argument('--title',required=True);a.add_argument('--subtitle',default='')
    for name in ('alternate','poster','scene'):a.add_argument('--'+name,type=Path)
    build(**vars(a.parse_args()))
