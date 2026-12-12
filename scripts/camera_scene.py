"""Blender worker for 01.1 assets. Positions are fractions of the largest dimension."""
import bpy as B,sys,json,math,csv
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
src,out=map(Path,sys.argv[-2:])
cfg=json.loads((out/'camera.json').read_text())
info=json.loads((src/'asset.json').read_text())
L=max(info['dimensions_m'])
B.ops.wm.open_mainfile(filepath=str(src/'source.blend'),use_scripts=False)
s=B.context.scene;obj=s.objects[info['root']];cam=s.camera;c=cam.data
c.type='PERSP';c.sensor_fit='HORIZONTAL';c.sensor_width=36
cam.rotation_mode='QUATERNION'
s.render.resolution_x=cfg['width'];s.render.resolution_y=cfg['height']
s.render.fps=cfg['fps'];s.render.fps_base=1;s.cycles.samples=cfg['samples']
s.render.use_persistent_data=True;s.render.image_settings.file_format='PNG'
s.render.filepath='//frames/';s.frame_start=1;s.frame_end=len(cfg['shots'])*cfg['frames']
def pose(k,u):
    t=u*u*(3-2*u);q=2*t-1
    look=V((0,0,.05));pos=V((.38,-1.25,1.56));move=V((0,0,0))
    lens=48;focus=None;aperture=9
    if k in ('dolly_in','dolly_out'):
        pos=look+(pos-look)*(1.32+(-1 if k=='dolly_in' else 1)*.44*q)
    elif k=='orbit':
        pos=V((1.42*math.sin(q*.77),-1.42*math.cos(q*.77),1.65))
    elif k=='truck':
        pos.x=.65*q;look.x=.12*q
    elif k=='pedestal':
        pos=V((.18,-1.71,1.2+.72*q))
    elif k=='crane':
        pos=V((.78-.98*t,-1.85+1.45*t,.62+1.59*t))
    elif k=='tracking':
        move.x=.47*q;pos+=move;look+=move;pos.x-=.29*q
    elif k=='fpv':
        pos=V((-.86+1.27*t,-1.5+1.08*t,2.88-2.25*t));lens=32
        look.x=.21*t
    elif k=='macro':
        look=V((.26+.1*t,0,.14));pos=look+V((.14,-.33,.51));lens=78;focus=(pos-look).length;aperture=11
    elif k=='rack_focus':
        pos=V((1.48,-.86,.74));look=V((.12,0,.1));lens=55
        focus=(pos-V((.33-.68*t,0,.14))).length;aperture=1.8
    elif k=='dolly_zoom':
        pos=look+V((.24,-.48,.84)).normalized()*(.97+1.93*t);lens=23*(pos-look).length
    elif k=='bezier':
        pos=sum((V(p)*w for p,w in zip([(-1.45,-1.1,.83),(-.72,-2.5,2.2),(1,-.8,2.75),(1.6,-1,.75)],[(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3])),V())
    else:raise ValueError(k)
    return pos,look,move,lens,focus,aperture
def key(o,prop,val,f):
    setattr(o,prop,val);o.keyframe_insert(data_path=prop,frame=f)
meshes=[m for m in s.objects if m.type=='MESH' and not m.hide_render and not m.get("studio_set")]
with (out/'camera.csv').open('w') as fp:
    writer=csv.writer(fp);writer.writerow('frame shot x y z target_x target_y target_z lens_mm dof focus_m fstop left bottom right top'.split())
    f=0;n=cfg['frames']
    for k in cfg['shots']:
        s.timeline_markers.new(k,frame=f+1)
        for i in range(n):
            f+=1;p,t,m,l,d,a=pose(k,i/(n-1))
            key(obj,'location',m*L,f);key(cam,'location',p*L,f)
            key(cam,'rotation_quaternion',(t-p).to_track_quat('-Z','Y'),f)
            key(c,'lens',l,f);key(c.dof,'use_dof',d is not None,f)
            key(c.dof,'focus_distance',(d or (p-t).length)*L,f);key(c.dof,'aperture_fstop',a,f)
            s.frame_set(f);B.context.view_layer.update()
            pts=[world_to_camera_view(s,cam,o.matrix_world@V(v)) for o in meshes for v in o.bound_box]
            writer.writerow([f,k,*(p*L),*(t*L),l,int(d is not None),c.dof.focus_distance,a,min(v.x for v in pts),min(v.y for v in pts),max(v.x for v in pts),max(v.y for v in pts)])
s.frame_set(1)
B.ops.wm.save_as_mainfile(filepath=str(out/'camera.blend'))
s.render.filepath=str(out/'frames')+'/'
B.ops.render.render(animation=True)
