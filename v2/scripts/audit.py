"""Complementary review assignments. Generate native crops, never infer a verdict."""
import tempfile


def product(s):
    return s['kind'] in ('product','mechanism','mixed') or s.get('contains_product') is True


def sources(v,root,s):
    if not product(s):
        return {}
    result={}
    for key in ('cad','motion_reference'):
        path=s.get(key)
        v.require(isinstance(path,str) and path.strip(),s['id']+' missing '+key)
        f=v.source(root,path)
        if key=='cad':
            v.require(f.suffix.lower() not in {'.png','.jpg','.jpeg','.webp','.pdf','.mov','.mp4','.gif','.txt'},
                      'A screenshot, document or movie cannot replace original CAD')
        result[key]={'path':path,'sha256':v.sha(f)}
    v.require(result['cad']['sha256']!=result['motion_reference']['sha256'],'CAD and motion cannot be identical')
    return result


def native_tiles(v,root,base,p,key,media,index,generate):
    # One decoded frame, four crops at source resolution. No scaling or overlays.
    folder=base/'native'/key/str(index)
    w,h=p['width']//2,p['height']//2
    rects={name:[x,y,w,h] for name,x,y in
           [('TL',0,0),('TR',w,0),('BL',0,h),('BR',w,h)]}
    if generate:
        folder.mkdir(parents=True,exist_ok=True)
        args=[v.tools()['ffmpeg'],'-v','error','-xerror','-n']
        if index:
            args.extend(['-ss','%.9f'%(index/p['fps'])])
        args.extend(['-i',v.source(root,media)])
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            stage=folder/temp
            for name,(x,y,ww,hh) in rects.items():
                args.extend(['-map','0:v:0','-frames:v','1','-vf',f'crop={ww}:{hh}:{x}:{y}:exact=1',
                             '-c:v','png','-update','1',stage/(name+'.png')])
            v.run(args)
            for name in rects:
                src,dst=stage/(name+'.png'),folder/(name+'.png')
                if dst.exists():
                    v.require(v.sha(src)==v.sha(dst),'Different crop exists. Archive the prior attempt.')
                else:
                    src.rename(dst)
    tiles={}
    for name,rect in rects.items():
        rel=(folder/(name+'.png')).relative_to(root).as_posix()
        path=v.source(root,rel)
        head=v.png_header(path)
        v.require(head[:8]==b'\x89PNG\r\n\x1a\n' and head[16:24]==w.to_bytes(4,'big')+h.to_bytes(4,'big'),
                  'Native tile size mismatch '+rel)
        tiles[str(index)+'/'+name]=dict(file=rel,rect=rect,sha256=v.sha(path))
    return tiles


def assignments(v,root,stage,token,generate=False):
    p=v.read(root/'project.json')
    base=root/'reviews'/'inbox'/stage/token
    a={'role':'engineering','shots':{}}
    b={'role':'commercial_visual','shots':{}}
    offset=0
    for s in p['shots']:
        key=s['id']
        if stage=='geometry' and not s['pure3d']:
            continue
        engineering=['assembly','missing_parts','intersections','floating','constraints']
        refs=sources(v,root,s)
        if refs:
            engineering+=['cad_comparison','motion_comparison']
        a['shots'][key]=dict(checks=engineering,references=refs,scene=s['scene'])
        checks=['surface','silhouette','broken_faces']
        if stage!='geometry':
            checks+=['material','reflections','captions']
        if stage in ('motion','final'):
            checks.append('continuity')
        if 'story' in s:
            d=s['story']
            a['shots'][key]['story']=d
            engineering.append('carrier_and_variant')
            if d['state'] in ('install','exploded','seated','operate'):
                engineering.append('assembly_state')
            if stage!='geometry':
                checks.append('readable_action')
                if d['state']=='effect':
                    checks.append('visible_outcome')
                if d['view']=='pov':
                    checks.append('eye_anchor_and_occlusion')
            if d['view']=='fpv':
                a['shots'][key]['flight']=s['flight']
                engineering.append('swept_clearance')
                if stage in ('motion','final'):
                    checks.extend(['horizon_and_speed','passage_readability'])
        tiles={}
        if refs and stage!='geometry':
            if stage=='still':
                files=list((root/'runs/still'/key).glob('*.png'))
                v.require(len(files)==1,'Need one hard frame '+key)
                media=files[0].relative_to(root).as_posix()
                indices=[0]
            elif stage=='motion':
                media='runs/motion/'+key+'/clip.mov'
                first,n=v.limits(p,s,'motion')
                indices=[s['start']+s['hard']-first]
            else:
                media='runs/final/review.mov'
                indices=sorted({offset+i for i in [s['hard'],*s.get('risk_frames',[])]})
            for index in indices:
                tiles.update(native_tiles(v,root,base,p,key,media,index,generate))
        b['shots'][key]=dict(checks=checks,tiles=tiles,source_hard=s['start']+s['hard'],
                             timeline_start=offset)
        if 'story' in s:
            b['shots'][key]['story']=s['story']
        offset+=s['frames']
    return {'A':a,'B':b}


def form(task):
    return {key:dict(checks={name:None for name in shot['checks']},observation='',
                     regions={name:dict(native_1to1=False,zoom_percent=None,observation='',passed=None)
                              for name in shot.get('tiles',{})})
            for key,shot in task['shots'].items()}


def note(v,value,why):
    v.require(isinstance(value,str) and value.strip().casefold() not in
              ('','pending','pass','ok','n/a','未检查','未验证','通过','无','待审','-'),why)


def validate(v,row,task):
    v.require(row['assignment']==task,'Wrong role, sources or changed crops')
    results=row['results']
    v.require(results.keys()==task['shots'].keys(),'Shot coverage incomplete')
    for key,shot in task['shots'].items():
        item=results[key]
        note(v,item['observation'],key+' missing shot evidence')
        checks=item['checks']
        v.require(set(checks)==set(shot['checks']) and all(x is True for x in checks.values()),
                  key+' unchecked item')
        v.require(item['regions'].keys()==shot.get('tiles',{}).keys(),key+' missing native region')
        for region,r in item['regions'].items():
            v.require(r['passed'] is True and r['native_1to1'] is True and type(r['zoom_percent']) in (int,float)
                      and 100<r['zoom_percent']<float('inf'),key+' insufficient zoom '+region)
            note(v,r['observation'],key+' missing regional evidence '+region)


def owner_form(p):
    return dict(name='',file_sha256='',frames_viewed=None,speed=None,
                shots={s['id']:dict(engineering=None,visual=None,observation='') for s in p['shots']},
                audio='PENDING',engineering_checked=False,visual_checked=False,
                full_picture=False,captions_checked=False,issues_closed=False,observation='')


def owner(v,root,d):
    p=v.read(root/'project.json')
    o=d['owner']
    note(v,o['name'],'Owner required')
    note(v,o['observation'],'Owner viewing record required')
    v.require(o['name'].strip().casefold() not in {r['reviewer'].strip().casefold() for r in d['votes']},
              'Owner must be distinct from reviewers')
    v.require(o['file_sha256']==v.sha(v.source(root,'runs/final/review.mov')),'Owner reviewed a different file')
    v.require(type(o['frames_viewed']) is int and o['frames_viewed']==sum(s['frames'] for s in p['shots'])
              and type(o['speed']) in (int,float) and o['speed']==1,'Full playback at 1x required')
    v.require(all(o[k] is True for k in ('engineering_checked','visual_checked','full_picture',
                                         'captions_checked','issues_closed')),'Owner checks incomplete')
    v.require(set(o['shots'])=={s['id'] for s in p['shots']},'Owner shot coverage incomplete')
    for key,item in o['shots'].items():
        v.require(item['engineering'] is True and item['visual'] is True,'Owner must check both reports '+key)
        note(v,item['observation'],'Owner observation required '+key)
    if p.get('mix'):
        v.require(o['audio']=='HEARD_AND_SYNCED','Full audio and sync review required')
    else:
        v.require(p.get('intentional_silence') is True and o['audio']=='SILENCE_VERIFIED',
                  'Missing audio or unconfirmed silent brief')
