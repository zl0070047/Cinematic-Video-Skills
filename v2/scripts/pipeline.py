"""Independent shot dispatcher. Python 3.9+, no legacy imports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
STAGES = ('still', 'motion', 'batch')

# UE also loads this file with runpy, outside the scripts import path.
import importlib.util
_AUDIT_SPEC = importlib.util.spec_from_file_location('cvs_audit', HERE/'audit.py')
audit = importlib.util.module_from_spec(_AUDIT_SPEC)
_AUDIT_SPEC.loader.exec_module(audit)
_STORY_SPEC = importlib.util.spec_from_file_location('cvs_story', HERE/'story.py')
story = importlib.util.module_from_spec(_STORY_SPEC)
_STORY_SPEC.loader.exec_module(story)
from types import SimpleNamespace
def api():
    return SimpleNamespace(**globals())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(f.name, path)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def source(root, name):
    p = (root / name).resolve()
    require(root in p.parents and p.is_file() and p.stat().st_size, 'Missing or outside project: '+str(name))
    return p


def config_path():
    return Path(os.getenv('CVS_CONFIG') or Path.home()/'.config'/'cinematic-video-v2'/'tools.json').expanduser()


def settings():
    file = config_path()
    if not file.exists() and not os.getenv('CVS_CONFIG'):
        return {}
    data = read(file)
    require(isinstance(data,dict) and set(data)<=set(('blender','ue','ffmpeg','ffprobe','three')),
            'Expected keys blender, ue, ffmpeg, ffprobe or three in '+str(file))
    for key,value in data.items():
        require(isinstance(value,str) and Path(value).expanduser().is_absolute(), 'Expected absolute path for '+key)
    return data


def candidates(key):
    if sys.platform=='darwin':
        if key=='blender':
            yield Path('/Applications/Blender.app/Contents/MacOS/Blender')
        elif key=='ue':
            yield from Path('/Users/Shared/Epic Games').glob('UE_*/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor')
        else:
            for folder in ('/opt/homebrew/bin','/usr/local/bin'):
                yield Path(folder)/key
    elif sys.platform=='win32':
        base = Path(os.environ.get('ProgramFiles',r'C:\Program Files'))
        if key=='blender':
            yield from (base/'Blender Foundation').glob('Blender */blender.exe')
        elif key=='ue':
            yield from (base/'Epic Games').glob('UE_*/Engine/Binaries/Win64/UnrealEditor.exe')


def tools():
    result = {}
    cfg = settings()
    for key,binary in [('blender','blender'),('ue','UnrealEditor'),('ffmpeg','ffmpeg'),('ffprobe','ffprobe')]:
        explicit = os.getenv(key.upper()+'_BIN') or cfg.get(key)
        if explicit:
            path = Path(explicit).expanduser()
            require(path.is_absolute(),key.upper()+'_BIN requires an absolute path')
        else:
            found = shutil.which(binary)
            options = [Path(found)] if found else [f for f in candidates(key) if f.is_file()]
            # Do not silently select an incompatible editor installation.
            path = options[0] if len(options)==1 else None
        result[key] = str(path) if path and path.is_file() and os.access(path,os.X_OK) else None
    return result


def three_root(override=None):
    path = override or os.getenv('THREE_DIR') or settings().get('three')
    return Path(path).expanduser().resolve() if path else HERE.parent/'vendor'/'three-r180.zip'


def readiness(profile,report,three=None,jobs=None,root=None):
    needed = set()
    if profile in ('media','blender','ue','project'):
        needed.update(('ffmpeg','ffprobe'))
    if profile in ('blender','ue'):
        needed.add(profile)
    if profile=='project':
        needed.update(j['engine'] for j in jobs.values())
    errors = []
    for key in sorted(needed):
        if not report.get(key) or key+'_error' in report:
            errors.append('Set '+key.upper()+'_BIN to a working executable')
    if profile=='surface' or (jobs and any(j['preprocess'] and
            (not root or not (root/'surfaces'/(key+'.png')).is_file()) for key,j in jobs.items())):
        try:
            from surface import modules
            modules(three)
        except (OSError,ValueError,KeyError) as exc:
            errors.append('Three.js r180: '+str(exc))
    if jobs and root:
        import runpy
        inspect_project=runpy.run_path(str(HERE/'ue_check.py'))['project_checks']
        for key,j in jobs.items():
            if j['engine']=='ue':
                try:
                    report.setdefault('ue_projects',{})[key]=inspect_project(root,j['shot'])
                except (ValueError,OSError,KeyError,TypeError) as e:
                    errors.append(key+' UE: '+str(e))
    if jobs and any(j['engine']=='blender' and j['shot']['device']=='METAL' for j in jobs.values()):
        if report['runtime']['metal']!='enumerated':
            errors.append('METAL not enumerated in background Blender. No CPU fallback.')
    return errors


def doctor(profile='all',jobs=None):
    result = tools()
    result['config'] = str(config_path())
    result['python'] = sys.version.split()[0]
    result['platform'] = sys.platform
    if profile!='all':
        needed = {profile} if not jobs else {j['engine'] for j in jobs.values()}
        if profile in ('media','blender','ue','project'):
            needed.update(('ffmpeg','ffprobe'))
        result = {k:v for k,v in result.items() if k in needed or k in ('config','platform','python')}
    result['runtime'] = dict(metal='unverified', webgpu='unverified', mrq='unverified')
    for key in ('ffmpeg','ffprobe','blender'):
        if result.get(key):
            try:
                lines = subprocess.check_output(
                    [result[key], '--version' if key=='blender' else '-version'],
                    timeout=20, stderr=subprocess.STDOUT, text=True).splitlines()
                result[key+'_version'] = next((x for x in lines if x.startswith('Blender ')), lines[0])
            except (subprocess.SubprocessError, IndexError) as e:
                result[key+'_error'] = str(e)
    if result.get('ue'):
        for parent in Path(result['ue']).parents:
            if (parent/'Build/Build.version').is_file():
                ver = read(parent/'Build/Build.version')
                result['ue_version'] = '.'.join(str(ver[x+'Version']) for x in ('Major','Minor','Patch'))
                break
    if result.get('blender') and sys.platform=='darwin':
        code = ("import bpy,json;p=bpy.context.preferences.addons['cycles'].preferences;"
                "p.compute_device_type='METAL';p.refresh_devices();"
                "print('DEVICES='+json.dumps([(d.name,d.type) for d in p.devices]))")
        try:
            log = subprocess.check_output([result['blender'],'-b','--factory-startup','--disable-autoexec',
                '--python-exit-code','1','--python-expr',code],stderr=subprocess.STDOUT,text=True,timeout=30)
            devices = json.loads(next(x[8:] for x in log.splitlines() if x.startswith('DEVICES=')))
            result['cycles_devices'] = devices
            result['runtime']['metal'] = 'enumerated' if any(x[1]=='METAL' for x in devices) else 'not_enumerated'
        except (subprocess.SubprocessError,StopIteration,ValueError):
            result['runtime']['metal'] = 'probe_failed'
    return result


def plan(p):
    require(p['purpose'] in ('production','preview') and p['shots'], 'Missing purpose or shots')
    for k in ('goal','reference','route'):
        require(isinstance(p[k], str) and p[k].strip(), k)
    for k in ('fps','width','height','budget_seconds'):
        require(type(p[k]) is int and p[k]>0, k)
    require(not (p['width']%2 or p['height']%2), 'Need even dimensions')
    require(not (p.get('open_issues') or p.get('veto')), 'Unresolved user veto or issue')
    if 'storytelling' in p or any('story' in s or 'flight' in s for s in p['shots']):
        story.board(p)
    jobs = {}
    for s in p['shots']:
        key = s['id']
        require(re.fullmatch('[A-Za-z][A-Za-z0-9_-]*', key) and key.lower() not in
                {x.lower() for x in jobs}, 'Invalid or duplicate id')
        n = s['frames']
        require(type(n) is int and n>=3 and type(s['start']) is int and s['start']>=0, key)
        require(type(s['hard']) is int and 0<=s['hard']<n, 'hard is a relative frame index')
        require(s['kind'] in ('product','mechanism','environment','mixed'), 'Unsupported shot type')
        if s['kind']=='environment' and p['purpose']=='production':
            require(type(s.get('contains_product')) is bool,'Declare contains_product for environment shots')
        require(isinstance(s.get('risk_frames',[]),list) and all(type(i) is int and 0<=i<n for i in s.get('risk_frames',[])), 'Invalid risk_frames')
        require(type(s['surface']) is bool and type(s['pure3d']) is bool, 'Declare surface and pure3d')
        engine = s.get('engine','auto')
        if engine=='auto':
            require(s['kind']!='mixed', 'Mixed shot needs a comparison and explicit engine')
            engine = 'ue' if s['kind']=='environment' else 'blender'
            reason = 'environment / sequencer' if engine=='ue' else 'product or constrained motion / Cycles'
        else:
            require(engine in ('ue','blender') and s.get('reason','').strip(), 'Explain engine choice')
            reason = s['reason']
        if engine=='blender':
            require(s['scene'].endswith('.blend') and s['device'] in ('METAL','CPU'), 'Declare .blend and device')
        else:
            require(s['scene'].endswith('.uproject') and s['map'].startswith('/Game/') and
                    s['sequence'].startswith('/Game/') and s.get('dependencies'), 'Declare UE assets')
        if s['surface']:
            require(s['binding'].strip(), 'Missing texture binding')
        jobs[key] = dict(engine=engine, reason=reason, preprocess=['three','webgpu','tsl'] if s['surface'] else [],
                         checks=['structure','clay'] if s['pure3d'] else [], post=['ffmpeg','ffprobe'],
                         frames=n, shot=s)
    return jobs


def limits(p,s,stage):
    n = s['frames']
    count = {'still':1,'motion':min(p['fps']*2, max(2,n//3), n-1),'batch':n}[stage]
    return s['start'] + min(n-count, max(0,s['hard']-count//2)), count


def stage_limit(root, action):
    # Operational stop is separate from creative inputs so approved work remains verifiable.
    f = root/'stage-limit.json'
    if not f.exists() and not f.is_symlink():
        return
    require(not f.is_symlink() and f.is_file(), 'Invalid stage limit')
    order = ('plan','geometry','surface','still','motion','batch','assemble','release')
    stop = read(f)['through']
    require(stop in order and action in order and order.index(action)<=order.index(stop),
            'Stage limit: '+str(stop)+'. Wait for user confirmation before '+action)


def camera_evidence(root,p):
    if 'camera_match' not in p:
        return [],None
    import runpy
    c=p['camera_match']
    require(isinstance(c,dict) and set(c)<={'rig','ue','anchors','sensor','fov_tol','px_tol'},
            'Invalid camera_match fields')
    files=[c[k] for k in ('rig','ue','anchors')]
    options={k:c[k] for k in ('sensor','fov_tol','px_tol') if k in c}
    r=runpy.run_path(str(HERE/'camera_match.py'))['evaluate'](
        [source(root,n) for n in files],width=p['width'],height=p['height'],**options)
    require(r['status']=='PROJECTION_ONLY','Camera mismatch: '+str({k:v['failed'] for k,v in r['views'].items() if v['failed']}))
    return files,r


def inputs(root,p,jobs):
    names = [p['reference'],*camera_evidence(root,p)[0]]
    originals = {}
    for k,j in jobs.items():
        s = j['shot']
        originals.update({item['path']:item['sha256'] for item in audit.sources(api(),root,s).values()})
        names.extend([s['scene'], *s.get('dependencies',[])])
        if s['surface']:
            names.append('surfaces/'+k+'.png')
        if s['pure3d']:
            names.append('geometry/'+k+'/report.json')
            names.extend('geometry/'+k+'/'+a+'.png' for a in ('front','left','right','top'))
    if p.get('mix'):
        names.append(p['mix'])
    originals.update({name:sha(source(root,name)) for name in set(names)-originals.keys()})
    return originals


def history(root,p):
    path = root/'failures.jsonl'
    rows = [json.loads(row) for row in path.read_text().splitlines()] if path.exists() else []
    counts = {}
    for row in rows:
        key = (row['problem'].strip().casefold(), row['route'].strip().casefold())
        counts[key] = counts.get(key,0)+1
        if row['wrong'] or counts[key]>=2:
            require(key[1]!=p['route'].strip().casefold(), 'Retired route: '+key[1])
    if rows:
        require(p.get('retest','').strip() and p.get('failure_log')==sha(path), 'Recalibrate and bind failure log')
    else:
        require(not p.get('failure_log'), 'Failure log missing')
    return rows


def context(root,p,jobs):
    history(root,p)
    return fingerprint([p,inputs(root,p,jobs),{f.name:sha(f) for f in HERE.glob('*') if f.suffix in ('.py','.html')}])


def review(root,name,token,goal):
    d = read(root/'reviews'/(name+'.json'))
    require(d['token']==token and d['goal']==goal and d['owner_pass'] is True and
            d['blockers']==[], 'Owner hold or stale review '+name)
    votes = d['votes']
    require(len(votes)==2, 'Two reviews required')
    inbox = root/'reviews'/'inbox'/name/token
    require(inbox.is_dir() and set(d.get('source_hashes',{}))=={'A','B'},'Two original role reviews required')
    assignments = audit.assignments(api(),root,name,token)
    if name=='final':
        audit.owner(api(),root,d)
    for slot,vote in zip(('A','B'),votes):
        path = inbox/(slot+'.json')
        require(sha(path)==d['source_hashes'][slot],'Changed original review '+slot)
        raw = read(path)
        audit.validate(api(),raw,assignments[slot])
        require(raw['request']['stage']==name and raw['request']['goal']==goal,'Wrong stage or goal')
        require(raw['verdict']=='PASS' and raw['slot']==slot and raw['request']['token']==token and
                all(raw[k]==vote[k] for k in ('reviewer','evidence','native','full_speed','blockers')),
                'Review differs from original '+slot)
    for field in ('reviewer','evidence'):
        vals = {v[field].strip().casefold() for v in votes}
        require(len(vals)==2 and all(vals), 'Need independent '+field)
    for v in votes:
        require(v['token']==token and v['pass'] is True and v['native'] is True and
                v['blockers']==[] and (name in ('geometry','still') or v['full_speed'] is True),
                'Rejected or incomplete review '+name)


def png_header(path):
    with path.open('rb') as f:
        return f.read(24)


def gate(root,p,jobs,stage):
    ctx = context(root,p,jobs)
    if any(j['checks'] for j in jobs.values()):
        for key,j in jobs.items():
            if j['checks']:
                report = read(root/'geometry'/key/'report.json')
                require(report['status']=='PASS' and report['scene_sha256']==sha(source(root,j['shot']['scene'])),
                        'Geometry audit failed or stale')
                views = [root/'geometry'/key/(a+'.png') for a in ('front','left','right','top')]
                require(len({sha(f) for f in views})==4 and all(png_header(f)[:8]==b'\x89PNG\r\n\x1a\n' for f in views),
                        'Need four distinct PNG views')
        review(root,'geometry',ctx,p['goal'])
    for name in STAGES[:STAGES.index(stage)]:
        receipt = checked(root,name,ctx)
        review(root,name,fingerprint(receipt),p['goal'])
        if name=='motion':
            require(receipt['estimate_seconds']<=p['budget_seconds'], 'Batch exceeds time budget')
    return ctx


def checked(root,name,ctx):
    receipt = read(root/'runs'/name/'receipt.json')
    require(receipt['context']==ctx and receipt['stage']==name and receipt['files'], 'Rebuild '+name)
    for f,h in receipt['files'].items():
        require(sha(source(root,f))==h, 'Changed output '+f)
    return receipt


def run(args,timeout=300):
    require(args[0], 'Executable missing')
    return subprocess.check_output(list(map(str,args)), timeout=timeout, text=True)


def probe(file,p,n,audio=False):
    t = tools()
    info = json.loads(run([t['ffprobe'],'-v','error','-count_frames','-show_streams','-of','json',file]))
    videos = [s for s in info['streams'] if s['codec_type']=='video']
    sounds = [s for s in info['streams'] if s['codec_type']=='audio']
    require(len(videos)==1 and len(sounds)==int(audio), 'Stream mismatch')
    v = videos[0]
    from fractions import Fraction
    require((v['width'],v['height'],int(v['nb_read_frames']),Fraction(v['avg_frame_rate']))==
            (p['width'],p['height'],n,p['fps']), 'Frame mismatch')
    if audio:
        require(int(sounds[0]['sample_rate'])==48000 and
                abs(float(sounds[0]['duration'])-n/p['fps'])<=1/p['fps'], 'Audio mismatch')
    run([t['ffmpeg'],'-v','error','-xerror','-i',file,'-f','null','-'])


def request(root,p,jobs,stage):
    stage_limit(root,stage)
    ctx = gate(root,p,jobs,stage)
    out = root/'runs'/stage
    out.mkdir(parents=True,exist_ok=False)
    for key,j in jobs.items():
        s = j['shot']
        first,n = limits(p,s,stage)
        folder = out/key
        folder.mkdir()
        job = dict(context=ctx,engine=j['engine'],scene=str(source(root,s['scene'])),
                   folder=str(folder),first=first,count=n,width=p['width'],height=p['height'],
                   fps=p['fps'],shot=s,texture=str(root/'surfaces'/(key+'.png')) if s['surface'] else None)
        write(folder/'job.json', job)
    return out


def validate_ticket(path):
    # Re-check when a deferred editor task actually starts.
    path = Path(path).resolve()
    folder = path.parent
    root = folder.parents[2]
    stage = folder.parent.name
    stage_limit(root,stage)
    p = read(root/'project.json')
    jobs = plan(p)
    j = jobs[folder.name]
    ctx = gate(root,p,jobs,stage)
    job = read(path)
    s = j['shot']
    first,n = limits(p,s,stage)
    require(job==dict(context=ctx,engine=j['engine'],scene=str(source(root,s['scene'])),
                      folder=str(folder),first=first,count=n,width=p['width'],height=p['height'],
                      fps=p['fps'],shot=s,texture=str(root/'surfaces'/(folder.name+'.png')) if s['surface'] else None),
            'Expired or altered job')
    return job


def dispatch(root,p,jobs,stage):
    out = request(root,p,jobs,stage)
    for key,j in jobs.items():
        folder = out/key
        path = folder/'job.json'
        job = validate_ticket(path)
        if j['engine']=='blender':
            start = time.monotonic()
            run([tools()['blender'],'-b','--factory-startup','--disable-autoexec',job['scene'],
                 '--python-exit-code','1','-P',HERE/'cycles.py','--',path],p['budget_seconds'])
            write(folder/'done.json',dict(seconds=time.monotonic()-start,job=sha(path)))
        else:
            # Run inside the editor that owns this project. Never open or save an unrelated map.
            code = ('import runpy; runpy.run_path('+repr(str(HERE/'queue_ue.py'))+
                ', init_globals={"JOB":'+repr(str(path))+'})')
            print('UE Python >',code)
    return dict(status='COLLECT_REQUIRED',folder=str(out))


def collect(root,p,jobs,stage):
    ctx = gate(root,p,jobs,stage)
    out = root/'runs'/stage
    require(not (out/'receipt.json').exists(),'Already collected')
    files = {}
    estimate = 0
    for key,j in jobs.items():
        folder = out/key
        validate_ticket(folder/'job.json')
        done = read(folder/'done.json')
        start,n = limits(p,j['shot'],stage)
        require(done['job']==sha(folder/'job.json') and done['seconds']>0,
                'Stale job')
        frames = sorted(folder.glob('*.png'))
        require(len(frames)==n and all(re.fullmatch(r'f_\d+\.png',f.name) for f in frames), 'PNG count')
        frames.sort(key=lambda f:int(f.stem[2:]))
        require([int(f.stem[2:]) for f in frames]==list(range(start,start+n)), 'Frame gaps')
        for i,f in enumerate(frames):
            head = png_header(f)
            require(head[:8]==b'\x89PNG\r\n\x1a\n' and int.from_bytes(head[16:20],'big')==p['width']
                    and int.from_bytes(head[20:24],'big')==p['height'],'Bad PNG dimensions')
            files[f.relative_to(root).as_posix()]=sha(f)
        run([tools()['ffmpeg'],'-v','error','-xerror','-i',frames[0],'-f','null','-'])
        estimate += done['seconds']*j['frames']/n
        if stage!='still':
            clip = folder/'clip.mov'
            digits = len(frames[0].stem)-2
            run([tools()['ffmpeg'],'-v','error','-xerror','-y','-framerate',p['fps'],'-start_number',start,
                 '-i',folder/('f_%0'+str(digits)+'d.png'),'-frames:v',n,'-c:v','copy',clip])
            probe(clip,p,n)
            files[clip.relative_to(root).as_posix()]=sha(clip)
    receipt = dict(stage=stage,context=ctx,files=files,estimate_seconds=round(estimate,3))
    write(out/'receipt.json',receipt)
    return dict(status='TECHNICAL_ONLY',token=fingerprint(receipt),estimate_seconds=estimate)


def finish(root,p,jobs,release):
    stage_limit(root,'release' if release else 'assemble')
    ctx = gate(root,p,jobs,'batch')
    batch = checked(root,'batch',ctx)
    out = root/'runs'/'final'
    candidate = out/'review.mov'
    n = sum(j['frames'] for j in jobs.values())
    if release:
        require(p['purpose']=='production','Preview cannot release')
        receipt = checked(root,'final',ctx)
        require(receipt['batch']==fingerprint(batch) and receipt['files']=={'runs/final/review.mov':sha(candidate)},
                'Candidate mismatch')
        review(root,'final',fingerprint(receipt),p['goal'])
        probe(candidate,p,n,bool(p.get('mix')))
        return dict(status='RELEASE',sha256=sha(candidate))
    out.mkdir(exist_ok=False)
    paths = out/'cuts.txt'
    clips = ['runs/batch/'+k+'/clip.mov' for k in jobs]
    require(all(c in batch['files'] for c in clips),'Unverified clips')
    paths.write_bytes(''.join("file '../../"+c+"'\n" for c in clips).encode())
    args = [tools()['ffmpeg'],'-v','error','-xerror','-f','concat','-safe',0,'-i',paths]
    if p.get('mix'):
        args.extend(['-i',source(root,p['mix']),'-map','0:v','-map','1:a','-ar',48000,'-c:a','pcm_s16le'])
    run(args+['-c:v','copy',candidate])
    probe(candidate,p,n,bool(p.get('mix')))
    receipt = dict(stage='final',context=ctx,batch=fingerprint(batch),files={'runs/final/review.mov':sha(candidate)})
    write(out/'receipt.json',receipt)
    return dict(status='NOT_RELEASED',token=fingerprint(receipt))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['board','doctor','preflight','plan','context','run','collect','assemble','release','reject','surface'])
    parser.add_argument('root',nargs='?',type=Path)
    parser.add_argument('--profile',choices=['plan','media','surface','blender','ue','project'],default='plan')
    parser.add_argument('--stage',choices=STAGES)
    parser.add_argument('--problem')
    parser.add_argument('--wrong',action='store_true')
    parser.add_argument('--shot')
    parser.add_argument('--three',type=Path)
    a = parser.parse_args()
    if a.action=='doctor':
        return doctor()
    if a.action=='preflight':
        jobs = None
        if a.profile=='project':
            require(a.root,'Supply project directory')
            jobs = plan(read(a.root/'project.json'))
        report = doctor(a.profile,jobs) if a.profile!='plan' else dict(python=sys.version.split()[0])
        errors = readiness(a.profile,report,three_root(a.three) if a.profile in ('project','surface') else None,jobs,a.root)
        if a.profile=='project':
            _,match=camera_evidence(a.root.resolve(),read(a.root/'project.json'))
            if match:
                report['camera_match']=match
        if errors:
            sys.exit('HOLD '+json.dumps(errors,ensure_ascii=False))
        return dict(status='DEPENDENCIES_ONLY',profile=a.profile,report=report)
    require(a.root,'Project directory required')
    root = a.root.resolve()
    p = read(root/'project.json')
    if a.action=='board':
        return story.board(p,True)
    if a.action=='reject':
        require(a.problem and a.problem.strip(),'Specify problem')
        path = root/'failures.jsonl'
        with path.open('a') as f:
            f.write(json.dumps(dict(problem=a.problem,route=p['route'],wrong=a.wrong,time=time.time()))+'\n')
        sys.exit('HOLD failure_log='+sha(path))
    jobs = plan(p)
    if a.action=='plan':
        return jobs
    if a.action=='surface':
        stage_limit(root,'surface')
        history(root,p)
        from surface import bake
        a.three = three_root(a.three)
        require(jobs[a.shot]['shot']['surface'] and a.three,'Check shot or Three.js package')
        return bake(a.three,root/'surfaces'/(a.shot+'.png'))
    if a.action=='context':
        return dict(token=context(root,p,jobs))
    if a.action in ('assemble','release'):
        return finish(root,p,jobs,a.action=='release')
    require(a.stage,'Specify --stage')
    if a.action=='run':
        stage_limit(root,a.stage)
        errors = readiness('project',doctor('project',jobs),three_root(),jobs,root)
        require(not errors,' / '.join(errors))
        return dispatch(root,p,jobs,a.stage)
    return collect(root,p,jobs,a.stage)


if __name__=='__main__':
    try:
        print(json.dumps(main(),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,AttributeError,OSError,subprocess.SubprocessError,IndexError,ArithmeticError) as e:
        sys.exit('HOLD '+str(e))
