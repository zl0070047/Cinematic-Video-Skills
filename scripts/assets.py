"""Batch stage trusted local assets into fresh version folders."""
import argparse,json,hashlib,math,os,re,shutil,sys,subprocess,tempfile
from pathlib import Path
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def valid(x):return type(x) in (float,int) and math.isfinite(x)
def validate(base,row):
    if not re.fullmatch('[a-zA-Z0-9_-]+',row['id']):raise ValueError('invalid id')
    p=(base/row['file']).resolve()
    if base not in p.parents or not p.is_file():raise ValueError('missing or external source')
    if p.suffix.lower() not in {'.obj','.fbx','.glb','.gltf','.stl'}:raise ValueError('unsupported format')
    for k,v in [('rotation_deg',[0,0,0]),('view',[.35,-.75,1])]:
        vec=row.setdefault(k,v)
        if len(vec)!=3 or not all(map(valid,vec)) or (k=='view' and not any(vec)):raise ValueError(k)
    if 'longest_m' in row and 'unit_scale' in row:raise ValueError('choose one scale')
    scale=row['longest_m'] if 'longest_m' in row else row.setdefault('unit_scale',1)
    if not valid(scale) or scale<=0:raise ValueError('invalid scale')
    return p
def batch(path,output):
    rows=json.loads(path.read_text(encoding='utf8'))['assets']
    if not rows or len({a['id'].lower() for a in rows})!=len(rows):raise ValueError('empty or duplicate IDs')
    exe=os.getenv('BLENDER_BIN') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
    if not Path(exe).is_file():raise ValueError('set BLENDER_BIN')
    output.mkdir(parents=True,exist_ok=False);reports=[]
    for row in rows:
        rec={'id':row['id'],'status':'FAIL'}
        try:
            src=validate(path.parent,row);name=row['id'];log=output/(name+'.log')
            with tempfile.TemporaryDirectory(dir=output) as temp:
                stage=Path(temp)/name;stage.mkdir();dump(stage/'request.json',row)
                with log.open('w') as f:
                    run=subprocess.run([exe,'-b','-t','6','--factory-startup','--disable-autoexec','--python-exit-code','1','-P',Path(__file__).with_name('import_scene.py').resolve(),'--',src,stage],stdout=f,stderr=subprocess.STDOUT)
                if run.returncode:raise ValueError('Blender failed: '+log.name)
                data=json.loads((stage/'asset.json').read_text())
                data.update(id=name,source=row['file'],source_sha256=digest(src),blend_sha256=digest(stage/'source.blend'))
                dump(stage/'asset.json',data);stage.rename(output/name)
                rec.update(data,status='PASS')
        except Exception as e:rec['error']=str(e)
        reports.append(rec);dump(output/'catalog.json',reports);print(rec,flush=True)
    return int(any(r['status']!='PASS' for r in reports))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('manifest',type=Path);a.add_argument('output',type=Path);args=a.parse_args()
    try:sys.exit(batch(args.manifest.resolve(),args.output.resolve()))
    except Exception as e:sys.exit(str(e))
