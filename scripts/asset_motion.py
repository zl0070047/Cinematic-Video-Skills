"""Create an independent animation project from an imported static asset."""
from assets import *
from blender import prepare,execute
def animate(asset,template,dest):
    data=json.loads((asset/'asset.json').read_text())
    if digest(asset/'source.blend')!=data['blend_sha256']:raise ValueError('source.blend changed since import')
    d=json.loads(template.read_text())
    cfg=d['blender'];cfg.update(scene='source.blend',object=data['root'])
    if d.get('mix'):raise ValueError('use a silent template for automatic transfer')
    for shot in d['shots']:shot['subject']=data['id']
    prepare(asset,d)
    dest.mkdir(parents=True,exist_ok=False)
    for fn in ('source.blend','asset.json'):shutil.copy2(asset/fn,dest/fn)
    dump(dest/'project.json',d)
    execute(dest)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for name in ('asset','template','dest'):a.add_argument(name,type=Path)
    args=a.parse_args()
    try:animate(args.asset.resolve(),args.template,args.dest.resolve())
    except Exception as e:sys.exit(str(e))
