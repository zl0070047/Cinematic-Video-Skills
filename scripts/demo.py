from run import ROOT,ff,read,save,check,Path,sys,subprocess,shutil
import tempfile,copy
def run(mode,p,ok=True):
    r=subprocess.run([sys.executable,ROOT/'scripts/run.py',mode,p])
    check(r.returncode==(0 if ok else 1),'意外退出码')
    check(read(p/'build/report.json')['status']==('PASS' if ok else 'FAIL'),'错误报告状态')
p=Path(sys.argv[1] if len(sys.argv)>1 else 'demo')
p.mkdir(parents=True,exist_ok=False);(p/'media').mkdir()
shutil.copy(ROOT/'example/project.json',p)
d=read(p/'project.json')
run('plan',p)
check(len(list((p/'build/jobs').glob('*.json')))==17,'任务卡缺失')
for s,color in zip(d['shots'],['navy','orange','navy']):
    ff('-f','lavfi','-i','color='+color+':s=320x180:r=24','-frames:v','24','-c:v','png','-pix_fmt','rgb24',p/'media'/(s['id']+'.mov'))
ff('-f','lavfi','-i','sine=frequency=330:sample_rate=48000:duration=3','-af','volume=0.1',p/'mix.wav')
run('check',p);run('render',p)
with tempfile.TemporaryDirectory() as tmp:
    q=Path(tmp)
    for case in ['missing','order','duplicate','length','media']:
        z=copy.deepcopy(d);a=z['shots']
        if case=='missing':a.pop(1)
        if case=='order':a.reverse()
        if case=='duplicate':a[1]['id']=z['order'][1]='S06'
        if case=='length':a[0]['frames']=23
        if case=='media':
            (q/'media').mkdir();shutil.copy(p/'media/S06.mov',q/'media')
        save(q/'project.json',z)
        run('check' if case=='media' else 'plan',q,False)
print('DEMO PASS')
