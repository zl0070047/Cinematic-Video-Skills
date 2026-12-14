"""Exercise Blender on a synthetic box. No human model, network or render."""
import os
import subprocess
import tempfile
import shutil
import json
from pathlib import Path
from human_gate import fingerprint, validate_base, STAGES

B = os.environ.get('BLENDER_BIN') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
script = Path(__file__).resolve().with_name('base_mesh.py')


def execute(*args, success=True):
    r = subprocess.run([B, '-b', '--factory-startup','--disable-autoexec','--python-exit-code','1',*args],
                       capture_output=True,text=True)
    assert (r.returncode==0)==success,r.stdout[-1600:]+r.stderr[-800:]


def fixture(folder):
    p=folder/'base'
    p.mkdir()
    src=folder/'box.obj'
    src.write_text('v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nv 0 0 1\nv 1 0 1\nv 1 1 1\nv 0 1 1\nf 1 4 3 2\nf 5 6 7 8\nf 1 2 6 5\nf 2 3 7 6\nf 3 4 8 7\nf 4 1 5 8\n')
    execute('-P',script,'--','import',p,src)
    execute('-P',script,'--','import',p,src,success=False)
    native=folder/'native'
    execute('-P',script,'--','import',native,p/'imported.blend')
    assert json.loads((native/'import.json').read_text())['source_sha256']==fingerprint(p/'imported.blend')
    assert json.loads((native/'base.template.json').read_text())['rights_confirmed'] is False
    mesh=next(iter(json.loads((p/'import.json').read_text())['meshes']))
    spec=dict(asset='box',source_version='test',rights_evidence='fixture',rights_confirmed=True,
              revision='v001',parent=None,selection='test',changes='uniform scale',
              orientation='test',visual_checks='fixture',meshes={mesh:dict(boundary_edges=0)},
              measurements={key:dict(a=[mesh,0],b=[mesh,i],axis='distance',target_mm=500,
                                     tolerance_mm=1,basis='fixture')
                            for key,i in [('head_height',1),('face_width',3)]})
    (p/'base.json').write_text(json.dumps(spec))
    execute(p/'imported.blend','--python-expr',
        f'import bpy;o=bpy.context.scene.objects[{mesh!r}];o.scale=(.5,)*3;bpy.ops.wm.save_as_mainfile(filepath={str(p/"base.blend")!r})')
    execute('-P',script,'--','audit',p)
    files={n:fingerprint(p/n) for n in STAGES['base'].split() if (p/n).exists()}
    validate_base(p,files,'head')
    (p/'topology.json').rename(p/'first.json')
    spec['measurements']['head_height']['target_mm']=700
    (p/'base.json').write_text(json.dumps(spec))
    execute('-P',script,'--','audit',p,success=False)
    assert 'head_height out of range' in json.loads((p/'topology.json').read_text())['errors']
    (p/'topology.json').rename(p/'second.json')
    execute(p/'base.blend','--python-expr',
        f'import bpy;o=bpy.context.scene.objects[{mesh!r}];o.data.polygons[0].flip();bpy.ops.wm.save_as_mainfile(filepath={str(p/"base.blend")!r})')
    execute('-P',script,'--','audit',p,success=False)
    errors=json.loads((p/'topology.json').read_text())['errors']
    assert mesh+' winding' in errors and mesh+' changed topology' in errors,errors
    print('PASS OBJ and BLEND import, overwrite guard, fitted metrics, tolerance, winding, connectivity')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        fixture(Path(tmp))
