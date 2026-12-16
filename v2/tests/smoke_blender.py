"""One temporary factory-scene frame. Explicit CPU test, no user files."""
from pathlib import Path
import sys
import tempfile
import subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pipeline as v

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    scene = root/'fixture.blend'
    code = ("import bpy; s=bpy.context.scene; s.cycles.samples=1; s.cycles.use_denoising=False;"
            "s.render.fps=24; bpy.ops.wm.save_as_mainfile(filepath="+repr(str(scene))+")")
    v.run([v.tools()['blender'],'-b','--factory-startup','--disable-autoexec','--python-exit-code','1',
           '--python-expr',code])
    p = v.read(v.HERE.parent/'examples/project.json')
    p.update(width=64,height=64,shots=p['shots'][:1],reference='ref.txt')
    p['shots'][0].update(kind='environment',engine='blender',reason='empty test scene',contains_product=False,surface=False,pure3d=False,device='CPU',scene=scene.name)
    (root/'ref.txt').write_text('temporary fixture')
    v.write(root/'project.json',p)
    for action in ('run','collect'):
        subprocess.run([sys.executable,'-B',v.HERE/'pipeline.py',action,root,'--stage','still'],check=True)
