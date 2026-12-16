"""Offline acceptance fixtures. No real reviews, DCC calls or production assets."""
from pathlib import Path
import sys
import unittest
import tempfile
import struct
import zlib
import subprocess

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'scripts'))
import pipeline as v
import reviews


def png(index):
    def chunk(k,b):
        return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
    row = b'\0'+bytes([index,64,180])*64
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',64,64,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(row*64))+chunk(b'IEND',b''))


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.r = Path(temp.name).resolve()
        self.p = v.read(BASE/'examples/project.json')
        self.p.update(width=64,height=64,shots=self.p['shots'][:1])
        self.s = self.p['shots'][0]
        self.s.update(surface=False,pure3d=False,frames=9,hard=4,risk_frames=[])
        self.s.update(cad='assembly.step',motion_reference='motion.mov')
        self.p['intentional_silence']=True
        (self.r/'assembly.step').write_bytes(b'cad fixture')
        (self.r/'motion.mov').write_bytes(b'animation fixture')
        self.j = v.plan(self.p)
        (self.r/'reference.jpg').write_bytes(b'reference')
        (self.r/'model.blend').write_bytes(b'placeholder-test')
        v.write(self.r/'project.json',self.p)

    def prepare(self,stage):
        v.write(self.r/"project.json",self.p)
        folder = v.request(self.r,self.p,self.j,stage)/'S01'
        job = v.read(folder/'job.json')
        for i in range(job['first'],job['first']+job['count']):
            (folder/('f_%06d.png'%i)).write_bytes(png(i))
        v.write(folder/'done.json',dict(seconds=1,job=v.sha(folder/'job.json')))
        return folder

    def fill(self,row,slot,verdict='PASS'):
        row.update(reviewer=slot,evidence='independent '+slot,native=True,full_speed=True,
                   verdict=verdict,blockers=[] if verdict=='PASS' else ['glass'])
        for key,item in row['results'].items():
            item['observation']='test '+key+slot
            for name in item['checks']:
                item['checks'][name]=True
            for name,region in item['regions'].items():
                region.update(native_1to1=True,passed=True,zoom_percent=150,observation='test '+name)

    def votes(self,name,token):
        inbox=reviews.prepare(self.r,name)
        for slot in 'AB':
            file=inbox/(slot+'.json')
            row=v.read(file)
            self.fill(row,slot)
            v.write(file,row)
        path=reviews.merge(self.r,name)
        d=v.read(path)
        d['owner_pass']=True
        if name=='final':
            for item in d['owner']['shots'].values():
                item.update(engineering=True,visual=True,observation='fixture verified')
            d['owner'].update(name='Owner',observation='synthetic fixture',
                file_sha256=v.sha(self.r/'runs/final/review.mov'),speed=1,
                frames_viewed=sum(s['frames'] for s in self.p['shots']),
                engineering_checked=True,visual_checked=True,full_picture=True,
                captions_checked=True,issues_closed=True,audio='SILENCE_VERIFIED')
        v.write(path,d)
        return path

    def stage(self,name):
        self.prepare(name)
        result = v.collect(self.r,self.p,self.j,name)
        if name=="batch": return
        return self.votes(name,result['token'])

    def test_editor_ticket(self):
        folder = self.prepare('still')
        path = folder/'job.json'
        v.validate_ticket(path)
        job = v.read(path)
        job['count'] = 400
        v.write(path,job)
        with self.assertRaises(ValueError):
            v.validate_ticket(path)

    def test_open_issue(self):
        self.p['open_issues']=['glass']
        with self.assertRaises(ValueError):
            v.plan(self.p)

    def packet(self,verdict='PASS'):
        self.prepare('still')
        v.collect(self.r,self.p,self.j,'still')
        inbox=reviews.prepare(self.r,'still')
        for slot in ('A','B'):
            file=inbox/(slot+'.json')
            row=v.read(file)
            self.fill(row,slot,verdict)
            v.write(file,row)
        return inbox

    def test_no_automatic_owner_vote(self):
        self.packet()
        file=reviews.merge(self.r,'still')
        self.assertFalse(v.read(file)['owner_pass'])
        with self.assertRaises(ValueError):
            self.prepare('motion')

    def test_change_after_merge(self):
        inbox=self.packet()
        file=reviews.merge(self.r,'still')
        v.write(file,dict(v.read(file),owner_pass=True))
        v.gate(self.r,self.p,self.j,'motion')
        v.write(inbox/'A.json',dict(v.read(inbox/'A.json'),verdict='REJECT'))
        with self.assertRaises(ValueError):
            self.prepare('motion')

    def test_rejection_kept(self):
        self.packet('REJECT')
        with self.assertRaises(ValueError):
            reviews.merge(self.r,'still')
        self.assertIn('glass',v.read(self.r/'reviews/still.json')['blockers'])

    def test_copied_vote(self):
        inbox=self.packet()
        (inbox/'A.json').write_bytes((inbox/'B.json').read_bytes())
        with self.assertRaises(ValueError):
            reviews.merge(self.r,'still')

    def test_changed_still(self):
        inbox=self.packet()
        next((self.r/'runs/still/S01').glob('*.png')).write_bytes(png(99))
        with self.assertRaises(ValueError):
            reviews.merge(self.r,'still')

    def test_routes(self):
        j = v.plan(v.read(BASE/'examples/project.json'))
        self.assertEqual([x['engine'] for x in j.values()],['blender','ue'])
        self.assertEqual(j['S01']['preprocess'],['three','webgpu','tsl'])
        self.assertFalse(j['S02']['preprocess'])
        self.s['kind']='mixed'
        with self.assertRaises(ValueError):
            v.plan(self.p)

    def test_no_votes_no_motion(self):
        self.prepare('still')
        v.collect(self.r,self.p,self.j,'still')
        with self.assertRaises(FileNotFoundError):
            self.prepare('motion')

    def test_user_reject(self):
        for index in range(2):
            result = subprocess.run([sys.executable,'-B',BASE/'scripts/pipeline.py','reject',self.r,'--problem','glass'],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'failure_log=',result.stderr)
        self.p.update(failure_log=v.sha(self.r/'failures.jsonl'),retest='same view')
        with self.assertRaisesRegex(ValueError,'Retired'):
            v.history(self.r,self.p)

    def test_changed_source(self):
        self.stage('still')
        (self.r/'model.blend').write_bytes(b'other')
        with self.assertRaises(ValueError):
            self.prepare('motion')

    def test_duplicate_reviewer(self):
        f = self.stage('still')
        d = v.read(f)
        d['votes'][1]['reviewer']='fixtureA'
        v.write(f,d)
        with self.assertRaises(ValueError):
            self.prepare('motion')

    def test_missing_frame(self):
        self.stage('still')
        f = self.prepare('motion')
        next(f.glob('*.png')).unlink()
        with self.assertRaises(ValueError):
            v.collect(self.r,self.p,self.j,'motion')

    def test_over_budget(self):
        self.p['budget_seconds']=1
        self.stage('still')
        self.stage('motion')
        with self.assertRaisesRegex(ValueError,'budget'):
            self.prepare('batch')

    def test_preview_real_encode(self):
        for stage in v.STAGES:
            self.stage(stage)
        self.assertEqual(v.finish(self.r,self.p,self.j,False)['status'],'NOT_RELEASED')
        with self.assertRaisesRegex(ValueError,'Preview'):
            v.finish(self.r,self.p,self.j,True)

    def test_cad_and_motion_required(self):
        for field in ('cad','motion_reference'):
            original=self.s.pop(field)
            with self.assertRaisesRegex(ValueError,'missing'):
                self.prepare('still')
            self.s[field]=original
        self.s['cad']='reference.jpg'
        with self.assertRaisesRegex(ValueError,'original CAD'):
            self.prepare('still')

    def test_changed_cad_stops_work(self):
        self.stage('still')
        (self.r/'assembly.step').write_bytes(b'revised geometry')
        with self.assertRaises(ValueError):
            self.prepare('motion')

    def test_no_manual_summary(self):
        f=self.stage('still')
        row=v.read(f)
        del row['source_hashes']
        v.write(f,row)
        with self.assertRaisesRegex(ValueError,'original'):
            self.prepare('motion')

    def test_engineering_coverage(self):
        file=self.packet()/'A.json'
        original=v.read(file)
        for name in original['results']['S01']['checks']:
            row=v.read(file)
            row['results']['S01']['checks'][name]=None
            v.write(file,row)
            with self.assertRaisesRegex(ValueError,'unchecked'):
                reviews.merge(self.r,'still')
            v.write(file,original)

    def test_no_thumbnail_or_missing_tile(self):
        file=self.packet()/'B.json'
        row=v.read(file)
        region=row['results']['S01']['regions']['0/TL']
        for z in (25,100,None):
            region['zoom_percent']=z
            v.write(file,row)
            with self.assertRaisesRegex(ValueError,'zoom'):
                reviews.merge(self.r,'still')
        del row['results']['S01']['regions']['0/TL']
        v.write(file,row)
        with self.assertRaisesRegex(ValueError,'region'):
            reviews.merge(self.r,'still')

    def test_changed_tile(self):
        inbox=self.packet()
        (inbox/'native/S01/0/TR.png').write_bytes(png(1))
        with self.assertRaises(ValueError):
            reviews.merge(self.r,'still')

    def test_full_film_and_owner(self):
        self.p['purpose']='production'
        self.p['shots'].append(dict(self.s,id='S02',start=20,hard=6,risk_frames=[2]))
        self.j=v.plan(self.p)
        for stage in v.STAGES:
            v.write(self.r/'project.json',self.p)
            out=v.request(self.r,self.p,self.j,stage)
            for key in self.j:
                folder=out/key
                job=v.read(folder/'job.json')
                for i in range(job['first'],job['first']+job['count']):
                    (folder/('f_%06d.png'%i)).write_bytes(png(i))
                v.write(folder/'done.json',dict(seconds=1,job=v.sha(folder/'job.json')))
            result=v.collect(self.r,self.p,self.j,stage)
            if stage!='batch':
                self.votes(stage,result['token'])
        token=v.finish(self.r,self.p,self.j,False)['token']
        file=self.votes('final',token)
        visual=self.r/'reviews/inbox/final'/token/'B.json'
        b=v.read(visual)
        self.assertEqual(len(b['results']['S02']['regions']),8)
        self.assertIn('15/TR',b['results']['S02']['regions'])
        from benchmark import scanlines
        tile=b['assignment']['shots']['S02']['tiles']['15/TR']
        self.assertEqual(scanlines(self.r/tile['file'])[1],26)
        self.assertEqual(v.finish(self.r,self.p,self.j,True)['status'],'RELEASE')
        original=v.read(file)
        for field,value in [('name','A'),('speed',2),('frames_viewed',17),('audio','PENDING'),
                            ('visual_checked',False),('engineering_checked',False),('full_picture',False),
                            ('captions_checked',False),('file_sha256','old'),('shots',{})]:
            v.write(file,dict(original,owner=dict(original['owner'],**{field:value})))
            with self.assertRaises(ValueError):
                v.finish(self.r,self.p,self.j,True)
        del b['results']['S02']
        v.write(visual,b)
        v.write(file,original)
        with self.assertRaises(ValueError):
            v.finish(self.r,self.p,self.j,True)

    def test_audio_required(self):
        import wave
        self.p.update(purpose='production',mix='sound.wav')
        with wave.open(str(self.r/'sound.wav'),'wb') as w:
            w.setparams((1,2,48000,0,'NONE',''))
            w.writeframes(b'\0\0'*18000)
        for stage in v.STAGES:
            self.stage(stage)
        file=self.votes('final',v.finish(self.r,self.p,self.j,False)['token'])
        with self.assertRaisesRegex(ValueError,'audio'):
            v.finish(self.r,self.p,self.j,True)
        d=v.read(file)
        d['owner']['audio']='HEARD_AND_SYNCED'
        v.write(file,d)
        self.assertEqual(v.finish(self.r,self.p,self.j,True)['status'],'RELEASE')

    def test_tamper(self):
        self.p['purpose']='production'
        for stage in v.STAGES:
            self.stage(stage)
        self.votes('final',v.finish(self.r,self.p,self.j,False)['token'])
        self.assertEqual(v.finish(self.r,self.p,self.j,True)['status'],'RELEASE')
        (self.r/'runs/final/review.mov').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            v.finish(self.r,self.p,self.j,True)

    def test_geometry_required(self):
        self.s['pure3d']=True
        with self.assertRaises(ValueError):
            v.request(self.r,self.p,v.plan(self.p),'still')


if __name__=='__main__':
    unittest.main()
