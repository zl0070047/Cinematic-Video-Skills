"""Executed inside Blender only."""
import bpy,math,sys,json
from pathlib import Path
from mathutils import Vector
B=bpy; C=B.context
def point(obj,xyz):
    obj.rotation_euler=(Vector(xyz)-obj.location).to_track_quat('-Z','Y').to_euler()
def paint(name,rgb,metal,rough,glow=0):
    m=B.data.materials.new(name);m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*rgb,1)),('Emission Strength',glow)]:
        node.inputs[k].default_value=v
    return m
def shape(name,w,h,r,z,depth,m,edge=.001,parent=None,x=0,y=0):
    vs=[];faces=[]
    for layer in [z-depth,z]:
        for i,(dx,dy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for j in range(17):
                a=(i+j/16)*math.pi/2
                vs.append((x+dx*(w/2-r)+r*math.cos(a),y+dy*(h/2-r)+r*math.sin(a),layer))
    n=len(vs)//2
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n;faces.append((i,j,j+n,i+n))
    mesh=B.data.meshes.new(name);mesh.from_pydata(vs,[],faces);mesh.update()
    o=B.data.objects.new(name,mesh);C.collection.objects.link(o);o.parent=parent
    o.data.materials.append(m)
    if edge:
        mod=o.modifiers.new('Edge','BEVEL');mod.width=edge;mod.segments=5
        mod.limit_method='ANGLE';mod.angle_limit=.4;mod.harden_normals=True
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def builtin():
    B.ops.wm.read_factory_settings(use_empty=True)
    s=C.scene;s.world=B.data.worlds.new('Studio');s.world.color=(.12,.16,.23)
    base=paint('Atlantic',(.027,.085,.14),.67,.32)
    steel=paint('Titanium',(.29,.39,.48),.82,.24)
    rubber=paint('Seal',(.006,.009,.013),.1,.38)
    ice=paint('Ice',(.28,.78,1),.1,.2,3)
    B.ops.object.empty_add();carrier=C.object;carrier.name='Carrier'
    body=shape('Door',.9,.6,.05,0,.009,base,0)
    hole=shape('Cavity',.183,.039,.018,.01,.04,rubber,0)
    mod=body.modifiers.new('Pocket','BOOLEAN');mod.object=hole;mod.operation='DIFFERENCE'
    hole.hide_render=True;hole.hide_set(True)
    mod=body.modifiers.new('Lip','BEVEL');mod.width=.001;mod.segments=4
    shape('Back',.32,.14,.025,-.01,.01,rubber)
    shape('Gasket',.18,.036,.017,-.002,.009,rubber)
    for x in [-.066,.066]:
        shape('Guide',.013,.018,.004,-.003,.046,steel,.001,carrier,x)
    shape('Grip',.176,.032,.015,-.0007,.012,rubber,.002,carrier)
    shape('Rim',.176,.032,.015,0,.003,steel,.0008,carrier)
    shape('Face',.173,.029,.0138,.00035,.0015,base,.0006,carrier)
    shape('Signal',.029,.0014,.00065,.00055,.0006,ice,.00015,carrier,.054)
    for x in [-.066,-.063,-.060]:
        shape('Sensor',.001,.006,.00045,.00058,.0006,steel,.00015,carrier,x)
    B.ops.object.camera_add(location=(.112,-.255,.35))
    s.camera=C.object;s.camera.data.lens=66;s.camera.data.clip_start=.002
    point(s.camera,(0,0,.013))
    for loc,w,h,power,color in [((-.18,.28,.24),.48,.095,3,(.75,.9,1)),((.18,-.15,.3),.3,.2,1.5,(.75,.86,1)),((-.21,-.1,.08),.035,.22,2,(1,.65,.38))]:
        B.ops.object.light_add(type='AREA',location=loc);l=C.object
        l.data.shape='RECTANGLE';l.data.size=w;l.data.size_y=h;l.data.energy=power;l.data.color=color;point(l,(0,0,0))
    return s
