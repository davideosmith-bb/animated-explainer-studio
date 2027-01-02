"""AES local campus example. Use authorised fictional snapshots only."""
from pathlib import Path
from fractions import Fraction
from datetime import date
import argparse,csv,json,sys,tempfile,hashlib,re,subprocess,shutil,io
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v14-components'))
import component
VERSION='1.5.0'
fields=['month','room','used','available']

def mapping(options=()):
    """Return a one-to-one canonical-to-input map."""
    names = dict(zip(fields,fields))
    seen = set()
    for item in options:
        key,sep,label = item.partition('=')
        if (not sep or key not in names or key in seen or not label.strip()
                or not label.isprintable() or len(label)>100):
            raise ValueError('Map each canonical field once using --map field=Header')
        names[key]=label
        seen.add(key)
    if len(set(names.values()))!=len(fields):
        raise ValueError('Column mapping must be one-to-one')
    return names

def provenance(source,as_of):
    if source is None and as_of is None:
        return {'source':'Fictional campus','as_of':None,'fictional':True}
    if not (isinstance(source,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._-]{0,17}',source)
            and source==source.strip() and isinstance(as_of,str)
            and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',as_of)):
        raise ValueError('Supply --source (short credit, 1–18 characters) and --as-of YYYY-MM-DD together')
    date.fromisoformat(as_of)
    return {'source':source,'as_of':as_of,'fictional':True}

def parse(raw,ext,columns=()):
    names=mapping(columns)
    expected=set(names.values())
    ext=ext.lower()
    text=raw.decode('utf-8-sig')
    if ext=='.csv':
        reader=csv.DictReader(io.StringIO(text),strict=True)
        if len(reader.fieldnames or [])!=len(fields) or set(reader.fieldnames)!=expected:
            raise ValueError('Expected columns '+','.join(names.values()))
        rows=list(reader)
    elif ext=='.json':
        rows=json.loads(text,object_pairs_hook=component.unique_object,parse_constant=component.finite)
    else: raise ValueError('Use .csv or .json')
    if type(rows)!=list or not 2<=len(rows)<=6: raise ValueError('This comparison requires 2–6 rooms')
    seen=set()
    for i,r in enumerate(rows,1):
        def check(condition,msg):
            if not condition: raise ValueError(f'Record {i} — {msg}')
        check(type(r)==dict and set(r)==expected,'expected '+','.join(names.values()))
        rows[i-1]=r={k:r[v] for k,v in names.items()}
        check(type(r['month'])==str and re.fullmatch(r'[0-9]{4}-[0-9]{2}',r['month']),'use YYYY-MM')
        date.fromisoformat(r['month']+'-01')
        check(r['month']==rows[0]['month'],'mixed periods')
        name=r['room']
        check(type(name)==str and re.fullmatch('[A-Za-z][A-Za-z0-9 -]{0,15}',name) and name.strip()==name and '  ' not in name,'use a short room name (up to 16 Latin letters, digits, spaces or hyphens)')
        check(name.lower() not in seen,'duplicate room')
        seen.add(name.lower())
        for k in ('used','available'):
            x=r[k]
            check(type(x)==int or (ext=='.csv' and type(x)==str and re.fullmatch('[0-9]{1,3}',x)),k+' must be whole hours')
            r[k]=int(x)
        import calendar
        days=calendar.monthrange(*map(int,r['month'].split('-')))[1]
        check(0<=r['used']<=r['available']<=24*days and r['available']>0,'check hours and monthly capacity')
    return rows
def rate(r): return Fraction(r['used'],r['available'])
def derive(rows):
    rows=sorted((dict(r) for r in rows),key=lambda x:(-rate(x),x['room']))
    # Never render two distinct rates as a tie. Round exact fractions, including halfway cases.
    def display(r,places):
        scale=10**places
        number=round(rate(r)*100*scale)
        return f"{number//scale}.{number%scale:0{places}d}%"
    unique=len(set(map(rate,rows)))
    places=next(n for n in range(1,5) if len({display(r,n) for r in rows})==unique)
    for r in rows: r['pct']=display(r,places)
    hours=sorted(rows,key=lambda x:(-x['used'],x['room']))
    def lead(items,key):
        names=[r['room'] for r in items if key(r)==key(items[0])]
        return names
    a,b=lead(rows,rate),lead(hours,lambda x:x['used'])
    def caption(names):
        return names[0] if len(names)==1 else f'{len(names)} rooms tied'
    def identify(names):
        return names[0] if len(names)==1 else ', '.join(names[:-1])+' and '+names[-1]+' tied'
    claims=[f"Highest share of available time — {identify(a)} ({rows[0]['pct']}).",f"Most time in use — {identify(b)} ({hours[0]['used']} h)."]
    if hours[0]['used']==0: claims=['No recorded use in any listed room.', 'All shares and hours are zero.']
    return dict(month=rows[0]['month'],rows=rows,hours=hours,leaders=[caption(a),caption(b)],leaderRooms=[a,b],precision=places,axis=((hours[0]['used']+19)//20 or 1)*20,
                claims=claims)
def review(prev,data):
    a,b=[{r['room']:r for r in x['rows']} for x in (prev,data)]
    flags=[]
    if a.keys()!=b.keys(): flags.append('Room list changed. Withhold aggregate trends.')
    for key in ['rows','hours']:
        if [r['room'] for r in prev[key] if r['room'] in b]!=[r['room'] for r in data[key] if r['room'] in a]: flags.append(('Share' if key=='rows' else 'Hours')+' ranking changed')
        def ties(items):
            groups={}
            for r in items:
                if r['room'] in a and r['room'] in b:
                    groups.setdefault(rate(r) if key=='rows' else r['used'],[]).append(r['room'])
            return {tuple(sorted(g)) for g in groups.values() if len(g)>1}
        if ties(prev[key])!=ties(data[key]): flags.append(('Share' if key=='rows' else 'Hours')+' tie membership changed')
    if prev['leaderRooms']!=data['leaderRooms']: flags.append('Replace earlier leader claims.')
    for k in sorted(a.keys() & b.keys()):
        if a[k]['available']!=b[k]['available']: flags.append(k+' capacity changed')
        if (rate(a[k])>=Fraction(4,5))!=(rate(b[k])>=Fraction(4,5)): flags.append(k+' crossed the illustrative 80% threshold')
    if data['hours'][0]['used']==0: flags.append('All rooms show zero use. Confirm observation coverage.')
    if data['precision']>1: flags.append('Close rates. Check rounding and label legibility.')
    if data['month']<=prev['month']: flags.append('Same or earlier period. Withhold trend.')
    return flags
def reversals(first,prev,data):
    if not first['month']<prev['month']<data['month']:
        return ['Periods out of sequence. Withhold trend.']
    maps=[{r['room']:r for r in x['rows']} for x in (first,prev,data)]
    common=set.intersection(*(set(m) for m in maps))
    flags=[]
    for room in sorted(set.union(*(set(m) for m in maps))):
        if room not in common:
            flags.append(room+' lacks three observations. Withhold trend.')
            continue
        a,b,c=(m[room] for m in maps)
        if len({r['available'] for r in (a,b,c)})!=1:
            flags.append(room+' capacity changed across periods. Withhold trend.')
            continue
        if (rate(b)-rate(a))*(rate(c)-rate(b))<0:
            flags.append(room+' share reversed direction across three snapshots. Review trend claims.')
    return flags
def write_article(w,production,attribution):
    sys.path.insert(0,str(here.parent/'v15-interactive'))
    try:
        import explore
    finally:
        sys.path.pop(0)
    row=production['scenes'][0]
    if row['id']!='rooms' or row['duration']!=6:raise ValueError('Review chart timing before article export')
    states=[]
    for i,(key,title,question) in enumerate([
        ('share','Share of the schedule','How is the share calculated?'),
        ('hours','Total hours used','Why count hours separately?')]):
        explanation=('Divide hours used by hours available for each room.' if not i else
                     'A room with a longer schedule can lead in hours even when another fills a larger share of its schedule.')
        figures=' '.join(f"{r['room']} used {r['used']} of {r['available']} hours ({r['pct']})." for r in row['hours' if i else 'rows'])
        states.append(dict(id=key,scene='rooms',at=2+3*i,title=title,observation=row['claims'][i],question=question,answer=explanation+' '+figures))
    shell=(explore.here/'article.html').read_bytes()
    markup,_=explore.render(production,states,(w/'delivery/index.html').read_text(encoding='utf-8'),
        'Fictional campus · '+row['month']+' · '+attribution,shell)
    (w/'article.html').write_text(markup,encoding='utf-8')
    (w/'states.json').write_text(json.dumps(states,indent=2))
    (w/'article-build.json').write_text(json.dumps(dict(player=component.sha(shell),view='article',version=VERSION),indent=2))

def build(src,out,old=None,movie=False,earlier=None,*,columns=(),source=None,as_of=None,svg=False,article=False):
    credit=provenance(source,as_of)
    attribution=credit['source']+(' as of '+as_of if as_of else '')
    if out.exists() or out.is_symlink(): raise FileExistsError('Choose a fresh version')
    raw=src.read_bytes()
    data=derive(parse(raw,src.suffix,columns))
    flags=[]
    if old:
        prior=old.read_bytes()
        prev=derive(parse(prior,old.suffix,columns))
        flags=review(prev,data)
    if earlier:
        if not old: raise ValueError('--earlier requires --old')
        orig=earlier.read_bytes()
        flags.extend(reversals(derive(parse(orig,earlier.suffix,columns)),prev,data))
    title='Which room was busiest?'
    fallback='Fictional data for '+data['month']+'. Source — '+attribution+'. '+' '.join(data['claims'])+' '+' '.join(f"{r['room']} used {r['used']} of {r['available']} available hours ({r['pct']})." for r in data['rows'])
    production=dict(title=title,scenes=[dict(provenance=credit,id='rooms',title=title,duration=6,description=fallback,fallback=fallback,**data)])
    if svg and not shutil.which('node'):
        raise ValueError('SVG capture requires Node. Omit --svg for web output.')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        w=Path(d)/'stage'
        w.mkdir()
        (w/('snapshot'+src.suffix)).write_bytes(raw)
        if old: (w/('previous'+old.suffix)).write_bytes(prior)
        if earlier: (w/('earlier'+earlier.suffix)).write_bytes(orig)
        (w/'source.json').write_text(json.dumps(production,indent=2))
        for n in ['template.html','campus.py']: shutil.copy(here/n,w/n)
        component.run(w/'source.json',w/'delivery',formats=['web','mp4','poster'] if movie else ['web'])
        if article:
            write_article(w,production,attribution)
        for name,sec in ([('share',2),('hours',6)] if svg else []):
            artwork=subprocess.check_output(['node','-e',"""const code=require('fs').readFileSync('delivery/index.html','utf8').split('<script>')[1].split('</script>')[0];process.stdout.write(Function(code+'\\nreturn frame('+process.argv[1]+',false)')())""",str(sec)],cwd=w,timeout=30)
            (w/(name+'.svg')).write_bytes(artwork)
        ledger=dict(version=VERSION,columns=mapping(columns),provenance=credit,period=data['month'],
                    formats=['web']+(['article'] if article else [])+(['svg'] if svg else [])+(['poster','mp4'] if movie else []),
                    source=src.name,earlier=earlier.name if earlier else None,prior=old.name if old else None,flags=flags,status='PRIVATE • review before reuse',method='used / available by room, rank exact fractions, display 1 to 4 decimals to separate distinct rates',sha256={str(p.relative_to(w)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(w.rglob('*')) if p.is_file()})
        (w/'record.json').write_text(json.dumps(ledger,indent=2))
        if out.exists() or out.is_symlink(): raise FileExistsError('Destination changed')
        for f,expected in [(src,raw),(old,prior if old else None),(earlier,orig if earlier else None)]:
            if f and f.read_bytes()!=expected: raise ValueError('Snapshot changed during rendering. Retry with stable input.')
        w.rename(out)
        print(ledger['status'],*flags,sep='\n')
        if article:
            print('Open article', (out/'article.html').resolve())
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('src',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--old',type=Path)
    cli.add_argument('--earlier',type=Path)
    cli.add_argument('--map',action='append',default=[],dest='columns',metavar='FIELD=HEADER')
    cli.add_argument('--source',help='short fictional source credit')
    cli.add_argument('--as-of',metavar='YYYY-MM-DD')
    cli.add_argument('--svg',action='store_true',help='also export static vector artwork using Node')
    cli.add_argument('--movie',action='store_true')
    cli.add_argument('--article',action='store_true',help='Add a scroll-driven explanation of both measures')
    a=cli.parse_args()
    try: build(a.src,a.out,a.old,a.movie,a.earlier,columns=a.columns,source=a.source,as_of=a.as_of,svg=a.svg,article=a.article)
    except Exception as e: cli.exit(1,f'Build stopped • {e}\n')
