"""Synthetic file fixtures check release logic only, never visual quality."""
import json
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from human_gate import STAGES, verify, stages, archive_base, fingerprint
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
        if name == 'base':
            metrics = ('head_height','face_width','stature','shoulder_width','hand_length')
            spec = dict(asset='test',source_version='test',rights_evidence='test',rights_confirmed=True,
                        revision='v001',parent=None,selection='test',changes='test',
                        orientation='test',visual_checks='test',meshes={'Body':dict(boundary_edges=0)},
                        measurements={k:dict(target_mm=100,tolerance_mm=1,basis='test') for k in metrics})
            write(path/'base.json',spec)
            write(path/'import.json',dict(imported_sha256=fingerprint(path/'imported.blend'),source_sha256='a'*64))
            write(path/'topology.json',dict(status='PASS',errors=[],
                  after=dict(meshes={'Body':dict(boundaries=0)},mm={k:100 for k in metrics}),
                  evidence={k:fingerprint(path/k) for k in ('base.json','base.blend','import.json','imported.blend')}))
        if name == 'clay':
            write(path / 'report.json', dict(status='PASS', violations=[],
                  blend_file=str(path/'head.blend'), clay_renders=list(map(str,path.glob('0*.png')))))
        if name in ('rig','shot'):
            write(path / 'checks.json', dict(status='PASS', coverage='S01', frames=[1], results='fixture'))
        packet = verify(self.root,self.person,name,True)
        for slot in 'AB':
            write(path/(slot+'.json'),dict(packet=packet,reviewer=slot,observation='fixture '+slot,
                                             verdict='PASS',blockers=[]))

        if name == 'base':
            archive_base(path)

    def test_archive(self):
        self.stage('brief')
        self.stage('base')
        with self.assertRaises(FileExistsError):
            archive_base(self.folder/'base')
        (self.folder/'history'/'v001'/'base'/'base.blend').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'归档不符'):
            verify(self.root,self.person,'clay')

    def test_parent(self):
        self.stage('brief')
        self.stage('base')
        path=self.folder/'base'
        parent=self.folder/'history'/'v001'/'base'/'base.blend'
        spec=json.loads((path/'base.json').read_text())
        spec.update(revision='v002',parent='v001',parent_sha256=fingerprint(parent))
        spec['measurements']['face_width']['target_mm']=104
        write(path/'base.json',spec)
        (path/'base.blend').write_bytes(b'updated')
        report=json.loads((path/'topology.json').read_text())
        report['after']['mm']['face_width']=104
        for key in ('base.json','base.blend'):
            report['evidence'][key]=fingerprint(path/key)
        write(path/'topology.json',report)
        packet=verify(self.root,self.person,'base',True)
        with self.assertRaisesRegex(ValueError,'版本已变'):
            verify(self.root,self.person,'base')
        for slot in 'AB':
            write(path/(slot+'.json'),dict(packet=packet,reviewer=slot,observation='new '+slot,
                                             verdict='PASS',blockers=[]))
        verify(self.root,self.person,'base')
        archive_base(path)
        self.stage('clay')
        verify(self.root,self.person,'clay')
        parent.write_bytes(b'replaced')
        with self.assertRaisesRegex(ValueError,'父版本'):
            verify(self.root,self.person,'clay')

    def test_stale_audit(self):
        self.stage('brief')
        self.stage('base')
        (self.folder/'base'/'base.blend').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'检查已过期'):
            verify(self.root,self.person,'base',True)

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
