import sys
import unittest
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'scripts'))
import pipeline as v


class Story(unittest.TestCase):
    def setUp(self):
        self.p=v.read(BASE/'examples/application/project.json')
        self.s=self.p['shots']
        self.f=self.s[-2]['flight']

    def test_timeline(self):
        b=v.story.board(self.p,True)
        self.assertEqual(b['frames'],408)
        self.assertEqual(len(b['shots'][-2]['flight']['poses']),96)
        self.assertEqual(b['shots'][-2]['critical'],288)

    def test_between_keys(self):
        self.f['boxes_m'].append([-.05,1,.8,.05,1.1,1.6])
        with self.assertRaisesRegex(ValueError,'clearance box'):
            v.story.board(self.p)

    def test_limits(self):
        for name in ('speed_limit_mps','roll_limit_deg','rate_limit_dps'):
            old=self.f[name]
            self.f[name]=1
            with self.assertRaises(ValueError):
                v.story.board(self.p)
            self.f[name]=old

    def test_incomplete(self):
        for idx,name in [(5,'change'),(7,'eye_anchor'),(6,'outcome'),(1,'interface')]:
            d=self.s[idx]['story']
            old=d.pop(name)
            with self.assertRaisesRegex(ValueError,name):
                v.story.board(self.p)
            d[name]=old

    def test_missing_seat(self):
        self.s.pop(3)
        with self.assertRaisesRegex(ValueError,'seated'):
            v.story.board(self.p)

    def test_plan_and_assignments(self):
        import tempfile
        self.p.update(purpose='preview',goal='demo',reference='ref.jpg',route='preview',
                      width=1280,height=720,budget_seconds=100)
        for s in self.s:
            s.update(kind='environment',scene='demo.blend',engine='blender',reason='test',
                     device='CPU',start=1,surface=False)
        self.assertEqual(len(v.plan(self.p)),8)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            v.write(root/'project.json',self.p)
            tasks=v.audit.assignments(v.api(),root,'final','demo')
            self.assertIn('swept_clearance',tasks['A']['shots']['L07']['checks'])
            self.assertIn('horizon_and_speed',tasks['B']['shots']['L07']['checks'])
            self.assertIn('eye_anchor_and_occlusion',tasks['B']['shots']['L08']['checks'])
        self.s[-2]['risk_frames']=[]
        with self.assertRaisesRegex(ValueError,'risk frames'):
            v.plan(self.p)
