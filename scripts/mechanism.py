"""01.4 CLI: validate, solve, stage the scene, check observed transforms and encode."""
import argparse,csv,os,subprocess,shutil,sys
from pathlib import Path
from mechanism_core import solve,require
from run import read,save,ff,probe
from assets import digest
def inspect(out):
    c=read(out/'cycle.json');plan=solve(c)
    with (out/'measured.csv').open() as f:rows=list(csv.DictReader(f))
    require(len(rows)==len(plan),'row count')
    err=dict(ratio_deg=0,rod_mm=0,closure_mm=0,slider_mm=0,input_deg=0,off_axis_mm=0)
    travel=[];images=set()
    n,z=c['teeth']
    for r,p in zip(rows,plan):
        require(int(r['frame'])==p['frame'] and r['stage']==p['stage'],'frame order')
        get=lambda key: float(r[key])
        a=get('actual_input_deg');x=get('actual_x');s=x-c['rod_mm']+c['radius_mm']
        require(-.0001<=s<=c['slide_limits_mm'][1]+.0001 and -.0001<=a<=c['shaft_limits_deg'][1]+.0001,'overtravel')
        travel.append(s)
        for key,val in zip(err,[get('actual_output_deg')-180+a*n/z,get('actual_length_mm')-c['rod_mm'],get('closure_mm'),x-p['slider_x'],a-p['input_deg'],get('actual_y')]):
            require(abs(val)<.0001,key+' tolerance');err[key]=max(err[key],abs(val))
        images.add(digest(out/'frames'/('%04d.png'%p['frame'])))
    require(abs(travel[-1])<.0001 and abs(a)<.0001,'reset')
    require(len(images)>1 or max(travel)<.0001,'no motion')
    return dict(frames=len(rows),seconds=len(rows)/c['fps'],unique_images=len(images),peak_mm=max(travel),final_mm=travel[-1],max_error=err)
def run(conf,out,finish,labels):
    c=read(conf);plan=solve(c)
    if not finish:
        out.mkdir(parents=True,exist_ok=False);(out/'frames').mkdir();save(out/'cycle.json',c)
        exe=os.getenv('BLENDER_BIN') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
        with (out/'log').open('w') as f:
            subprocess.run([exe,'-b','-t','8','--factory-startup','--disable-autoexec','--python-exit-code','1','-P',Path(__file__).with_name('mechanism_scene.py').resolve(),'--',out],stdout=f,stderr=subprocess.STDOUT,check=True)
    require(read(out/'cycle.json')==c,'config mismatch')
    result=inspect(out)
    if labels:
        (out/'labels').mkdir(exist_ok=True)
        subprocess.run(['swift','-module-cache-path',os.getenv('CAMERA_SWIFT_CACHE',str(out/'swift-cache')),Path(__file__).with_name('mechanism_labels.swift'),out],check=True)
    os.environ['PATH']+=os.pathsep+'/Applications/VideoFusion-macOS.app/Contents/Resources'
    for sub in ['frames']+(['labels'] if labels else []):
        target=out/(sub+'.mov')
        ff('-framerate',c['fps'],'-start_number',1,'-i',out/sub/'%04d.png','-frames:v',len(plan),'-c:v','png','-pix_fmt','rgb24',target)
        v=probe(target)[0]
        require(int(v['nb_read_frames'])==len(plan) and abs(float(v['duration'])-result['seconds'])<.001,'encoded duration')
        ff('-xerror','-i',target,'-f','null','-')
    result['status']='PASS';save(out/'qc.json',result);print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('config',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--finish-only',action='store_true');p.add_argument('--labels',action='store_true')
    a=p.parse_args();run(a.config.resolve(),a.output.resolve(),a.finish_only,a.labels)
