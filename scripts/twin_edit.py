"""One lossless image strip per phase, with relative paths."""
import bpy as b,sys,json
from pathlib import Path
out=Path(sys.argv[-1]);c=json.loads((out/'twin.json').read_text())
s=b.context.scene;s.name='01.5 | Kinematics';s.render.fps=c['fps']
s.render.resolution_x=720;s.render.resolution_y=404;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard';s.render.use_sequencer=True
editor=s.sequence_editor_create()
start=1
for i,(name,a,z,n) in enumerate(c['phases']):
    label=f'{i+1:02} {name}';s.timeline_markers.new(label,frame=start)
    strip=editor.strips.new_image(label,str(out/'frames'/('%04d.png'%start)),1,start)
    for j in range(start+1,start+n):strip.elements.append('%04d.png'%j)
    strip.frame_final_duration=n
    strip.directory='//frames/'
    start+=n
s.frame_start=1;s.frame_end=start-1;s.frame_set(1)
s.render.filepath='//review/'
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        area.type='SEQUENCE_EDITOR';area.spaces.active.view_type='SEQUENCER_PREVIEW'
b.ops.wm.save_as_mainfile(filepath=str(out/'twin.blend'),relative_remap=False)
