"""01.5 Reproject an 01.4 rig and composite with its Cycles frames on macOS."""
import csv,sys,os,subprocess,shutil,argparse,struct,tempfile
from pathlib import Path
from assets import digest
from run import read,save,ff,probe,check
from mechanism import inspect
here=Path(__file__).resolve().parent
def plan(src,c):
    spec=read(src/'cycle.json');n,z=spec['teeth']
    with (src/'measured.csv').open() as f:rows=list(csv.DictReader(f))
    check((spec['width'],spec['height'])==(720,404),'requires 720x404 demo')
    check(0<c['xray_alpha']<.75 and .003<=c['scan_width']<=.2,'appearance')
    check(type(c['fps'])==int and c['fps']>0,'fps')
    check([x[0] for x in c['phases']]=='real scan wire xray drive gear link slide restore real'.split(),'phase sequence')
    data=[];last=1
    for k,a,b,count in c['phases']:
        check(all(type(x)==int for x in (a,b,count)) and last==a and a<=b<=len(rows) and count>=2,'phase ranges')
        last=b
        for j in range(count):
            t=j/(count-1);f=round(a+t*(b-a));r=rows[f-1]
            num=lambda key:float(r[key])
            travel=num('actual_x')-float(rows[0]['actual_x'])
            notes=dict(drive=f"{n}T   {num('actual_input_deg'):+.1f}°",gear=f"{z}T   {num('actual_output_deg')-180:+.1f}°",link=f"{num('actual_length_mm'):.2f} mm",slide=f"{travel:.2f} mm")
            data.append(dict(frame=len(data)+1,phase=k,source=f,u=t*t*(3-2*t),note=notes.get(k,''),travel=f"X  {travel:05.2f} mm"))
    check(last==len(rows),'missing reset')
    return data
def main(src,config,out):
    c=read(config);data=plan(src,c);check(inspect(src)['final_mm']<.0001,'reset')
    out.mkdir(parents=True,exist_ok=False);frames=out/'frames';frames.mkdir()
    save(out/'plan.json',data);save(out/'twin.json',c)
    exe=os.getenv('BLENDER_BIN') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
    os.environ['PATH']+=os.pathsep+'/Applications/VideoFusion-macOS.app/Contents/Resources'
    with (out/'projection.log').open('w') as log:
        subprocess.run([exe,'-b','--factory-startup','--disable-autoexec',src/'mechanism.blend','--python-exit-code','1','-P',here/'twin_project.py','--',out],stdout=log,stderr=subprocess.STDOUT,check=True)
    geo=read(out/'projection.json')
    with (out/'anchors.csv').open('w') as fp:
        writer=csv.writer(fp);writer.writerow(['output','source','part','x_px','y_px','value'])
        for row in data:
            k=row['phase'];groups=['drive','gear','link','slide']
            if k not in groups:continue
            g=geo[str(row['source'])];g=geo[g] if isinstance(g,str) else g
            x,y=g['anchors'][7 if k=='slide' else groups.index(k)];check(0<x<720 and 0<y<404,'anchor outside')
            writer.writerow([row['frame'],row['source'],k,x,y,row['note']])
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['swiftc','-module-cache-path',os.getenv('CAMERA_SWIFT_CACHE',tmp+'/cache'),here/'twin.swift','-o',tmp+'/paint'],check=True)
        subprocess.run([tmp+'/paint',out,src],check=True)
    for row in data:
        p=frames/('%04d.png'%row['frame'])
        check(struct.unpack('>II',p.read_bytes()[16:24])==(720,404),'size')
        if row['phase']=='real':check(digest(p)==digest(src/'frames'/('%04d.png'%row['source'])),'material mismatch')
    check(digest(frames/'0001.png')==digest(frames/('%04d.png'%len(data))),'loop mismatch')
    movie=out/'twin.mov'
    ff('-framerate',c['fps'],'-start_number',1,'-i',frames/'%04d.png','-c:v','png','-pix_fmt','rgb24',movie)
    v=probe(movie)[0];check(int(v['nb_read_frames'])==len(data) and abs(float(v['duration'])-len(data)/c['fps'])<.001,'duration')
    ff('-xerror','-i',movie,'-f','null','-')
    ff('-i',movie,'-filter_complex','split[x][y];[x]palettegen[p];[y][p]paletteuse=dither=bayer','-loop','0',out/'twin.gif')
    subprocess.run([exe,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1','-P',here/'twin_edit.py','--',out],check=True)
    save(out/'qc.json',dict(status='PASS',source_sha256=digest(src/'mechanism.blend'),frames=len(data),seconds=len(data)/c['fps'],real_frames_match=True,loop_match=True))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['source','config','out']:p.add_argument(name,type=Path)
    args=p.parse_args();main(args.source.resolve(),args.config.resolve(),args.out.resolve())
