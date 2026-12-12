"""Executed inside isolated Blender process."""
import bpy as B,sys,json,math
from pathlib import Path
from mathutils import Vector, Euler
p,folder=sys.argv[-2:];src=Path(p);out=Path(folder)
cfg=json.loads((out/'request.json').read_text())
B.ops.wm.read_factory_settings(use_empty=True)
s=B.context.scene
op={'.glb':B.ops.import_scene.gltf,'.gltf':B.ops.import_scene.gltf,'.obj':B.ops.wm.obj_import,'.fbx':B.ops.import_scene.fbx,'.stl':B.ops.wm.stl_import}[src.suffix.lower()]
if 'FINISHED' not in op(filepath=p):raise ValueError('import failed')
objs=list(s.objects)
meshes=[o for o in objs if o.type=='MESH' and len(o.data.polygons)]
if not meshes:raise ValueError('empty mesh')
warnings=[]
for o in objs:
    if o.type in ('CAMERA','LIGHT'):o.hide_render=True
if any(o.animation_data or o.type=='ARMATURE' for o in objs):warnings.append('Animated or rigged source: inspect motion separately')
for im in B.data.images:
    if im.source=='FILE' and not im.packed_file:
        if not Path(B.path.abspath(im.filepath)).is_file():raise ValueError('Missing texture '+im.name)
        im.pack()
if not any(o.data.materials for o in meshes):
    m=B.data.materials.new('Neutral');m.diffuse_color=(.26,.34,.42,1);m.metallic=.55
    for o in meshes:o.data.materials.append(m)
    warnings.append('No materials: neutral finish applied')
def empty(name):
    o=B.data.objects.new(name,None);s.collection.objects.link(o);return o
root=empty('AssetRoot');pivot=empty('Orientation');pivot.parent=root
for o in objs:
    if o.parent is None:o.parent=pivot
def bounds():
    B.context.view_layer.update()
    points=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    lo,hi=[Vector([f(v[i] for v in points) for i in range(3)]) for f in (min,max)]
    return (lo+hi)/2,hi-lo
_,orig=bounds()
pivot.rotation_euler=Euler([math.radians(a) for a in cfg['rotation_deg']])
_,size=bounds()
if max(size)<=0:raise ValueError('degenerate asset')
scale=cfg['longest_m']/max(size) if cfg.get('longest_m') else cfg['unit_scale']
pivot.scale=(scale,)*3
center,size=bounds();pivot.location=-center
center,size=bounds();length=max(size)
def aim(o):o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
s.world=B.data.worlds.new('Softbox');s.world.color=(.048,.07,.11)
B.ops.object.camera_add(location=Vector(cfg['view'] ).normalized()*length*2.8)
s.camera=B.context.object;aim(s.camera);cam=s.camera.data
cam.type='ORTHO';cam.clip_start=length*.001;cam.clip_end=length*20
inv=s.camera.rotation_euler.to_matrix().inverted()
pts=[inv@(o.matrix_world@Vector(v)) for o in meshes for v in o.bound_box]
cam.ortho_scale=max(max(abs(v.x),abs(v.y)*16/9) for v in pts)*2.48
for pos,color,power in [((-.6,1,1.5),(.8,.92,1),70),((1,-1,1),(1,.86,.66),35),((-1,-1,.5),(.6,.8,1),45)]:
    B.ops.object.light_add(type='AREA',location=Vector(pos)*length)
    l=B.context.object;aim(l);l.data.energy=power*length**2;l.data.color=color;l.data.size=length
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=5;s.cycles.use_denoising=True
s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.filepath='//preview.png'
B.ops.wm.save_as_mainfile(filepath=str(out/'source.blend'))
B.ops.render.render(write_still=True)
if not (out/'preview.png').is_file():raise ValueError('preview failed')
result=dict(root=root.name,raw_dimensions=list(orig),dimensions_m=list(size),scale=scale,center_m=list(center),meshes=len(meshes),triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes),materials=sorted({m.name for o in meshes for m in o.data.materials if m}),warnings=warnings)
(out/'asset.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
