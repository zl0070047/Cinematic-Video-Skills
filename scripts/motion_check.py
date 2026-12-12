"""Technical decode and regional motion evidence. No visual pass is inferred."""
import argparse, json, csv, hashlib, re, subprocess, sys
from pathlib import Path
from fractions import Fraction
import cv2 as cv
import numpy as np

def require(ok, message):
    if not ok: raise ValueError(message)

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda:f.read(1048576),b""): h.update(part)
    return h.hexdigest()

def config(d):
    for key in ("width","height","frames","group"):
        require(type(d[key])==int and d[key]>0,key)
    require(d['group']>=2 and Fraction(str(d['fps']))>0,'invalid grouping or fps')
    names=set(); shots=set(); expected=1
    for s in d["shots"]:
        require(s["id"] not in shots and s["id"],'duplicate or empty shot ID')
        shots.add(s["id"])
        require(type(s['first'])==type(s['last'])==int and s['first']==expected and s['last']>=expected,'shot order/gap')
        expected=s["last"]+1
        require(s["regions"] or s.get("manual"),'region or manual review reason required')
        for label, rect in s["regions"].items():
            require(re.fullmatch(r'[A-Za-z0-9_-]+',label) and label not in names,'unique simple region name required')
            names.add(label)
            x,y,r,b=rect
            require(all(type(q)==int for q in rect) and 0<=x<r<=d['width'] and 0<=y<b<=d['height'] and min(r-x,b-y)>=10,'bad rectangle '+label)
    require(expected==d["frames"]+1,'frame coverage')

def measure(ref,now,points):
    if points is None or len(points)<5: return (0,None)
    params=dict(winSize=(27,27),maxLevel=3,criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,25,.007))
    q,m,_=cv.calcOpticalFlowPyrLK(ref,now,points,None,**params)
    if q is None:return (0,None)
    a,n,_=cv.calcOpticalFlowPyrLK(now,ref,q,None,**params)
    if a is None:return (0,None)
    good=(m.ravel()==1)&(n.ravel()==1)&(np.linalg.norm((a-points)[:,0,:],axis=1)<2.0)
    src=points[good,0];dst=q[good,0]
    if len(src)<5:return (len(src),None)
    M,_=cv.estimateAffinePartial2D(src,dst,method=cv.LMEDS)
    if M is None:return (len(src),None)
    err=np.linalg.norm(src@M[:,:2].T+M[:,2]-dst,axis=1)
    return (len(src),float(np.percentile(err,90))) if np.isfinite(err).all() else (0,None)

def run(file,d,out):
    config(d); cv.setNumThreads(4)
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts_time:stream=width,height,avg_frame_rate,time_base','-of','json',str(file)]))
    v=info['streams'][0]; fps=Fraction(str(d['fps']))
    require((v['width'],v['height'],Fraction(v['avg_frame_rate']))==(d['width'],d['height'],fps),'spec mismatch')
    pts=sorted(float(p['pts_time']) for p in info['packets'])
    require(len(pts)==d['frames'] and np.allclose(np.array(pts)-pts[0],np.arange(len(pts))/float(fps),rtol=0,atol=float(Fraction(v['time_base']))+.000002),'packet count or timestamps')
    out.mkdir(parents=True,exist_ok=False)
    cap=cv.VideoCapture(str(file)); rows=[]; stats={}; dup=[]; prev=None
    for s in d['shots']:
        heads={}; start=s['first'];end=s['last']
        for k in range(start,end+1):
            ok,im=cap.read()
            require(ok and im.shape[:2]==(d['height'],d['width']),'decode '+str(k))
            if prev is not None and np.array_equal(prev,im):dup.append(k)
            prev=im
            for lab,(x,y,r,b) in s['regions'].items():
                px=max(0,x-105);py=max(0,y-82)
                img=cv.cvtColor(im[py:b+82,px:r+105],cv.COLOR_BGR2GRAY)
                pos=(k-start)%d['group']
                if pos==0:
                    mask=np.zeros_like(img);mask[y-py:b-py,x-px:r-px]=255
                    points=cv.goodFeaturesToTrack(img,260,.007,9,mask=mask,blockSize=9)
                    heads[lab]=(img,points)
                ref,points=heads[lab]
                count,val=measure(ref,img,points)
                rows.append((s['id'],lab,k,k-pos,0 if points is None else len(points),count,val))
                st=stats.setdefault(lab,{'ends':[],'missing':[],'weak':[],'peak':None,'frame':None})
                if val is None:st['missing'].append(k)
                elif count<max(10,.6*len(points)):st['weak'].append(k)
                if pos and val is not None and (st['peak'] is None or val>st['peak']):
                    st.update(peak=val,frame=k)
                if pos==d['group']-1 and val is not None:st['ends'].append(val)
                if k in (start,(start+end)//2,end):
                    require(cv.imwrite(str(out/f'{lab}-{k}.png'),im[y:b,x:r]),'crop write')
    require(not cap.read()[0],'extra decoded frames'); cap.release()
    for st in stats.values():
        values=st.pop('ends')
        st.update(groups=len(values),p90_median=round(float(np.median(values)),3) if values else None)
    with (out/'tracking.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['shot','roi','frame','reference','features','tracked','p90_px']);writer.writerows(rows)
    report=dict(video_sha256=sha(file),plan=d,decoded=len(pts),duplicate_candidates=dup,regions=stats,
                technical='DECODED',visual='REVIEW_REQUIRED',insufficient=any(not q['groups'] or q['missing'] or q['weak'] for q in stats.values()))
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print('Decoded',len(pts),'frames. Visual review required.',{k:z['p90_median'] for k,z in stats.items()})
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('video','plan','output'):ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    try:run(args.video,json.loads(args.plan.read_text()),args.output)
    except Exception as e:sys.exit('Motion check failed: '+str(e))
