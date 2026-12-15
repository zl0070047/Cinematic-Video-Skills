import argparse,json,shutil,subprocess,sys,os,hashlib
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1]
def read(p): return json.loads(p.read_text(encoding='utf8'))
def save(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def check(ok,msg):
    if not ok: raise ValueError(msg)
def tool(name,*args):
    exe=shutil.which(name)
    check(exe,'缺少 '+name)
    return subprocess.check_output([exe,'-v','error',*map(str,args)],stderr=subprocess.STDOUT)
def ff(*args): return tool('ffmpeg','-nostdin','-y',*args)
def probe(p):
    check(p.is_file(),'缺少素材 '+str(p))
    return json.loads(tool('ffprobe','-count_frames','-show_streams','-of','json',p))['streams']
def validate(d):
    import re
    for k in ['width','height','fps','total']:
        check(type(d[k]) is int and d[k]>0,k+' 必须为正整数')
    shots=d['shots']; ids=[s['id'] for s in shots]
    check(ids and ids==d['order'],'镜头缺失或错序，预期 %s，实际 %s'%(d['order'],ids))
    check(len(set(ids))==len(ids),'镜号重复')
    pos=0; timeline=[]
    for s in shots:
        k=s['id']
        check(re.fullmatch('S[A-Za-z0-9_-]+',k),'非法镜号')
        for field in ['action','subject','end']: check(s[field].strip(),k+' 缺 '+field)
        check(type(s['frames']) is int and s['frames']>0,k+' 帧数错误')
        check(set(s['skills'])<=set(catalog),k+' 未知技能')
        timeline.append(dict(**s,start=pos,stop=pos+s['frames'],file='media/'+k+'.mov'))
        pos+=s['frames']
    check(pos==d['total'],'总帧数不符')
    check(d.get('mix') in (None,'mix.wav'),'mix 仅支持 mix.wav 或 null')
    return timeline
catalog={s['skill']:s for s in read(ROOT/'skills.json')}
def asset_plans(shots):
    """Collect generation inputs only. Never submit jobs or persist credentials."""
    import re
    models={}
    for shot in shots:
        sid=shot['id']
        items=shot.get('organic',[])
        check(isinstance(items,list),sid+' organic 必须为数组')
        for item in items:
            check(isinstance(item,dict),sid+' organic 资产格式错误')
            key=item.get('id')
            check(isinstance(key,str) and re.fullmatch('[a-zA-Z0-9_-]+',key),sid+' 资产 id 无效')
            kind=item.get('kind')
            check(kind in ('human','animal','plant'),sid+' '+key+' 需标明 human、animal 或 plant')
            prompt=item.get('prompt')
            check(isinstance(prompt,str) and prompt.strip(),sid+' '+key+' 缺少描述')
            refs=item.get('refs',[])
            check(isinstance(refs,list) and all(isinstance(x,str) and x.strip() and
                  not Path(x).is_absolute() and '..' not in Path(x).parts for x in refs),
                  sid+' '+key+' refs 须为项目相对路径数组')
            model=dict(id=key,kind=kind,prompt=prompt.strip(),refs=refs)
            if kind=='human':
                model['style']=item.get('style','realistic')
                check(model['style'] in ('realistic','stylized'),key+' style 应为 realistic 或 stylized')
                if model['style']=='realistic':
                    model['scope']=item.get('scope','full')
                    check(model['scope'] in ('head','full'),key+' scope 应为 head 或 full')
            row=models.setdefault(key.lower(),dict(model=model,shots=[]))
            check(row['model']==model,sid+' '+key+' 与已有资产定义冲突，请统一或更换 id')
            if sid not in row['shots']:row['shots'].append(sid)
    humans,other=[],[]
    for row in models.values():
        (humans if row['model'].get('style')=='realistic' else other).append(row)
    return dict(provider='Tripo',mode='plan',tasks=other),dict(provider='standard-base',mode='plan',tasks=humans)

def tripo_plan(shots):
    return asset_plans(shots)[0]

def video(p,n,final=False):
    streams=probe(p)
    check([v['codec_type'] for v in streams]==(['video','audio'] if final and d.get('mix') else ['video']),str(p)+' 轨道错误')
    v=streams[0]
    check((v['width'],v['height'],Fraction(v['avg_frame_rate']),int(v['nb_read_frames']))==(d['width'],d['height'],d['fps'],n),str(p)+' 尺寸、平均帧率或帧数错误')
    check(abs(float(v['duration'])-n/d['fps'])<=0.5/d['fps'],str(p)+' 时长错误')
    if len(streams)>1: sound(streams[1])
    return [v.get(k) for k in ['codec_name','pix_fmt','time_base','profile','color_space']]
def sound(a):
    check(a['codec_type']=='audio' and int(a['sample_rate'])==48000 and abs(float(a['duration'])-d['total']/d['fps'])<=1/d['fps'],'音频采样率或长度不符')
def main():
    t=validate(d)
    plan,people=asset_plans(t)
    save(b/'human-plan.json',people)
    report['human_models']=len(people['tasks'])
    save(b/"tripo-plan.json",plan)
    report["tripo_models"]=len(plan["tasks"])
    jobs=b/'jobs';jobs.mkdir(exist_ok=True)
    save(b/'timeline.json',t)
    for k,s in catalog.items():
        save(jobs/(k+'.json'),dict(**s,project=d['title'],fps=d['fps'],assigned=[x for x in t if k in x['skills']],context='../../project.json'))
    report.update(count=len(t),frames=d['total'])
    if cmd=='plan':return
    from human_gate import verify
    for person in people['tasks']:
        verify(root,person)
    if cmd=='render':
        from quality_gate import before_batch
        report['scope']=before_batch(root)
    sig=None
    for x in t:
        info=video(root/x['file'],x['frames'])
        check(not sig or info==sig,x['id']+' 编码参数不一致')
        sig=info
    if d.get('mix'):sound(probe(root/'mix.wav')[0])
    if cmd=='check':return
    lst=b/'cuts.txt'
    lst.write_text(''.join("file '../"+x['file']+"'\n" for x in t))
    tmp=b/'candidate.mov'
    audio=['-i',root/'mix.wav','-map','0:v','-map','1:a','-c:a','pcm_s16le'] if d.get('mix') else ['-an']
    ff('-f','concat','-safe','0','-i',lst,*audio,'-c:v','copy',tmp)
    video(tmp,d['total'],True)
    ff('-xerror','-i',tmp,'-f','null','-')
    with tmp.open('rb') as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    report.update(sha256=h.hexdigest(),review='人工审片待完成')
    tmp.replace(b/'review.mov')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=['plan','check','render']);ap.add_argument('project',type=Path)
    args=ap.parse_args();cmd=args.mode;root=args.project.resolve()
    if not root.is_dir():sys.exit('项目目录不存在')
    b=root/'build';b.mkdir(exist_ok=True)
    report={'mode':cmd,'status':'FAIL','release':'NOT_RELEASED'}
    try:
        d=read(root/'project.json');main();report['status']='PASS'
    except Exception as e:
        report['error']=e.output.decode(errors='replace')[-1200:] if isinstance(e,subprocess.CalledProcessError) else str(e)
    save(b/'report.json',report);print(report)
    if cmd=='render' and report['status']=='PASS':print('TECHNICAL PASS ONLY — NOT RELEASED')
    sys.exit(int(report['status']!='PASS'))
