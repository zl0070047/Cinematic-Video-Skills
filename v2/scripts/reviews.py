"""Local handoff. No network, automatic votes, or owner approval."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import pipeline as v


def evidence(root,stage):
    p = v.read(root/'project.json')
    jobs = v.plan(p)
    files = {p['reference']:v.sha(v.source(root,p['reference']))}
    if stage=='geometry':
        ctx = v.context(root,p,jobs)
        v.require(any(j['checks'] for j in jobs.values()),'No geometry review requested')
        for key,j in jobs.items():
            if j['checks']:
                for f in ('front.png','left.png','right.png','top.png','report.json'):
                    name = 'geometry/'+key+'/'+f
                    files[name] = v.sha(v.source(root,name))
        token = ctx
    else:
        ctx = v.gate(root,p,jobs,'batch' if stage=='final' else stage)
        receipt = v.checked(root,stage,ctx)
        if stage=='final':
            batch = v.checked(root,'batch',ctx)
            v.require(receipt['batch']==v.fingerprint(batch),'Changed batch')
            expected = {'runs/final/review.mov'}
        elif stage=='motion':
            expected = {'runs/motion/'+key+'/clip.mov' for key in jobs}
        else:
            expected = set()
            for key in jobs:
                folder = root/'runs'/'still'/key
                frames = list(folder.glob('*.png'))
                v.require(len(frames)==1,'Need exactly one still per shot')
                expected.add(frames[0].relative_to(root).as_posix())
        v.require(expected<=receipt['files'].keys(),'Incomplete review files')
        for name in sorted(expected):
            files[name] = receipt['files'][name]
        token = v.fingerprint(receipt)
    return dict(stage=stage,token=token,goal=p['goal'],files=files,
                full_speed_required=stage in ('motion','final'))


def prepare(root,stage):
    request = evidence(root,stage)
    base = root/'reviews'/'inbox'/stage/request['token']
    v.require(not (root/'reviews'/(stage+'.json')).exists(),'Keep existing review. Archive before re-review.')
    v.require(not any((base/(k+'.json')).exists() for k in 'AB'),'Review already prepared')
    assignments=v.audit.assignments(v,root,stage,request['token'],generate=True)
    base.mkdir(parents=True,exist_ok=True)
    for slot in ('A','B'):
        v.write(base/(slot+'.json'),dict(request=request,slot=slot,assignment=assignments[slot],results=v.audit.form(assignments[slot]),reviewer='',evidence='',
                verdict='PENDING',native=False,full_speed=False,blockers=[]))
    return base


def merge(root,stage):
    req = evidence(root,stage)
    base = root/'reviews'/'inbox'/stage/req['token']
    target = root/'reviews'/(stage+'.json')
    assignments=v.audit.assignments(v,root,stage,req['token'])
    votes = []
    sources = {}
    for slot in ('A','B'):
        path = base/(slot+'.json')
        raw = path.read_bytes()
        row = json.loads(raw)
        v.require(row['request']==req and row['slot']==slot,'Wrong request or slot')
        v.require(row['verdict'] in ('PASS','REJECT'),'Pending review '+slot)
        v.require(isinstance(row['blockers'],list) and all(isinstance(b,str) and b.strip() for b in row['blockers']),
                  'Invalid blocker list')
        accepted = row['verdict']=='PASS'
        if accepted:
            v.audit.validate(v,row,assignments[slot])
            v.require(row['native'] is True and not row['blockers'] and
                      (not req['full_speed_required'] or row['full_speed'] is True),'Incomplete PASS')
        else:
            v.require(row['blockers'],'Describe the blocking defect')
        vote = {k:row[k] for k in ('reviewer','evidence','native','full_speed','blockers')}
        vote.update(token=req['token'],**{'pass':accepted})
        votes.append(vote)
        sources[slot] = hashlib.sha256(raw).hexdigest()
    for key in ('reviewer','evidence'):
        values = {r[key].strip().casefold() for r in votes}
        v.require(len(values)==2 and all(values),'Need distinct '+key)
    result = dict(goal=req['goal'],token=req['token'],votes=votes,owner_pass=False,
                  blockers=[b for row in votes for b in row['blockers']],source_hashes=sources)
    if stage=='final':
        result['owner']=v.audit.owner_form(v.read(root/'project.json'))
    with target.open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    v.require(not result['blockers'],'Rejected. Keep originals and record reject before retesting.')
    return target


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','merge'])
    parser.add_argument('root',type=Path)
    parser.add_argument('stage',choices=['geometry','still','motion','final'])
    args=parser.parse_args()
    try:
        if args.action=='prepare':
            print('REVIEW_REQUIRED',prepare(args.root.resolve(),args.stage))
        else:
            print('OWNER_REVIEW_REQUIRED',merge(args.root.resolve(),args.stage))
    except (v.subprocess.SubprocessError,OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        sys.exit('HOLD '+str(exc))
