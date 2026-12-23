"""Compare horizontal-fit, rectilinear, square-pixel Blender and UE camera readbacks."""
import argparse
import json
import math
from pathlib import Path
import sys


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def vec(values,n):
    need(isinstance(values,(list,tuple)) and len(values)==n and all(
        type(x) in (float,int) and math.isfinite(x) for x in values),'Invalid numeric vector')
    return values


def sub(a,b):
    return [x-y for x,y in zip(a,b)]


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def unreal(v,scale=1):
    x,y,z=vec(v,3)
    return [x*scale,-y*scale,z*scale]


def compare(rig,ue,anchors,width=1920,height=1080,sensor=36.,fov_tol=.01,px_tol=1.):
    need(type(width)==type(height)==int and width>0 and height>0,'Invalid image size')
    need(all(v>0 for v in vec([sensor,fov_tol,px_tol],3)),'Invalid tolerance or sensor')
    need(all(isinstance(v,dict) for v in (rig,ue,anchors)) and rig and
         rig.keys()==ue.keys()==anchors.keys(),'Camera names differ or empty')
    film=[sensor,sensor*height/width]
    results={}
    for name,b in rig.items():
        a=ue[name]
        lens,other=vec([b['lens'],a['lens']],2)
        need(min(lens,other)>0,'Invalid lens')
        ext=vec(a['film'],2)
        need(min(ext)>0,'Invalid filmback')
        offset=vec(a['offset'],2)
        shift=vec(b['shift'],2)
        eye=vec(a['eye'],3)
        fwd,up,right=[vec(a[k],3) for k in ('forward','up','right')]
        x,y,z=fwd
        i,j,k=up
        projected_right=[j*z-k*y,k*x-i*z,i*y-j*x]
        transform=max(math.dist(unreal(b['forward']),fwd),math.dist(unreal(b['up']),up),
                      math.dist(projected_right,right),abs(dot(fwd,up)),
                      *(abs(math.dist(v,[0,0,0])-1) for v in (fwd,up,right)))
        degrees=lambda d,f:math.degrees(2*math.atan(d/(2*f)))
        angles=[]
        for axis,field in enumerate(('hfov','vfov')):
            x,y=vec([b[field],a[field]],2)
            angles.extend([abs(x-y),abs(x-degrees(film[axis],lens)),abs(y-degrees(ext[axis],other))])
        need(isinstance(anchors[name],list) and len(anchors[name])>=4,'Need four or more reference points')
        distances=[]; pixels=[]
        for point,uv in anchors[name]:
            delta=sub(unreal(point,100),eye)
            depth=dot(delta,fwd)
            need(depth>0,'Anchor behind camera')
            expected=vec(uv,2)
            p=[width*(.5+(dot(delta,right)*other/depth-offset[0])/ext[0]),
               height*(.5-(dot(delta,up)*other/depth-offset[1])/ext[1])]
            distances.append(math.dist(p,expected))
            pixels.append(tuple(expected))
        u0,v0=pixels[0]
        need(len(set(pixels))>=4 and any(
            abs((x-u0)*(v-v0)-(y-v0)*(u-u0))>1e-6
            for x,y in pixels[1:] for u,v in pixels[2:]),
             'Reference points must span the image')
        errors=dict(fov_deg=max(angles),origin_cm=math.dist(eye,unreal(b['eye'],100)),
                    basis=transform,film_mm=math.dist(film,ext),lens_mm=abs(lens-other),
                    offset_mm=math.dist(offset,[s*sensor for s in shift]),projection_px=max(distances))
        tolerances=dict(fov_deg=fov_tol,origin_cm=.01,basis=1e-4,film_mm=.001,
                        lens_mm=.001,offset_mm=.001,projection_px=px_tol)
        failed=[k for k,v in errors.items() if not math.isfinite(v) or v>tolerances[k]]
        results[name]=dict(errors=errors,failed=failed,anchors=len(distances))
    return dict(status='HOLD' if any(v['failed'] for v in results.values()) else 'PROJECTION_ONLY',
                limits=tolerances,views=results)


def evaluate(paths,**options):
    return compare(*(json.loads(Path(p).read_text(encoding='utf-8-sig')) for p in paths),**options)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('rig','ue','anchors'):
        p.add_argument(name,type=Path)
    for name,default in [('width',1920),('height',1080),('sensor',36.),('fov-tol',.01),('px-tol',1.)]:
        p.add_argument('--'+name,type=type(default),default=default)
    args=vars(p.parse_args())
    paths=[args.pop(x) for x in ('rig','ue','anchors')]
    try:
        r=evaluate(paths,**args)
        print(json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False))
        if r['status']=='HOLD':
            sys.exit(1)
    except (ValueError,TypeError,AttributeError,KeyError,OSError,ArithmeticError) as e:
        sys.exit('HOLD '+str(e))
