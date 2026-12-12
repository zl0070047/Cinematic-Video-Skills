import sys,copy
from pathlib import Path
from twin import read,plan,digest,check
root=Path(sys.argv[1]);src=root/'source';out=root/'result'
c=read(out/'twin.json');a=plan(src,c)
for field,value in [('fps',0),('scan_width',.4),('xray_alpha',1),('phases',c['phases'][:-1])]:
    try:plan(src,dict(c,**{field:value}))
    except ValueError:pass
    else:raise AssertionError(field)
check(a==read(out/'plan.json'),'plan')
for r in a:
    f=out/'frames'/('%04d.png'%r['frame'])
    if r['phase']=='real':check(digest(f)==digest(src/'frames'/('%04d.png'%r['source'])),'return')
for phase in ('drive','gear','slide'):
    check(len({r['note'] for r in a if r['phase']==phase})>1,'stale '+phase)
for phase in ('scan','restore','xray'):
    check(len({digest(out/'frames'/('%04d.png'%r['frame'])) for r in a if r['phase']==phase})>5,'frozen '+phase)
print('PASS: timing, recovery, dynamic measurements, scan and invalid configuration')
