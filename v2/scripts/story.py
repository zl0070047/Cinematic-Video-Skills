"""Asset-free story planning and piecewise linear virtual camera previsualization."""
import math
import re


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def words(obj, names, key):
    for field in names.split():
        check(isinstance(obj.get(field), str) and obj[field].strip(), key+' missing '+field)


def number(x):
    return type(x) in (int,float) and math.isfinite(x)


def intersects(a,b,box,r):
    # Segment against inflated static AABB. Conservative around corners.
    low,high=0.,1.
    for x,y,m,n in zip(a,b,box[:3],box[3:]):
        if x==y:
            if not m-r<=x<=n+r:
                return False
        else:
            u,v=(m-r-x)/(y-x),(n+r-x)/(y-x)
            low,high=max(low,min(u,v)),min(high,max(u,v))
    return low<=high


def flight(s,fps,emit):
    key=s['id']
    f=s['flight']
    words(f,'entry passage reveal exit',key)
    r=f['clearance_m']
    check(s.get('pure3d') is True and number(r) and r>0,key+' FPV needs 3D and clearance')
    for k in ('speed_limit_mps','roll_limit_deg','rate_limit_dps'):
        check(number(f[k]) and f[k]>0,key+' invalid '+k)
    boxes=f['boxes_m']
    check(isinstance(boxes,list) and boxes,key+' missing obstacle proxies')
    for box in boxes:
        check(isinstance(box,list) and len(box)==6 and all(map(number,box)) and
              all(x<y for x,y in zip(box,box[3:])),key+' invalid box')
    path=f['keys']
    check(isinstance(path,list) and len(path)>=3,key+' need entry, passage, exit')
    for row in path:
        check(isinstance(row,list) and len(row)==7 and type(row[0]) is int and
              all(map(number,row)) and abs(row[-1])<=f['roll_limit_deg'],key+' invalid pose or roll')
    check(path[0][0]==0 and path[-1][0]==s['frames']-1,key+' path endpoints')
    check(s['hard'] in [row[0] for row in path[1:-1]],key+' mark critical passage')
    check(set(row[0] for row in path)<=set(s.get('risk_frames',[])),key+' FPV risk frames')
    poses=[]
    peak=0.
    for a,b in zip(path,path[1:]):
        span=b[0]-a[0]
        check(span>0,key+' increasing frames required')
        speed=math.dist(a[1:4],b[1:4])*fps/span
        peak=max(peak,speed)
        check(speed<=f['speed_limit_mps'],key+' speed at '+str(a[0]))
        check(max(abs(x-y) for x,y in zip(a[4:],b[4:]))*fps/span<=f['rate_limit_dps'],
              key+' angular rate at '+str(a[0]))
        for i,box in enumerate(boxes):
            check(not intersects(a[1:4],b[1:4],box,r),f'{key} clearance box {i} frames {a[0]}-{b[0]}')
        if emit:
            for t in range(span):
                poses.append([a[0]+t]+[round(x+(y-x)*t/span,6) for x,y in zip(a[1:],b[1:])])
    check(peak>0,key+' stationary FPV')
    return dict(peak_mps=round(peak,4),poses=poses+[path[-1]] if emit else [])


def board(p,emit=False):
    fps=p['fps']
    check(type(fps) is int and fps>0 and p['shots'],'missing shots or fps')
    brief=p['storytelling']
    words(brief,'audience takeaway','brief')
    seen=set()
    offset=0
    result=[]
    pending=set()
    previous=None
    for s in p['shots']:
        k=s['id']
        check(re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',k) and k.lower() not in seen,'invalid or duplicate shot')
        seen.add(k.lower())
        n=s['frames']
        check(type(n) is int and n>=3 and type(s['hard']) is int and 0<=s['hard']<n,k+' frame range')
        d=s['story']
        words(d,'question visible carrier anchor variant view state basis stop',k)
        state=d['state']
        check(state in ('identify','exploded','install','seated','operate','effect'),k+' state')
        check(d['view'] in ('observer','installer','pov','fpv'),k+' view')
        if previous and previous['variant']!=d['variant']:
            words(d,'change',k)
        if state in ('operate','effect'):
            check(d['variant'] not in pending,k+' show seated assembly before use')
        if state in ('exploded','install'):
            pending.add(d['variant'])
            words(d,'interface order',k)
        if state=='seated':
            pending.discard(d['variant'])
            words(d,'alignment',k)
        if state=='operate':
            words(d,'motion',k)
        if state=='effect':
            words(d,'receiver outcome',k)
        if d['view']=='pov':
            words(d,'observer eye_anchor occlusion',k)
        check(('flight' in s)==(d['view']=='fpv'),k+' FPV requires a dedicated flight')
        row=dict(id=k,start=offset,end=offset+n-1,critical=offset+s['hard'],story=d)
        if 'flight' in s:
            row['flight']=flight(s,fps,emit)
        result.append(row)
        offset+=n
        previous=d
    check(not pending or brief.get('technical_only') is True,
          'unresolved assembly')
    if not brief.get('technical_only') is True:
        check(any(r['story']['state']=='effect' for r in result),'missing visible outcome')
    return dict(status='BOARD_ONLY',brief=brief,fps=fps,frames=offset,shots=result)
