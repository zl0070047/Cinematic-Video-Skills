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
        self.s.update(surface=False,pure3d=False,frames=9,hard=4)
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

    def votes(self,name,token):
        votes = [dict(reviewer='fixture'+i,evidence='synthetic'+i,token=token,native=True,
                      full_speed=True,blockers=[],**{'pass':True}) for i in 'AB']
        path = self.r/'reviews'/(name+'.json')
        v.write(path,dict(goal=self.p['goal'],token=token,owner_pass=True,blockers=[],votes=votes))
        return path

    def stage(self,name):
        self.prepare(name)
        result = v.collect(self.r,self.p,self.j,name)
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
            row.update(reviewer=slot,evidence='independent '+slot,native=True,verdict=verdict,
                       blockers=[] if verdict=='PASS' else ['glass'])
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
