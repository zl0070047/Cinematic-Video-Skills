import bpy as b,sys,json,math,csv
from math import sin,cos,pi,atan,acos,tan,radians
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mechanism_core import solve,require
out=Path(sys.argv[-1]);c=json.loads((out/'cycle.json').read_text());rows=solve(c)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=.001;s.unit_settings.length_unit='MILLIMETERS'
n,z=c['teeth'];m=c['module_mm'];r=c['radius_mm'];l=c['rod_mm'];D=(n+z)*m/2;R=z*m/2;X=l-r;stroke=c['slide_limits_mm'][1]
def mat(name,rgb,metal=.6,rough=.31):
    a=b.data.materials.new(name);a.use_nodes=True
    node=a.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough)]:node.inputs[k].default_value=v
    a.diffuse_color=(*rgb,1);return a
dark=mat('Graphite',(.022,.035,.058),.42);base=mat('Midnight',(.045,.079,.116))
steel=mat('Silver',(.51,.64,.74),.83,.27);amber=mat('Copper',(.95,.232,.045),.56,.23)
blue=mat('Blue steel',(.032,.24,.35),.63);black=mat('Seal',(.004,.009,.016),.16)
white=mat('Index',(.88,.96,1),.16)
def obj(name,loc,parent=None,mesh=None):
    o=b.data.objects.new(name,mesh);s.collection.objects.link(o);o.parent=parent;o.location=loc;return o
def finish(o,name,ma,parent,edge):
    o.name=name;o.parent=parent;o.data.materials.append(ma)
    if edge:
        md=o.modifiers.new('Edge','BEVEL');md.width=edge;md.segments=3;md.harden_normals=True
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def box(name,loc,dim,ma,parent=None,edge=.45):
    b.ops.mesh.primitive_cube_add(size=1,location=loc);o=b.context.object;o.dimensions=dim
    b.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,ma,parent,edge)
def disk(name,loc,rad,h,ma,parent=None,edge=.22):
    b.ops.mesh.primitive_cylinder_add(vertices=72,radius=rad,depth=h,location=loc)
    return finish(b.context.object,name,ma,parent,edge)
def driver(o,prop,i,exp):
    d=o.driver_add(prop,i).driver;v=d.variables.new();v.name='a';v.type='SINGLE_PROP';t=v.targets[0];t.id=shaft;t.data_path='rotation_euler[2]';d.expression=exp
def gear(parent,N,phase,ma):
    p=N*m/2;root=p-1.25*m;tip=p+m;aa=radians(20);rb=p*cos(aa)
    def half(rad):
        t=acos(min(1,rb/rad));return pi/(2*N)+tan(aa)-aa-tan(t)+t-.012*m/p
    pts=[]
    for j in range(N):
        a=j*2*pi/N+phase
        def add(h,t):pts.append((h*cos(a+t),h*sin(a+t)))
        radii=[max(root,rb)+(tip-max(root,rb))*k/7 for k in range(8)]
        if root<rb:add(root,-half(root))
        for h in radii:add(h,-half(h))
        for h in radii[::-1]:add(h,half(h))
        if root<rb:add(root,half(root))
    count=len(pts);vs=[(x,y,h) for h in (0,5) for x,y in pts]
    fs=[tuple(reversed(range(count))),tuple(range(count,2*count))]
    for i in range(count):
        j=(i+1)%count;fs.append((i,j,j+count,i+count))
    mesh=b.data.meshes.new('Involute');mesh.from_pydata(vs,[],fs);mesh.update()
    finish(obj('Gear',(0,0,0),parent,mesh),'Gear '+str(N),ma,parent,.08)
    disk('Inset',(0,0,5.12),root*.88,.35,base,parent,.1)
    disk('Web',(0,0,5.37),root*.78,.28,ma,parent,.1)
    for j in range(6):
        a=j*pi/3;disk('Recess',(root*.58*cos(a),root*.58*sin(a),5.54),root*.122,.12,black,parent,.04)
    disk('Bearing',(0,0,6),5,1.1,steel,parent)
    disk('Axle',(0,0,6.7),2.9,.6,dark,parent)
    box('Witness',(0,root*.68,5.8),(1.3,root*.49,.5),white,parent,.13)
shaft=obj('Input shaft',(-D,0,0));hub=obj('Driven shaft',(0,0,0))
gear(shaft,n,0,amber);gear(hub,z,pi/z,blue)
# The controller is a scalar, so one revolution does not wrap at 180 degrees.
control=obj('Command (degrees)',(0,0,0));control['angle']=0.0
upper=c['shaft_limits_deg'][1]
x=X+stroke
upper=min(upper,math.degrees(acos(max(-1,min(1,(x*x+r*r-l*l)/(2*x*r)))))*(-z/n)+180*z/n)
control.id_properties_ui('angle').update(soft_min=0,soft_max=upper)
motor=shaft.driver_add('rotation_euler',2).driver
v=motor.variables.new();v.type='SINGLE_PROP';v.name='cmd';v.targets[0].id=control;v.targets[0].data_path='["angle"]'
motor.expression=f'min(max(cmd,0),{upper})*pi/180'
expr=f'(pi-a*{n}/{z})' ;driver(hub,'rotation_euler',2,expr)
pin=obj('Crank pin',(r,0,0),hub)
box('Crank',(r/2,0,7.85),(r+6,6.6,1.6),amber,hub,.65)
disk('Journal',(0,0,9),3.1,3,steel,pin)
slide=obj('Carriage',(X,0,0))
sx=f'({r}*cos({expr})+sqrt({l*l}-{r*r}*sin({expr})**2))'
driver(slide,'location',0,sx)
box('Slide block',(0,0,4.3),(16,20,9),amber,slide,1)
disk('Slide pin',(0,0,9),3.2,3,steel,slide)
rod=obj('Connecting rod',(0,0,0),pin)
driver(rod,'rotation_euler',2,f'asin(-{r}*sin({expr})/{l})-{expr}')
box('Link',(l/2,0,11),(l,6,3),steel,rod,.65)
box('Link inset',(l/2,0,12.53),(l-13,1.5,.18),base,rod,.08)
tip=obj('Rod end',(l,0,0),rod)
for end in (pin,slide):
    for rad,h,ma in [(4.7,11,steel),(3.1,12.85,black),(2,13.2,amber)]:
        disk('Boss',(0,0,h),rad,3.2 if rad>4 else .6,ma,end)
left=-D-n*m/2-m-9;right=X+stroke+19;W=right-left;mid=(right+left)/2;H=max(R,n*m/2)+12
box('Base',(mid,0,-4),(W,H*2,6),base,None,2.7)
box('Backdrop',(0,0,-11),(W*9,W*9,7),dark)
for side in (-1,1):
    for x in [left+6,right-6]:
        disk('Screw',(x,side*(H-6),-.7),2,.75,steel)
        box('Slot',(x,side*(H-6),-.28),(2.5,.55,.16),black,None,.05)
    box('Linear guide',(X+stroke/2,side*11.8,2),(stroke+21,3,5),steel)
    box('End stop',(X+(stroke if side==1 else 0)+side*9.5,0,3),(3,20,8),blue)
for j in range(int(stroke)+1):
    box('Scale',(X+j,-17,.02),(.33,4 if j%5==0 else 2,.35),white,None,0)
box('Pointer',(0,-14,7),(.8,10,.9),amber,slide,.1)
s.frame_start=1;s.frame_end=len(rows);s.render.fps=c['fps']
last=None
for row in rows:
    f=row['frame']
    if row['stage']!=last:last=row['stage'];s.timeline_markers.new(last,frame=f)
    control['angle']=float(row['input_deg']);control.keyframe_insert(data_path='["angle"]',frame=f)
s.world=b.data.worlds.new('Studio');s.world.color=(.18,.23,.32)
def aim(o):o.rotation_euler=(Vector((mid,0,3))-o.location).to_track_quat('-Z','Y').to_euler()
b.ops.object.camera_add(location=(mid+9,-132,378));s.camera=b.context.object;cam=s.camera;aim(cam)
cam.data.type='ORTHO';cam.data.ortho_scale=max(W*1.09,H*4.1)
for x,y,h,w,p,col in [(-100,70,135,145,570000,(.78,.89,1)),(140,20,85,88,320000,(1,.64,.4)),(5,-110,105,145,300000,(.65,.8,1))]:
    b.ops.object.light_add(type='AREA',location=(x,y,h));a=b.context.object;aim(a);a.data.energy=p;a.data.size=w;a.data.color=col
s.render.engine='CYCLES';s.cycles.samples=c['samples'];s.cycles.use_denoising=True;s.render.use_persistent_data=True
s.render.resolution_x=c['width'];s.render.resolution_y=c['height'];s.render.resolution_percentage=100;s.render.filepath='//frames/'
err=[]
for row in rows:
    s.frame_set(row['frame']);b.context.view_layer.update()
    A=pin.matrix_world.translation;B=slide.matrix_world.translation;C=tip.matrix_world.translation
    err.append(max((B-C).length,abs((A-B).length-l),abs(B.x-row['slider_x']),abs(A.y-row['pin_y']),abs(A.x-row['pin_x']),abs(hub.rotation_euler.z-radians(row['output_deg']))))
    row.update(actual_output_deg=math.degrees(hub.rotation_euler.z),actual_input_deg=math.degrees(shaft.rotation_euler.z),actual_length_mm=(A-B).length,actual_x=B.x,actual_y=B.y,closure_mm=(B-C).length)
require(max(err)<.0001,str(max(err)))
with (out/'measured.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
s.frame_set(1);b.ops.wm.save_as_mainfile(filepath=str(out/'mechanism.blend'))
s.render.filepath=str(out/'frames')+'/'

import shutil
cache={}
for row in rows:
    f=row['frame'];s.frame_set(f)
    key=round(row['input_deg'],8);path=out/'frames'/('%04d.png'%f)
    if key in cache:shutil.copyfile(cache[key],path)
    else:
        s.render.filepath=str(path);b.ops.render.render(write_still=True);cache[key]=path

