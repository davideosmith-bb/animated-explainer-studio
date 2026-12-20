#!/usr/bin/env python3
"""Check renderer-emitted, projected, visible bounds (JSONL); no rendering or pixel inspection."""
import argparse, json, math, sys
from pathlib import Path


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def rect(v):
    return isinstance(v, list) and len(v) == 4 and all(num(x) for x in v) and v[0] < v[2] and v[1] < v[3]


def inside(a, b, pad=0, tol=0):
    return a[0] >= b[0] + pad - tol and a[1] >= b[1] + pad - tol and a[2] <= b[2] - pad + tol and a[3] <= b[3] - pad + tol


def overlap(a, b, tol):
    return min(a[2],b[2])-max(a[0],b[0])>tol and min(a[3],b[3])-max(a[1],b[1])>tol


def check(path):
    issues=[]; total=0; frames=0; elements=0; pair_checks=0; exclusions=set(); kinds=set(); seen=set()
    def issue(code, frame=None, ids=None, detail=''):
        nonlocal total
        total+=1
        if len(issues)<100:
            issues.append(dict(code=code, frame=frame, ids=ids or [], detail=detail))
    with open(path,encoding='utf-8') as f:
        first=json.loads(f.readline()); w=first['width']; h=first['height']; n=first['expected_frames']; margin=first.get('safe_margin',0.05); tol=first.get('tolerance_px',0.5)
        if first.get('type')!='layout_header' or not all(isinstance(x,int) and not isinstance(x,bool) and x>0 for x in [w,h,n]) or not num(margin) or not 0<=margin<0.5 or not num(tol) or not 0<=tol<=1:
            raise ValueError('Invalid layout header')
        canvas=[0,0,w,h]; safe=[w*margin,h*margin,w*(1-margin),h*(1-margin)]
        
        if 'safe_area' in first:
            a=first['safe_area']; vals=[a[k] for k in ('left','top','right','bottom')]
            if not all(num(v) and 0<=v<.5 for v in vals): raise ValueError('Invalid safe area')
            safe=[w*vals[0],h*vals[1],w*(1-vals[2]),h*(1-vals[3])]
        allowed=first.get('allowed_overlaps',[])
        for a in allowed:
            ids=a['ids']; start=a['start']; end=a['end']; reason=a['reason']
            if not isinstance(ids,list) or len(ids)!=2 or len(set(ids))!=2 or not all(isinstance(x,str) and x for x in ids) or not all(isinstance(x,int) and not isinstance(x,bool) for x in [start,end]) or not 0<=start<=end<n or not isinstance(reason,str) or not reason.strip():
                raise ValueError('Invalid allowed-overlap entry')
        schedule=first.get('required_visibility',[])
        for s in schedule:
            if not isinstance(s['id'],str) or not s['id'] or not all(isinstance(s[k],int) and not isinstance(s[k],bool) for k in ['start','end']) or not 0<=s['start']<=s['end']<n:
                raise ValueError('Invalid required_visibility entry')
        if not schedule: issue('NO_VISIBILITY_SCHEDULE', detail='Require at least one protected content ID and its active interval; prevents empty logs passing.')
        for line in f:
            if not line.strip(): continue
            row=json.loads(line); i=row['frame']; raw=row['elements']
            if not isinstance(i,int) or isinstance(i,bool) or i!=frames or not 0<=i<n:
                issue('FRAME_SEQUENCE',i,detail=f'Expected consecutive index {frames} in [0,{n-1}]')
            frames+=1
            if not isinstance(raw,list): raise ValueError('elements must be an array')
            by={}
            for e in raw:
                id=e['id']; k=e['kind']; b=e['bounds']; vis=e.get('visible',True); protected=e.get('protected',k in ('text','subject'))
                if not isinstance(id,str) or not id or not isinstance(k,str) or not isinstance(vis,bool) or not isinstance(protected,bool) or not rect(b):
                    issue('INVALID_ELEMENT',i,[str(id)],'ID/kind/visible/protected or positive finite bounds invalid'); continue
                if id in by: issue('DUPLICATE_ID',i,[id]); continue
                if k not in ('text','subject','artwork','container','background','decoration'): issue('UNKNOWN_KIND',i,[id],k)
                by[id]=e; elements+=1; kinds.add(k)
                if not vis: continue
                seen.add(id)
                if k=='text' and not protected: issue('UNPROTECTED_TEXT',i,[id], 'All visible text is protected; use deliberate re-layout instead.')
                if protected:
                    if not inside(b,safe,tol=tol): issue('SAFE_BOUNDS',i,[id],f'{b} outside {safe}')
                    if 'clip' in e and (not rect(e['clip']) or not inside(b,e['clip'],tol=tol)): issue('CLIP',i,[id],'Protected ink/subject extends outside resolved clip')
                if 'clip' in e and not rect(e['clip']): issue('INVALID_CLIP',i,[id])
            for s in schedule:
                if s['start']<=i<=s['end']:
                    e=by.get(s['id'])
                    if not e or not e.get('visible',True) or not e.get('protected',e['kind'] in ('text','subject')):
                        issue('REQUIRED_CONTENT_MISSING',i,[s['id']])
            active=[e for e in by.values() if e.get('visible',True)]
            for e in active:
                if 'container' in e:
                    p=by.get(e['container']); pad=e.get('padding_px',0)
                    if not p or p['kind']!='container' or not p.get('visible',True) or not num(pad) or pad<0 or not inside(e['bounds'],p['bounds'],pad,tol):
                        issue('CONTAINER_OVERFLOW',i,[e['id'],e['container']], 'Assigned object not inside visible container with declared padding')
            for a_i,a in enumerate(active):
                for b in active[a_i+1:]:
                    ak,bk=a['kind'],b['kind']
                    ap=a.get('protected',ak in ('text','subject')); bp=b.get('protected',bk in ('text','subject'))
                    # Protect text from other text, unrelated foreground art and subject. A container is exempt only for its assigned child.
                    if a.get('container')==b['id'] or b.get('container')==a['id']: continue
                    blockers={'text','subject','artwork','container','decoration'}
                    check_pair=(ak=='text' and bk in blockers) or (bk=='text' and ak in blockers) or (ap and bp and ak!='container' and bk!='container')
                    if not check_pair: continue
                    pair_checks+=1
                    if not overlap(a['bounds'],b['bounds'],tol): continue
                    pair=sorted([a['id'],b['id']]); exc=[x for x in allowed if sorted(x['ids'])==pair and x['start']<=i<=x['end']]
                    if exc:
                        exclusions.add((tuple(pair),exc[0]['start'],exc[0]['end'],exc[0]['reason'])); continue
                    issue('OVERLAP',i,pair,'Intersecting projected AABBs; inspect actual pixels and revise or justify scoped overlap')
        if frames!=n: issue('FRAME_COUNT',detail=f'{frames} rows; expected {n}')
        if not elements or not seen: issue('EMPTY_CONTENT',detail='No visible emitted elements')
    return {'status':'FAIL' if total else 'PASS','frames_checked':frames,'expected_frames':n,'elements_checked':elements,'candidate_pairs_checked':pair_checks,'issue_count':total,'issues':issues,'issues_truncated':total>len(issues),'used_overlap_exceptions':[{'ids':list(p),'start':s,'end':e,'reason':r} for p,s,e,r in sorted(exclusions)],'limits':'Checks declared post-transform AABBs and declared visibility/clip only. Does not verify that geometry corresponds to actual pixels, full shape occlusion, font contrast, animation, factual accuracy or visual quality.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('jsonl');p.add_argument('--output'); a=p.parse_args()
    try: report=check(a.jsonl)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as e: report={'status':'FAIL','error':str(e),'limits':'Invalid or unreadable geometry log.'}
    result=json.dumps(report,indent=2,ensure_ascii=False)
    if a.output: Path(a.output).write_text(result+'\n',encoding='utf-8')
    print(result); return 0 if report['status']=='PASS' else 2

if __name__=='__main__': sys.exit(main())
