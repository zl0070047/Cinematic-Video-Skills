"""No local applications, network, admin rights or home directory changes."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'scripts'))
import pipeline as v


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='Setup 空格 ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = dict(os.environ,CODEX_HOME=str(self.root/'isolated codex'),PATH='',
                        CVS_CONFIG=str(self.root/'missing.json'))
        self.target = self.root/'isolated codex'/'skills'/'cinematic-video-v2'

    def launch(self,script,*args,ok=True):
        r = subprocess.run([sys.executable,'-B',str(script),*map(str,args)],env=self.env,
                           cwd=self.root,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.assertEqual(r.returncode==0,ok,r.stderr)
        return r.stdout

    def test_install_empty_path_and_repeat(self):
        self.launch(BASE/'install.py','--check')
        self.assertFalse(self.target.exists())
        self.launch(BASE/'install.py')
        self.launch(BASE/'install.py')
        self.launch(self.target/'install.py','--check')
        j=json.loads(self.launch(self.target/'scripts/pipeline.py','plan',self.target/'examples'))
        self.assertEqual(j['S02']['engine'],'ue')
        self.launch(self.target/'scripts/pipeline.py','preflight','--profile','plan')

    def test_preserve_edits(self):
        self.launch(BASE/'install.py')
        file = self.target/'SKILL.md'
        file.write_bytes(b'my local changes')
        self.launch(BASE/'install.py',ok=False)
        self.assertEqual(file.read_bytes(),b'my local changes')

    def test_modified_source_not_installed(self):
        src = self.root/'damaged'
        shutil.copytree(BASE,src)
        (src/'scripts/cycles.py').unlink()
        self.launch(src/'install.py',ok=False)
        self.assertFalse(self.target.exists())

    def test_first_use_no_tools(self):
        self.launch(BASE/'install.py')
        self.launch(self.target/'start.py','--profile','plan')
        self.env.pop('CVS_CONFIG')
        self.env['HOME']=str(self.root)
        self.env['USERPROFILE']=str(self.root)
        self.env.pop('THREE_DIR',None)
        self.launch(self.target/'start.py','--profile','surface')

    def test_missing_dependency_guidance(self):
        self.env['FFMPEG_BIN']=str(self.root/'missing')
        self.env['FFPROBE_BIN']=str(self.root/'missing')
        self.env.pop('CVS_CONFIG')
        self.env['HOME']=self.env['USERPROFILE']=str(self.root)
        output=self.launch(BASE/'start.py','--profile','media',ok=False)
        self.assertIn(b'https://ffmpeg.org/download.html',output)

    def test_bind_only_local(self):
        self.env.pop('FFMPEG_BIN',None)
        self.launch(BASE/'start.py','--bind','ffmpeg='+sys.executable)
        settings=Path(self.env['CVS_CONFIG'])
        self.assertEqual(v.read(settings),dict(ffmpeg=sys.executable))
        self.launch(BASE/'start.py','--bind','ue=relative',ok=False)
        self.assertEqual(v.read(settings),dict(ffmpeg=sys.executable))

    def test_bands(self):
        from benchmark import grade
        self.assertEqual(len(set(grade(n) for n in (0.1,1,3))),3)
        with self.assertRaises(ValueError):
            grade(0)

    def test_bundle(self):
        from surface import modules
        import zipfile
        bundle=BASE/'vendor/three-r180.zip'
        self.assertEqual(len(modules(bundle)),3)
        with zipfile.ZipFile(bundle) as z:
            self.assertIn(b'MIT License',z.read('LICENSE'))

    def test_dest(self):
        self.launch(BASE/'install.py','--dest',self.root/'other')
        self.assertTrue((self.root/'other/cinematic-video-v2/SKILL.md').exists())
        self.assertFalse(self.target.exists())

    def test_priority_and_invalid_path(self):
        cfg = self.root/'tools.json'
        v.write(cfg,dict(ffmpeg=sys.executable))
        with patch.dict(os.environ,{'CVS_CONFIG':str(cfg)},clear=True):
            self.assertEqual(Path(v.tools()['ffmpeg']),Path(sys.executable))
            os.environ['FFMPEG_BIN']=str(self.root/'missing')
            self.assertIsNone(v.tools()['ffmpeg'])
            os.environ['FFMPEG_BIN']='relative'
            with self.assertRaises(ValueError):
                v.tools()

    def test_media_without_blender(self):
        report=dict(ffmpeg='ffmpeg',ffprobe='ffprobe')
        self.assertFalse(v.readiness('media',report))
        self.assertTrue(v.readiness('blender',report))
        self.assertTrue(v.readiness('surface',report))

    def test_ue_missing_and_disabled(self):
        import ue_check
        shot=v.read(BASE/'examples/project.json')['shots'][1]
        path=self.root/shot['scene']
        v.write(path,{'Plugins':[]})
        with self.assertRaisesRegex(ValueError,'Missing map'):
            ue_check.project_checks(self.root,shot)
        for key in shot['dependencies']:
            v.write(self.root/key,{'fixture':True})
        report=ue_check.project_checks(self.root,shot)
        self.assertEqual(report['status'],'FILES_ONLY')
        self.assertIn('MovieRenderPipeline',report['verify_in_editor'])
        v.write(path,{'Plugins':[dict(Name='MovieRenderPipeline',Enabled=False)]})
        with self.assertRaisesRegex(ValueError,'disabled'):
            ue_check.project_checks(self.root,shot)

    def test_upgrade(self):
        self.launch(BASE/'install.py')
        manifest=self.target/'manifest.json'
        v.write(manifest,dict(v.read(manifest),version='2.0.0-alpha.1'))
        self.launch(BASE/'install.py',ok=False)
        self.launch(BASE/'install.py','--upgrade')
        self.assertEqual(v.read(manifest),v.read(BASE/'manifest.json'))
        backup=list((self.target.parent.parent/'cinematic-video-backups').glob('*/*/manifest.json'))
        self.assertEqual(len(backup),1)
        self.assertEqual(v.read(backup[0])['version'],'2.0.0-alpha.1')

    def test_failed_upgrade_rolls_back(self):
        self.launch(BASE/'install.py')
        sys.path.insert(0,str(BASE))
        import install
        stage=self.root/'broken-stage'
        with self.assertRaises(OSError):
            install.publish(stage,self.target,install.verify(self.target))
        self.assertEqual(install.verify(self.target),install.verify(BASE))

    def test_platform_paths(self):
        with patch.object(v.sys,'platform','win32'):
            self.assertTrue(str(next(v.candidates('ue'), 'missing'))=='missing' or sys.platform=='win32')
        with patch.object(v.sys,'platform','linux'):
            self.assertEqual(list(v.candidates('blender')),[])

    def test_no_silent_metal_fallback(self):
        j=v.plan(v.read(BASE/'examples/project.json'))
        r=dict(ue='ue',blender='blender',ffmpeg='ff',ffprobe='fp',runtime=dict(metal='not_enumerated'))
        (self.root/'surfaces').mkdir()
        (self.root/'surfaces/S01.png').write_bytes(b'cached')
        errors=v.readiness('project',r,None,{'S01':j['S01']},self.root)
        self.assertEqual(len(errors),1)
        self.assertIn('METAL',errors[0])


if __name__=='__main__':
    unittest.main()
