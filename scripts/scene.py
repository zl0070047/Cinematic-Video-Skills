"""Executed inside Blender only."""
import bpy as B,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from demo_model import builtin,C
p,out=sys.argv[sys.argv.index('--')+1:]
out=Path(out);d=json.load(open(p));cfg=d['blender']
if cfg['scene']=='builtin:handle':s=builtin()
else:
    B.ops.wm.open_mainfile(filepath=str(Path(p).parent/cfg['scene']),use_scripts=False)
    s=C.scene
o=s.objects[cfg['object']];axis='XYZ'.index(cfg['axis']);origin=o.location[axis]
if not s.camera or o.animation_data or o.constraints:raise ValueError('Need active camera and unconstrained, unanimated object')
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=cfg['samples'];s.cycles.use_denoising=True
s.render.resolution_x=d['width'];s.render.resolution_y=d['height'];s.render.resolution_percentage=100
s.render.fps=d['fps'];s.render.fps_base=1;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath='//frames/';s.frame_start=1;s.frame_end=d['total']
f=1
for shot in d['shots']:
    a,b=shot['motion'];n=shot['frames'];s.timeline_markers.new(shot['id'],frame=f)
    for i in range(n):
        t=i/max(1,n-1)
        o.location[axis]=origin+cfg['distance']*(a+(b-a)*t*t*(3-2*t))
        o.keyframe_insert(data_path='location',index=axis,frame=f);f+=1
s.frame_set(1)
B.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
import shutil
cache={}
for f in range(1,d["total"]+1):
    s.frame_set(f);s.render.filepath=str(out/('f%05d.png'%f))
    key=round(o.location[axis],8)
    if cfg['scene']=='builtin:handle' and key in cache:
        shutil.copyfile(cache[key],s.render.filepath)
    else:
        B.ops.render.render(write_still=True)
        cache[key]=s.render.filepath
