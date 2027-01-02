"""Build a self-contained greeting using only trusted, reviewed local art."""
import argparse,html,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ART=('island','lantern','clock')
def build(name,out,from_name='',override=None):
    if name not in ART: raise ValueError('Unknown design')
    s=json.loads((HERE/'stories.json').read_text(encoding='utf8'))[name]
    if override:
        fields=json.loads(override.read_text(encoding='utf8'))
        if not isinstance(fields,dict) or set(fields)-{'title','prompt','message','duration'}:raise ValueError('Unexpected settings')
        s.update(fields)
    for k,n in [('title',40),('prompt',30),('message',68)]:
        if not isinstance(s[k],str) or not 0<len(s[k].strip())<=n:raise ValueError(k)
    if type(s['duration'])!=int or not 500<=s['duration']<=20000:raise ValueError('duration')
    if from_name and (len(from_name)>28 or not from_name[0].isalnum() or any(not(ch.isalnum() or ch in " .’'&-") for ch in from_name)):raise ValueError('Invalid sender')
    s['id']=name
    def read(f):return (HERE/f).read_text(encoding='utf8')
    p={k.upper():html.escape(s[k]) for k in ['title','prompt','message','accent','back']}
    p.update(DRAW=read(name+'.js'),RUNTIME=read('runtime.js'),SENDER=read('sender.js'),CONFIG=json.dumps(s).replace('<',r'\u003c'))
    base=read('card.html').replace('data-sender=""','data-sender="'+html.escape(from_name)+'"',1)
    result=re.sub('@@([A-Z]+)@@',lambda m:p[m[1]],base)
    with out.open('x',encoding='utf8') as f:f.write(result)
if __name__=='__main__':
    c=argparse.ArgumentParser()
    c.add_argument('design',choices=ART)
    c.add_argument('destination',type=Path)
    c.add_argument('--sender',default='')
    c.add_argument('--copy',type=Path)
    a=c.parse_args()
    build(a.design,a.destination,a.sender,a.copy)
