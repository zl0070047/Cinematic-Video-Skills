"""Blender script: export the selected demo assembly in five formats."""
import bpy as b,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from demo_model import builtin
args=sys.argv[sys.argv.index('--')+1:]
if len(args)!=1: raise ValueError("Provide one new output directory")
out=Path(args[0]).resolve()
out.mkdir(exist_ok=False,parents=True)
builtin()
b.context.scene.frame_set(1)
b.ops.object.select_all(action='DESELECT')
for o in b.data.objects['Carrier'].children:
    o.select_set(True)
b.ops.export_scene.gltf(filepath=str(out/'grip.glb'),export_apply=True,use_selection=True,export_format='GLB')
b.ops.export_scene.gltf(filepath=str(out/'grip.gltf'),export_apply=True,use_selection=True,export_format='GLTF_SEPARATE')
b.ops.export_scene.fbx(filepath=str(out/'grip.fbx'),use_selection=True,bake_anim=False)
b.ops.wm.obj_export(filepath=str(out/'grip.obj'),export_selected_objects=True)
b.ops.wm.stl_export(filepath=str(out/'grip.stl'),export_selected_objects=True)
