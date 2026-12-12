"""Create a material by light matrix and a reusable hero asset."""
from assets import digest,valid,dump
from pathlib import Path
import argparse,os,sys,shutil,json,subprocess,struct
def check(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(p.read_text(encoding='utf8'))
def validate(c):
    for key,opts in [('materials','paint piano aluminium chrome carbon matte'),('lights','white dark blue rim')]:
        a=c[key];check(a and len(set(a))==len(a) and set(a)<=set(opts.split()),key)
    check(c['objects'] and all(isinstance(n,str) and n for n in c['objects']),'mesh names')
    check(len(c['hero'])==2 and c['hero'][0] in c['materials'] and c['hero'][1] in c['lights'],'hero not in matrix')
    for k in ['width','height','samples']:check(type(c[k])==int and c[k]>0,k)
    check(len(c['paint_rgb'])==3 and all(valid(x) and 0<=x<=1 for x in c['paint_rgb']),'linear RGB')
    check(len(c['view'])==3 and all(map(valid,c['view'])) and c['view'][2]>0,'view')
def run(src,config,out):
    c=read(config);validate(c);data=read(src/'asset.json')
    check(digest(src/'source.blend')==data['blend_sha256'],'asset signature mismatch')
    exe=os.getenv('BLENDER_BIN') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
    out.mkdir(parents=True,exist_ok=False);dump(out/'look.json',c)
    with (out/'render.log').open('w') as log:
        subprocess.run([exe,'-b','--factory-startup','--disable-autoexec','-t','8','--python-exit-code','1','-P',Path(__file__).with_name('look_scene.py').resolve(),'--',src,out],stdout=log,stderr=subprocess.STDOUT,check=True)
    checks=read(out/'slots.json');hashes={}
    for l in c['lights']:
        for m in c['materials']:
            tag=m+'-'+l;p=out/(tag+'.png')
            h=p.read_bytes()[:24];check(h[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',h[16:24])==(c['width'],c['height']),tag)
            check(all(checks[tag][o]==['Studio / '+m] for o in c['objects']),tag)
            hashes[tag]=digest(p)
    check(len(set(hashes.values()))==len(hashes),'duplicate outputs')
    hero='-'.join(c['hero']);shutil.copyfile(out/(hero+'.png'),out/'preview.png')
    data.update(parent_sha256=data['blend_sha256'],blend_sha256=digest(out/'source.blend'),id=data['id']+'-'+hero,
                materials=sorted({v for a in checks[hero].values() for v in a if v}))
    dump(out/'asset.json',data);dump(out/'qc.json',dict(status='PASS',hero=hero,files=hashes))
    print('PASS',len(hashes),hero)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('asset','config','out'):p.add_argument(name,type=Path)
    a=p.parse_args()
    run(a.asset.resolve(),a.config.resolve(),a.out.resolve())
