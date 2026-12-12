"""Analytic external gears + in-line slider crank, positive branch. mm and degrees."""
import math
def require(ok,msg):
    if not ok:raise ValueError(msg)
def num(v):return type(v) in (int,float) and math.isfinite(v)
def point(c,a):
    n,z=c['teeth'];r=c['radius_mm'];l=c['rod_mm']
    angle=180-a*n/z
    t=math.radians(angle)
    x=r*math.cos(t);y=r*math.sin(t)
    X=x+math.sqrt(l*l-y*y)
    return dict(input_deg=a,output_deg=angle,pin_x=x,pin_y=y,slider_x=X,travel_mm=X-l+r)
def solve(c):
    n,z=c['teeth'];r=c['radius_mm'];l=c['rod_mm'];m=c['module_mm']
    require(all(type(v)==int and 18<=v<=120 for v in (n,z)),'teeth 18..120')
    require(all(num(v) and v>0 for v in (r,l,m)) and l>r,'rod must exceed radius')
    require(9<=r<z*m/2-5 and n*m/2>=10 and l-r>=z*m/2+m+10,'fixture clearance')
    for k in ('fps','samples','width','height','reset_frames','settle_frames'):
        require(type(c[k])==int and c[k]>0,k)
    for key in ('shaft_limits_deg','slide_limits_mm'):
        lo,hi=c[key];require(num(lo) and num(hi) and lo==0 and hi>0,key)
    require(c['slide_limits_mm'][1]<=2*r and c['shaft_limits_deg'][1]<=180*z/n+1e-9,'single stroke only')
    require(c['stages'],'missing stages')
    rows=[];a=0;names=set()
    for st in c['stages']+[dict(name='reset',frames=c['reset_frames'],to_deg=0),dict(name='settle',frames=c['settle_frames'],to_deg=0)]:
        b=st['to_deg'];count=st['frames'];name=st['name']
        require(name.isidentifier() and name not in names,'duplicate or invalid stage');names.add(name)
        require(type(count)==int and count>0 and (a==b or count>=2),'frames')
        require(num(b) and 0<=b<=c['shaft_limits_deg'][1],'shaft limit '+name)
        for j in range(count):
            u=j/max(1,count-1);v=a+(b-a)*u**3*(10-15*u+6*u*u)
            p=point(c,v)
            require(-1e-8<=p['travel_mm']<=c['slide_limits_mm'][1]+1e-8,'slider limit '+name)
            rows.append(dict(frame=len(rows)+1,stage=name,**p))
        a=b
    return rows
