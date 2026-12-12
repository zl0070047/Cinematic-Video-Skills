"""Read orthographic camera and animated transforms from a saved 01.4 rig.
Project unmodified base topology, excluding render bevels and background."""
import bpy as b,sys,json,math,csv
from pathlib import Path
from mathutils import Vector
path=Path(sys.argv[-1])
with (Path(b.data.filepath).parent/'measured.csv').open() as file:measure=list(csv.DictReader(file))
s=b.context.scene;cam=s.camera
if cam.data.type!='ORTHO' or cam.data.shift_x or cam.data.shift_y:raise ValueError('requires 01.4 orthographic camera')
w=s.render.resolution_x;h=s.render.resolution_y
parts=[o for o in s.objects if o.type=='MESH' and not o.hide_render and o.name!='Backdrop']
def group(o):
    if o.name.startswith('Link'):return 'link'
    if o.name.startswith('Boss') or o.name in ('Journal','Crank'):return 'link'
    if o.name.startswith(('Linear guide','End stop','Pointer','Slide','Scale')):return 'slide'
    if o.parent and o.parent.name=='Input shaft':return 'drive'
    if o.parent and o.parent.name=='Driven shaft':return 'gear'
    return 'base'
# Each original primitive is a constant-section extrusion. Retain the two
# boundary loops plus a sparse set of axial edges on curved surfaces.
def outline(o):
    m=o.data
    top=max(m.polygons,key=lambda p:p.center.z)
    if top.normal.z<.999:raise ValueError(o.name+' not a local Z extrusion')
    zmin=min(v.co.z for v in m.vertices)
    pts=[m.vertices[i].co.copy() for i in top.vertices]
    return pts+[Vector((p.x,p.y,zmin)) for p in pts]
loops={o.name:outline(o) for o in parts}
frames={};ref={}
s.frame_set(1);b.context.view_layer.update();zero=s.objects['Carriage'].matrix_world.translation.x
for f in range(1,s.frame_end+1):
    s.frame_set(f);b.context.view_layer.update()
    r=measure[f-1]
    for observed,key in [(s.objects['Carriage'].matrix_world.translation.x,'actual_x'),(math.degrees(s.objects['Input shaft'].rotation_euler.z),'actual_input_deg'),(math.degrees(s.objects['Driven shaft'].rotation_euler.z),'actual_output_deg')]:
        if abs(float(r[key])-observed)>.0001:raise ValueError(f'rig and CSV differ at {f} {key}')
    # Static camera, light, and rig with repeated poses.
    key=round(s.objects['Input shaft'].rotation_euler.z,7)
    if key in ref:
        frames[str(f)]=ref[key];continue
    ref[key]=str(f);scale=w/cam.data.ortho_scale
    inv=cam.matrix_world.inverted()
    def proj(v):return [round(w/2+v.x*scale,3),round(h/2+v.y*scale,3)]
    def objpt(name,v):return proj(inv@s.objects[name].matrix_world@Vector(v))
    data=[]
    for o in parts:
        mat=inv@o.matrix_world
        data.append(dict(name=o.name,group=group(o),depth=o.matrix_world.translation.z,xy=[proj(mat@v) for v in loops[o.name]]))
    data.sort(key=lambda a:a['depth'])
    anchors=[objpt('Input shaft',(0,0,7)),objpt('Driven shaft',(0,0,7)),objpt('Link',(0,0,1.5)),objpt('Carriage',(0,0,13)),objpt('Crank pin',(0,0,13)),objpt('Carriage',(0,0,13))]
    anchors.extend([proj(inv@Vector((xx,-17,.2))) for xx in (zero,s.objects["Carriage"].matrix_world.translation.x)])
    frames[str(f)]=dict(shapes=data,anchors=anchors)
(path/'projection.json').write_text(json.dumps(frames,separators=(',',':')))
