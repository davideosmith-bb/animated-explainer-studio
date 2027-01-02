"""Build a single offline quantity explorer from a reviewed AES control specification."""
from pathlib import Path
from html.parser import HTMLParser
import argparse, hashlib, html, json, re, tempfile
from xml.etree import ElementTree

HERE=Path(__file__).resolve().parent
VERSION='1.5.0'
# The diagrams and starter frames were reviewed for exactly these grids.
GRIDS={'wheels':(0,100,1,0),'shadow':(45,63.4,0.1,45)}
NUMBERS=('min','max','step','start')


def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError('Repeated JSON key')
    return dict(pairs)


def invalid(value):
    raise ValueError('Invalid number '+value)


def read(raw):
    return json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique,parse_constant=invalid)


def literal(obj):
    return json.dumps(obj,allow_nan=False).replace('<',r'\u003c')


def grid(domain):
    if not isinstance(domain,dict) or set(domain)!={'model',*NUMBERS}:
        raise ValueError('Expected model, min, max, step and start')
    name=domain['model']
    if not isinstance(name,str) or not re.fullmatch('[a-z][a-z0-9_-]{0,47}',name) or name in GRIDS:
        raise ValueError('Choose a distinct model ID')
    values=tuple(domain[k] for k in NUMBERS)
    if any(type(x) not in (int,float) or not abs(x)<=1000000 or round(x,8)!=x for x in values):
        raise ValueError('Use quantities within ±1000000 and at most eight decimal places')
    low,high,step,start=values
    if not low<=start<=high or high<=low or step<=0:
        raise ValueError('Invalid range or starting position')
    from decimal import Decimal
    lo,hi,inc,pos=map(lambda x:Decimal(str(x)),values)
    if (hi-lo)%inc or (pos-lo)%inc or (hi-lo)/inc>10000:
        raise ValueError('Expected aligned grid with at most 10000 intervals')
    return {name:values}


def validate(spec,grids=GRIDS):
    keys={'model','title','label','why','explanation','presets',*NUMBERS}
    if type(spec)!=dict or set(spec)!=keys:
        raise ValueError('Expected '+', '.join(sorted(keys)))
    name=spec['model']
    if type(name)!=str or name not in grids:
        raise ValueError('Select a reviewed model')
    if any(type(spec[k]) not in (int,float) for k in NUMBERS) or tuple(spec[k] for k in NUMBERS)!=grids[name]:
        raise ValueError('Use the reviewed grid and starting value for '+name)
    def text(s):
        return isinstance(s,str) and s.isprintable() and bool(s.strip())
    notes=spec['explanation']
    if not (isinstance(notes,list) and len(notes)==2 and all(text(x) for x in
            [spec['title'],spec['label'],spec['why'],*notes])):
        raise ValueError('Supply viewer labels and two fallback paragraphs')
    choices=spec['presets']
    if type(choices)!=list or not 1<=len(choices)<=6:
        raise ValueError('Supply one to six presets')
    labels=set()
    for pair in choices:
        if type(pair)!=list or len(pair)!=2 or not text(pair[0]) or pair[0].strip().casefold() in labels:
            raise ValueError('Each preset needs a distinct name and a value')
        labels.add(pair[0].strip().casefold())
        v=pair[1]
        if type(v) not in (int,float) or not spec['min']<=v<=spec['max']:
            raise ValueError('Preset outside supported range')
        steps=(v-spec['min'])/spec['step']
        if abs(steps-round(steps))>1e-9:
            raise ValueError('Preset outside supported grid')
    if not any(v==spec['start'] for _,v in choices):
        raise ValueError('Include a way back to the starting value')
    return name


class Drawing(HTMLParser):
    """Read the native-template first plain script. No playback code is imported."""
    def __init__(self):
        super().__init__()
        self.state='before'
        self.body=''

    def handle_starttag(self,tag,attrs):
        if tag=='script' and self.state=='before':
            if attrs:
                raise ValueError('Expected a plain first script')
            self.state='reading'

    def handle_endtag(self,tag):
        if tag=='script' and self.state=='reading':
            self.state='done'

    def handle_data(self,data):
        if self.state=='reading':
            self.body+=data


def shadow(raw,template):
    data=read(raw)
    scenes=data.get('scenes',[])
    if (len(scenes)!=2 or any(type(s)!=dict for s in scenes)
        or [(s.get('id'),s.get('duration'),s.get('from'),s.get('to')) for s in scenes]
        !=[('low',5,45,45),('high',5,45,63.43494882292201)]):
        raise ValueError('Review changed shadow motion before adapting the model')
    scenes[1]['title']='Changing shadows'
    script=Drawing()
    script.feed(template.decode())
    script.close()
    if script.state!='done' or script.body.count('__AES_DATA__')!=1:
        raise ValueError('Expected the native drawing and its data slot')
    return script.body.replace('__AES_DATA__',literal(data))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def build(src,out,reviewed_model=None):
    if out.exists() or out.is_symlink():
        raise FileExistsError('Choose a fresh output directory')
    paths={}
    raw={}
    def get(key,path):
        if path.is_symlink() or not path.is_file():
            raise ValueError('Missing regular file '+key)
        paths[key]=path
        raw[key]=path.read_bytes()
        return raw[key]
    spec=read(get('control.json',src))
    if reviewed_model is None:
        name=validate(spec)
    else:
        if reviewed_model.is_symlink() or not reviewed_model.is_dir():
            raise ValueError('Expected a reviewed local model directory')
        domain=read(get('domain.json',reviewed_model/'domain.json'))
        name=validate(spec,grid(domain))
    def local(key):
        return get(key,HERE/key).decode()
    if reviewed_model is not None:
        drawing=get('drawing.js',reviewed_model/'drawing.js').decode()
        sample=get('sample.js',reviewed_model/'sample.js').decode()
        still=get('start.svg',reviewed_model/'start.svg').decode()
    elif name=='shadow':
        root=HERE.parent/'v15-interactive'/'shadow'
        drawing=shadow(get('source.json',root/'source.json'),get('template.html',root/'template.html'))
    else:
        drawing=local('wheel-frame.js')
    if reviewed_model is None:
        sample=local(name+'.js')
        still=local(name+'.svg')
    controller=local('controller.js')
    if ('function frame(' not in drawing or 'function sample(' not in sample
            or not controller.strip() or re.search(r'</script',drawing+sample+controller,re.I)):
        raise ValueError('Check the trusted local drawing, projection and controller')
    opts={k:spec[k] for k in (*NUMBERS,'presets')}
    app=drawing+'\n'+sample+'\nconst model=Object.assign('+literal(opts)+',{sample});'
    if ElementTree.fromstring(still).tag!='{http://www.w3.org/2000/svg}svg':
        raise ValueError('Expected a static SVG')
    vals={k:html.escape(spec[k]) for k in ('title','label','why')}
    vals.update(a=html.escape(spec['explanation'][0]),b=html.escape(spec['explanation'][1]),
                static=still,app=app,controller=controller)
    shell=local('control.html')
    if any(shell.count('__'+key+'__')!=(2 if key=='title' else 1) for key in vals):
        raise ValueError('Check the control shell slots')
    rendered=re.sub('__([a-z]+)__',lambda m:vals[m[1]],shell).encode()
    record=dict(schema='aes.control/1',version=VERSION,model=name,route='reviewed-local' if reviewed_model else 'bundled',
                inputs={k:sha(v) for k,v in raw.items()},output=sha(rendered))
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)/'build'
        stage.mkdir()
        (stage/'index.html').write_bytes(rendered)
        (stage/'control.json').write_bytes(raw['control.json'])
        (stage/'record.json').write_text(json.dumps(record,indent=2),encoding='utf8')
        if any(p.is_symlink() or p.read_bytes()!=raw[k] for k,p in paths.items()):
            raise ValueError('Inputs changed. Retry from stable files.')
        if out.exists() or out.is_symlink():
            raise FileExistsError('Destination appeared during build')
        stage.rename(out)
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--reviewed-model',type=Path,help='Explicit directory of locally reviewed drawing and model code')
    args=parser.parse_args()
    try:
        print(json.dumps(build(args.source,args.out,args.reviewed_model),indent=2))
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ElementTree.ParseError) as error:
        parser.error(str(error))
