"""Synthetic file fixtures check release logic only, never visual quality."""
import json
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from human_gate import STAGES, verify, stages
from run import asset_plans, ROOT


def write(p, obj):
    p.write_text(json.dumps(obj))


class Gate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.folder = self.root / 'humans' / 'official'
        self.item = dict(id='official', kind='human', prompt='宋代官员')
        self.person = asset_plans([dict(id='S01', organic=[self.item])])[1]['tasks'][0]

    def stage(self, name):
        path = self.folder / name
        path.mkdir(parents=True)
        for key in STAGES[name].split():
            content = b'\x89PNG\r\n\x1a\n' if key.endswith('.png') else b'0000ftyp'
            (path / key).write_bytes(content + key.encode())
        if name == 'clay':
            write(path / 'report.json', dict(status='PASS', violations=[],
                  blend_file=str(path/'head.blend'), clay_renders=list(map(str,path.glob('0*.png')))))
        if name in ('rig','shot'):
            write(path / 'checks.json', dict(status='PASS', coverage='S01', frames=[1], results='fixture'))
        packet = verify(self.root,self.person,name,True)
        for slot in 'AB':
            write(path/(slot+'.json'),dict(packet=packet,reviewer=slot,observation='fixture '+slot,
                                             verdict='PASS',blockers=[]))

    def test_chain(self):
        for name in stages(self.person):
            self.stage(name)
        verify(self.root,self.person)
        (self.folder/'skin'/'skin.blend').write_bytes(b'new')
        with self.assertRaisesRegex(ValueError,'版本已变'):
            verify(self.root,self.person)

    def test_changed_footage(self):
        write(self.root/'project.json', {})
        (self.root/'media').mkdir()
        clip = self.root/'media'/'S01.mov'
        clip.write_bytes(b'first')
        for name in stages(self.person):
            self.stage(name)
        verify(self.root,self.person)
        clip.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'版本已变'):
            verify(self.root,self.person)

    def test_veto(self):
        self.stage('brief')
        b = self.folder/'brief'/'B.json'
        original = json.loads(b.read_text())
        for edit in (dict(verdict='FAIL'),dict(verdict='HOLD'),dict(blockers=['wax']),
                     dict(reviewer=' a '),dict(observation='fixture A')):
            write(b,dict(original,**edit))
            with self.assertRaises(ValueError):
                verify(self.root,self.person,'brief')
        b.unlink()
        with self.assertRaises(ValueError):
            verify(self.root,self.person,'brief')

    def test_geometry_only(self):
        for name in ('brief','base','clay'):
            self.stage(name)
        (self.folder/'clay'/'A.json').unlink()
        with self.assertRaisesRegex(ValueError,'待独立审阅'):
            verify(self.root,self.person,'rig')

    def test_head(self):
        self.person['model']['scope']='head'
        self.assertNotIn('body',stages(self.person))
        self.assertIn('clay',stages(self.person))

    def test_release(self):
        proj=json.loads((ROOT/'example/project.json').read_text())
        proj['shots'][0]['organic']=[self.item]
        write(self.root/'project.json',proj)
        for mode in ('plan','check','render'):
            result=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/run.py'),mode,str(self.root)],
                                  capture_output=True,text=True)
            self.assertEqual(result.returncode,0 if mode=='plan' else 1)
            if mode!='plan':
                self.assertIn('identity.md',result.stdout)
        self.assertFalse((self.root/'build/review.mov').exists())


if __name__=='__main__':
    unittest.main()
