"""Run camera shots on the standard 01.1 studio scene."""
from assets import digest,dump
from run import ROOT,read,ff,probe,check
import os,shutil,csv,math,subprocess,sys,argparse
from pathlib import Path
modes='dolly_in dolly_out orbit truck pedestal crane tracking fpv macro rack_focus dolly_zoom bezier'.split()
def validate(d):
    for k in ['width','height','fps','frames','samples']:
        check(type(d[k])==int and d[k]>0,k)
    check(d['width']>=320 and d['width']*9==d['height']*16 and d['frames']>=2,'16:9, width >=320 and >=2 frames required')
    check(d['shots'] and all(k in modes for k in d['shots']),'unknown or missing camera mode')
def finish(out,captions):
    d=read(out/'camera.json');validate(d)
    n=d['frames'];total=n*len(d['shots']);report=[]
    with (out/'camera.csv').open() as f:rows=list(csv.DictReader(f))
    check(len(rows)==total,'camera.csv length')
    for i,k in enumerate(d['shots']):
        r=rows[i*n:(i+1)*n]
        check(all(int(a['frame'])==j+1 and a['shot']==k and float(a['lens_mm'])>0 and float(a['focus_m'])>0 for j,a in enumerate(r,i*n)),k)
        crop=[int(a['frame']) for a in r if min(float(a['left']),float(a['bottom']))<0 or max(float(a['right']),float(a['top']))>1]
        if k=='dolly_zoom':
            ratio=[float(a['lens_mm'])/float(a['focus_m']) for a in r]
            check(max(ratio)/min(ratio)<1.0001,'zoom compensation')
        if k=='rack_focus':check(r[0]['focus_m']!=r[-1]['focus_m'] and all(a['dof']=='1' for a in r),'focus')
        report.append(dict(shot=k,start=i*n+1,end=(i+1)*n,inspect_edges=crop))
    dump(out/'inspection.json',report)
    for tool in ('ffmpeg','ffprobe'):
        if not shutil.which(tool):os.environ['PATH']+=os.pathsep+'/Applications/VideoFusion-macOS.app/Contents/Resources'
    if captions:
        (out/'labels').mkdir(exist_ok=True)
        subprocess.run(['swift','-module-cache-path',os.getenv('CAMERA_SWIFT_CACHE',str(out/'swift-cache')),ROOT/'scripts/captions.swift',out,str(n)],check=True)
    for folder in ['frames']+(['labels'] if captions else []):
        target=out/(folder+'.mov')
        ff('-framerate',d['fps'],'-start_number',1,'-i',out/folder/'%04d.png','-frames:v',total,'-c:v','png','-pix_fmt','rgb24',target)
        v=probe(target)[0]
        check(int(v['nb_read_frames'])==total and abs(float(v['duration'])-total/d['fps'])<.001,'frame count/duration')
        ff('-xerror','-i',target,'-f','null','-')
    dump(out/'qc.json',dict(status='technical pass',frames=total,seconds=total/d['fps'],review='see inspection.json'))
def render(asset,config,out):
    d=read(config);validate(d)
    b=asset/'source.blend'
    check(digest(b)==read(asset/'asset.json')['blend_sha256'],'asset changed')
    exe=os.getenv('BLENDER_BIN') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
    out.mkdir(parents=True,exist_ok=False);(out/'frames').mkdir()
    dump(out/'camera.json',d)
    with (out/'log').open('w') as f:
        subprocess.run([exe,'-b','--factory-startup','-t','8','--disable-autoexec','--python-exit-code','1','-P',ROOT/'scripts/camera_scene.py','--',asset,out],stdout=f,stderr=subprocess.STDOUT,check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('asset',type=Path);p.add_argument('config',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--labels',action='store_true');p.add_argument('--finish-only',action='store_true')
    a=p.parse_args();out=a.output.resolve()
    if not a.finish_only:render(a.asset.resolve(),a.config,out)
    finish(out,a.labels)
