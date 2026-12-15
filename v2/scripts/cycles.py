"""Runs only in a disposable Blender background process."""
import json
import time
from pathlib import Path
import sys
import bpy

job = json.loads(Path(sys.argv[-1]).read_text(encoding='utf8'))
scene = bpy.context.scene
if not scene.camera or Path(bpy.data.filepath).resolve()!=Path(job['scene']):
    raise RuntimeError('Check scene and camera')
scene.render.engine = 'CYCLES'
device = job['shot']['device']
if device=='METAL':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type=='METAL'
    if not any(d.use for d in prefs.devices):
        raise RuntimeError('No Metal device. CPU fallback disabled')
    scene.cycles.device = 'GPU'
elif device=='CPU':
    scene.cycles.device = 'CPU'
else:
    raise RuntimeError('Unknown device')
if job['texture']:
    material,node = job['shot']['binding'].split('/',1)
    tex = bpy.data.materials[material].node_tree.nodes[node]
    if tex.type!='TEX_IMAGE' or not any(o.is_linked for o in tex.outputs):
        raise RuntimeError('Missing connected image node')
    tex.image = bpy.data.images.load(job['texture'],check_existing=False)
    tex.image.colorspace_settings.name = 'Non-Color'
r = scene.render
r.resolution_x,r.resolution_y,r.resolution_percentage = job['width'],job['height'],100
if abs(r.fps/r.fps_base-job['fps'])>0.0001:
    raise RuntimeError('Source frame rate mismatch')
r.image_settings.file_format='PNG'
r.use_border=False
r.use_file_extension=True
r.use_overwrite=False
r.use_placeholder=False
tree = getattr(scene,'compositing_node_group',None) or getattr(scene,'node_tree',None)
if tree and any(n.type=='OUTPUT_FILE' for n in tree.nodes):
    raise RuntimeError('Use a scene without external file outputs')
for frame in range(job['first'],job['first']+job['count']):
    started = time.monotonic()
    scene.frame_set(frame)
    r.filepath=str(Path(job['folder'])/('f_%06d.png'%frame))
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError('Frame failed')
    print('CVS_FRAME_SECONDS='+str(time.monotonic()-started),flush=True)
