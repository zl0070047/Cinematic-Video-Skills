"""Blender background import and rest-cage inspection. Never render or repair."""
import bpy
import bmesh
import sys
import json
import math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from human_gate import load, require, fingerprint, digest


def save_json(path, obj):
    with path.open('x', encoding='utf8') as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, allow_nan=False)


def ingest(folder, source):
    target = folder / 'imported.blend'
    receipt = folder / 'import.json'
    require(not any((p.exists() or p.is_symlink()) for p in
                    (target, receipt, folder/'base.blend', folder/'base.template.json')), '已有底模，改用新版本目录')
    signature = fingerprint(source)
    ext = source.suffix.lower()
    if ext == '.blend':
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ops = {'.glb': bpy.ops.import_scene.gltf, '.gltf': bpy.ops.import_scene.gltf,
               '.fbx': bpy.ops.import_scene.fbx, '.obj': bpy.ops.wm.obj_import}
        require(ext in ops, '仅支持 BLEND、GLB、glTF、FBX、OBJ')
        require('FINISHED' in ops[ext](filepath=str(source)), '导入失败')
    scene = bpy.context.scene
    meshes = {o.name: len(o.data.vertices) for o in scene.objects if o.type == 'MESH' and len(o.data.polygons)}
    require(meshes, '没有可检查的网格')
    require(not bpy.data.libraries, '先在授权工作副本中本地化链接资产')
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            require(Path(bpy.path.abspath(image.filepath)).is_file(), '缺少贴图 '+image.name)
            image.pack()
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(target), copy=True), '保存失败')
    save_json(receipt, dict(source=source.name, source_sha256=signature,
              imported_sha256=fingerprint(target), blender=bpy.app.version_string,
              unit_scale=scene.unit_settings.scale_length, meshes=meshes,
              armatures=[o.name for o in scene.objects if o.type=='ARMATURE']))

    axes = dict(head_height='Z', face_width='X', stature='Z', shoulder_width='X', hand_length='distance')
    save_json(folder/'base.template.json', dict(asset=source.stem, source_version='',
              rights_evidence='', rights_confirmed=False, selection='', revision='v001',
              parent=None, parent_sha256=None, changes='', orientation='', visual_checks='',
              meshes={n:dict(boundary_edges=None, reason='') for n in meshes},
              measurements={k:dict(a=['',None], b=['',None], axis=v,
                                   target_mm=None, tolerance_mm=None, basis='') for k,v in axes.items()}))


def inspect(scene_path, spec):
    bpy.ops.wm.open_mainfile(filepath=str(scene_path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    rows, objects = {}, {}
    for name in spec['meshes']:
        ob = scene.objects.get(name)
        require(ob and ob.type == 'MESH' and ob.data.polygons, '找不到有效网格 '+name)
        me = ob.data
        objects[name] = ob
        bm = bmesh.new()
        bm.from_mesh(me)
        faces = [tuple(p.vertices) for p in me.polygons]
        rows[name] = dict(vertices=len(me.vertices), polygons=len(faces),
            quads=sum(len(f)==4 for f in faces), triangles=sum(len(f)==3 for f in faces),
            ngons=sum(len(f)>4 for f in faces), uv=list(me.uv_layers.keys()),
            topology=digest([len(me.vertices), faces]),
            shape_keys=list(me.shape_keys.key_blocks.keys()) if me.shape_keys else [],
            armature=ob.find_armature().name if ob.find_armature() else None,
            scale=list(ob.matrix_world.to_scale()), determinant=ob.matrix_world.to_3x3().determinant(),
            boundaries=sum(e.is_boundary for e in bm.edges),
            loose=sum(not v.link_faces for v in bm.verts)+sum(e.is_wire for e in bm.edges),
            multi_face=sum(len(e.link_faces)>2 for e in bm.edges),
            split_fans=sum(not v.is_manifold and bool(v.link_faces) for v in bm.verts),
            winding=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
            zero_area=sum(f.calc_area()<=0 for f in bm.faces),
            duplicates=len(faces)-len(set(tuple(sorted(f)) for f in faces)))
        bm.free()

    def coord(point):
        name, index = point
        ob = objects[name]
        require(type(index) is int and 0 <= index < len(ob.data.vertices), '标志点索引越界')
        return ob.matrix_world @ ob.data.vertices[index].co

    measures = {}
    for key, row in spec['measurements'].items():
        require(row.get('axis') in ('X','Y','Z','distance'), key+' 测量方向无效')
        for point in ('a','b'):
            pair = row.get(point)
            require(isinstance(pair,list) and len(pair)==2 and pair[0] in objects,
                    key+' 请填写参与检查的网格名与顶点索引')
        delta = coord(row['a']) - coord(row['b'])
        axis = row['axis']
        length = delta.length if axis == 'distance' else abs(delta[{'X':0,'Y':1,'Z':2}[axis]])
        measures[key] = length * scene.unit_settings.scale_length * 1000
    return dict(meshes=rows, mm=measures, unit_scale=scene.unit_settings.scale_length)


def audit(folder):
    out = folder/'topology.json'
    require(not out.exists(), '先归档上次检查，避免覆盖')
    spec = load(folder/'base.json')
    receipt = load(folder/'import.json')
    require(receipt['imported_sha256']==fingerprint(folder/'imported.blend'), '导入基线变动')
    require(spec.get('rights_confirmed') is True and spec.get('meshes') and spec.get('measurements'),
            '核对授权并填写 base.json 的网格和比例')
    for name, row in spec['measurements'].items():
        require(all(type(row.get(k)) in (float,int) and math.isfinite(row[k]) and row[k]>0
                    for k in ('target_mm','tolerance_mm')), name+' 需填写目标和公差')
    before = inspect(folder/'imported.blend', spec)
    after = inspect(folder/'base.blend', spec)
    errors = []
    for name, row in after['meshes'].items():
        old = before['meshes'][name]
        for key in ('topology','shape_keys','armature','uv'):
            if row[key] != old[key]:
                errors.append(name+' changed '+key)
        for key in ('loose','multi_face','split_fans','winding','zero_area','duplicates'):
            if row[key]:
                errors.append(name+' '+key)
        if row['determinant'] <= 0:
            errors.append(name+' negative or singular transform')
        if row['boundaries'] != spec['meshes'][name]['boundary_edges']:
            errors.append(name+' unexpected boundary')
    for key, row in spec['measurements'].items():
        actual = after['mm'][key]
        if not math.isfinite(actual) or abs(actual-row['target_mm']) > row['tolerance_mm']:
            errors.append(key+' out of range')
    save_json(out, dict(status='FAIL' if errors else 'PASS', errors=errors,
              blender=bpy.app.version_string, before=before, after=after,
              evidence={n:fingerprint(folder/n) for n in
                        ['imported.blend','import.json','base.blend','base.json']}))
    require(not errors, str(errors))


if __name__=='__main__':
    mode, directory, *args = sys.argv[sys.argv.index('--')+1:]
    folder = Path(directory).resolve()
    if mode=='import' and len(args)==1:
        folder.mkdir(parents=True, exist_ok=True)
        ingest(folder, Path(args[0]).resolve())
    elif mode=='audit' and not args:
        audit(folder)
    else:
        raise SystemExit('import BASE_DIR SOURCE | audit BASE_DIR')
