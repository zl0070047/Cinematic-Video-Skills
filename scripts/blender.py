"""Single-axis Blender shot adapter. Invoke with Python, not Blender."""
from run import ROOT,Path,sys,os,shutil,subprocess,read,save,check,ff,validate,probe
import argparse,math,tempfile
def prepare(p,d):
    timeline=validate(d);c=d['blender']
    check(c['axis'] in ('X','Y','Z') and c['object'].strip(),'需要对象名和 X/Y/Z')
    check(type(c['samples'])==int and c['samples']>0,'samples 必须是正整数')
    check(math.isfinite(c['distance']) and c['distance']!=0,'distance 无效')
    if c['scene']=='builtin:handle':
        check(c['object']=='Carrier' and c['axis']=='Z' and 0<c['distance']<=.035,'内置模型仅支持 Carrier Z 正向，最大 0.035 m')
    else:
        src=(p/c['scene']).resolve()
        check(p in src.parents and src.suffix=='.blend' and src.is_file(),'需要项目内的 blend 文件')
    last=None
    for x in timeline:
        a,b=x['motion']
        check('blender-automation' in x['skills'],x['id']+' 未指派 Blender')
        check(0<=a<=1 and 0<=b<=1 and (x['frames']>1 or a==b),x['id']+' 行程或帧数错误')
        check(last is None or last==a,x['id']+' 起点与上镜终点不连续')
        last=b
    return timeline
def execute(p):
    d=read(p/'project.json');tl=prepare(p,d)
    from quality_gate import before_batch
    print(before_batch(p.resolve()))
    exe=os.environ.get('BLENDER_BIN') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
    check(Path(exe).is_file(),'请设置 BLENDER_BIN 为 Blender 可执行文件绝对路径')
    for t in ('ffmpeg','ffprobe'):
        if not shutil.which(t):os.environ['PATH']+=os.pathsep+'/Applications/VideoFusion-macOS.app/Contents/Resources'
        check(shutil.which(t),'缺少 '+t)
    def stage(action):subprocess.run([sys.executable,ROOT/'scripts/run.py',action,p],check=True)
    check(not (p/'scene.blend').exists() and not (p/'media').exists(),'输出已存在，请复制 project.json 和源素材到新目录再运行')
    stage('plan')
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        out=Path(tmp);media=out/'media';media.mkdir()
        with (p/'build/blender.log').open('w') as log:
            subprocess.run([exe,'-b','-t','8','--factory-startup','-noaudio','--disable-autoexec','--python-exit-code','1','-P',ROOT/'scripts/scene.py','--',p/'project.json',out],stdout=log,stderr=subprocess.STDOUT,check=True)
        for x in tl:
            target=media/(x['id']+'.mov')
            ff('-framerate',d['fps'],'-start_number',x['start']+1,'-i',out/'f%05d.png','-frames:v',x['frames'],'-c:v','png','-pix_fmt','rgb24',target)
            check(int(probe(target)[0]['nb_read_frames'])==x['frames'],'输出不完整 '+x['id'])
        (out/'scene.blend').rename(p/'scene.blend');media.rename(p/'media')
    stage('render')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('project',type=Path)
    p=parser.parse_args().project.resolve()
    try:execute(p)
    except Exception as e:
        print(getattr(e,'output',None) or str(e),file=sys.stderr);sys.exit(1)
