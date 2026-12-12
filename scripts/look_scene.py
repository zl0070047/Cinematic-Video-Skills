"""Cycles studio. Only the named mesh faces receive a replacement material."""
import bpy as b,sys,json,math
from mathutils import Vector as V
from pathlib import Path
src,out=map(Path,sys.argv[-2:])
cfg=json.loads((out/'look.json').read_text())
info=json.loads((src/'asset.json').read_text());L=max(info['dimensions_m'])
b.ops.wm.open_mainfile(filepath=str(src/'source.blend'),use_scripts=False)
s=b.context.scene
for o in list(s.objects):
    if o.type=='LIGHT':b.data.objects.remove(o,do_unlink=True)
parts=[s.objects[name] for name in cfg['objects']]
for o in parts:
    if o.type!='MESH':raise ValueError(o.name)
    o.data=o.data.copy()
def material(k):
    m=b.data.materials.new('Studio / '+k);m.use_nodes=True;m.use_fake_user=True
    tree=m.node_tree;bs=tree.nodes.get('Principled BSDF')
    def node(kind,x,y):
        a=tree.nodes.new('ShaderNode'+kind);a.location=(x,y);return a
    link=tree.links.new
    rgb,metal,rough,coat={'paint':(cfg['paint_rgb'],.62,.26,1),'piano':((.003,.0035,.005),.02,.14,.95),
      'aluminium':((.58,.62,.67),.94,.31,.05),'chrome':((.82,.85,.9),1,.065,0),
      'carbon':((.02,.025,.032),.55,.31,.55),'matte':((.064,.07,.085),0,.64,0)}[k]
    for key,v in [('Base Color',(*rgb,1)),('Roughness',rough),('Metallic',metal),('Coat Weight',coat),('Coat Roughness',.095),('Anisotropic',.78 if k=='aluminium' else 0)]:
        bs.inputs[key].default_value=v
    if k in ('chrome','piano'):return m
    tc=node('TexCoord',-1260,0);mp=node('Mapping',-1050,0)
    link(tc.outputs['Object'],mp.inputs[0])
    if k=='carbon':
        mp.inputs['Rotation'].default_value[2]=.7854
        tex=node('TexChecker',-810,0);tex.inputs['Scale'].default_value=68/L
        tex.inputs[1].default_value=(.012,.016,.023,1);tex.inputs[2].default_value=(.088,.1,.12,1)
        link(mp.outputs[0],tex.inputs[0]);link(tex.outputs[0],bs.inputs['Base Color'])
        waves=[]
        for j,axis in enumerate(['X','Y']):
            w=node('TexWave',-810,390 if j==0 else -300);w.bands_direction=axis
            w.inputs['Scale'].default_value=43/L;link(mp.outputs[0],w.inputs[0]);waves.append(w)
        mix=node('MixRGB',-500,50);link(tex.outputs[1],mix.inputs[0])
        for j,w in enumerate(waves):link(w.outputs[0],mix.inputs[j+1])
        h=mix.outputs[0]
    else:
        mp.inputs['Scale'].default_value=(.016,1,1) if k=='aluminium' else (1,1,1)
        tex=node('TexNoise',-800,0);tex.inputs['Scale'].default_value=(380 if k=='aluminium' else 290)/L
        link(mp.outputs[0],tex.inputs['Vector']);h=tex.outputs['Fac']
        if k=='aluminium':
            rng=node('MapRange',-480,340);rng.inputs[3].default_value=.08;rng.inputs[4].default_value=.58
            link(h,rng.inputs[0]);link(rng.outputs[0],bs.inputs['Roughness'])
    bump=node('Bump',-240,-90);bump.inputs['Distance'].default_value=L*.00055
    bump.inputs['Strength'].default_value={'matte':.46,'paint':.12,'carbon':.55,'aluminium':.35}[k]
    link(h,bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    return m
mats={k:material(k) for k in cfg['materials']}
def slots():
    return {o.name:[m.name if m else None for m in o.data.materials] for o in s.objects if o.type=='MESH' and not o.get('studio_set')}
before=slots()
checks={}
def aim(o):o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
cam=s.camera;cam.data.type='PERSP';cam.data.lens=56
cam.location=V(cfg['view']).normalized()*L*2.13;aim(cam)
s.render.resolution_x=cfg['width'];s.render.resolution_y=cfg['height'];s.render.resolution_percentage=100
s.render.engine='CYCLES';s.cycles.samples=cfg['samples'];s.cycles.use_denoising=True
s.render.use_persistent_data=True;s.render.image_settings.file_format='PNG'
s.world=b.data.worlds.new('Studio World')
b.ops.mesh.primitive_plane_add(size=L*80,location=(0,0,-.142*L))
floor=b.context.object;floor.name='Studio floor';floor["studio_set"]=True;fm=b.data.materials.new('Studio backdrop');fm.use_nodes=True
floor.data.materials.append(fm);fb=fm.node_tree.nodes.get('Principled BSDF')
fb.inputs['Roughness'].default_value=.86;fb.inputs['Specular IOR Level'].default_value=.08
neutral=(1,.97,.94);cool=(.68,.81,1);cyan=(.04,.52,1)
def lights(k):
    for o in list(s.objects):
        if o.type=='LIGHT':b.data.objects.remove(o,do_unlink=True)
    def box(pos,w,h,e,col):
        b.ops.object.light_add(type='AREA',location=V(pos)*L)
        light=b.context.object;aim(light);d=light.data;d.shape='RECTANGLE';d.size=w*L;d.size_y=h*L
        d.color=col;d.energy=e*L*L
    bg={'white':(.86,.86,.86),'dark':(.006,.009,.014),'blue':(.004,.016,.05),'rim':(.002,.002,.003)}[k]
    fb.inputs['Base Color'].default_value=(*bg,1)
    s.world.color=tuple(v*.6 for v in bg)
    if k=='white':
        box((-1.0,1.13,1.6),1.05,.5,30,neutral);box((1,-1,1.8),1.8,1,72,cool)
        box((0,-1,.34),2,.16,13,neutral)
    elif k=='dark':
        box((-.91,.84,1.5),1.05,.27,23,neutral);box((1,.15,.38),.18,1,19,(1,.5,.19))
        box((.26,-1,.62),2,.09,12,cool);box((.88,1,1.6),.7,.25,14,cool)
    elif k=='blue':
        box((-.9,1,1.5),1.05,.42,32,cool);box((1,.3,.39),.2,1,58,cyan)
        box((0,-1.2,.23),1.8,.13,25,(.07,.3,1))
    else:
        box((0,1,.16),2,.05,44,neutral);box((-1,-.3,.16),.06,.7,16,cool)
        box((.82,.9,1.6),.6,.085,17,neutral);box((0,-1,.3),1.5,.07,3,cool)
for k in cfg['lights']:
    lights(k)
    for mat in cfg['materials']:
        for o in parts:
            o.data.materials.clear();o.data.materials.append(mats[mat])
        tag=mat+'-'+k
        after=slots()
        if any(after[n]!=v for n,v in before.items() if n not in cfg['objects']):raise ValueError('unexpected material change')
        checks[tag]=after
        if [mat,k]==cfg['hero']:
            s.render.filepath='//hero.png';b.ops.wm.save_as_mainfile(filepath=str(out/'source.blend'))
        s.render.filepath=str(out/(tag+'.png'));b.ops.render.render(write_still=True)

(out/'slots.json').write_text(json.dumps(checks,indent=2))
