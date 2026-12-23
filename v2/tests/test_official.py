"""Isolated tests of instance boundaries, stage ceilings and camera transfer."""
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'scripts'))
import pipeline as p
import official_mcp as m
import camera_match as c


class StageAndMCP(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='相机 test ')
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.stage=self.root/'stage-limit.json'

    def test_stops_before_execution(self):
        self.stage.write_text('{"through":"geometry"}')
        for step in ['surface','still','motion','batch','assemble','release']:
            with self.assertRaises(ValueError):
                p.stage_limit(self.root,step)
        p.stage_limit(self.root,'geometry')
        self.stage.write_text('{"through":"still"}')
        p.stage_limit(self.root,'still')
        with self.assertRaises(ValueError):
            p.stage_limit(self.root,'motion')
        self.stage.write_text('{"through":"unknown"}')
        with self.assertRaises(ValueError):
            p.stage_limit(self.root,'still')

    def test_delayed_job_checks_again(self):
        self.stage.write_text('{"through":"geometry"}')
        with self.assertRaisesRegex(ValueError,'Stage limit'):
            p.validate_ticket(self.root/'runs/still/CAR/job.json')

    def test_file_scene_and_dirty(self):
        f=self.root/'a.blend';f.touch()
        info=dict(filepath=str(f),is_saved=True,is_dirty=True)
        s=dict(scene_name='A')
        self.assertTrue(m.blender_target(info,s,'A',f)['dirty'])
        with self.assertRaises(ValueError):
            m.blender_target(info,s,'B',f)
        with self.assertRaises(ValueError):
            m.blender_target(info,s,'A',None)

    def test_ue_mismatch_stops_before_tools(self):
        a=self.root/'Vehicle.uproject';a.touch()
        b=self.root/'other'/a.name;b.parent.mkdir();b.touch()
        response=dict(serverInfo=dict(name='unreal-mcp'),protocolVersion='2025-06-18',
           _meta={'com.epicgames.unrealengine/instance':{'projectFile':str(b)}})
        client=m.UnrealLocal(8001)
        with patch.object(client,'rpc',return_value=response) as rpc:
            with self.assertRaisesRegex(ValueError,'Unexpected active file'):
                client.discover(a,False)
            self.assertEqual(rpc.call_count,1)

    def test_ue_skill_readback(self):
        import shutil
        a=self.root/'Demo.uproject';a.touch()
        target=self.root/'Skills'/BASE.name
        shutil.copytree(BASE,target,ignore=shutil.ignore_patterns('__pycache__'))
        resp=dict(serverInfo=dict(name='unreal-mcp'),protocolVersion='2025-06-18',
           _meta={'com.epicgames.unrealengine/instance':dict(projectFile=str(a),engineVersion='5.9',processId=123,instanceId='demo')})
        names=['call_tool','describe_toolsets','describe_tools','list_toolsets']
        def discover():
            client=m.UnrealLocal(8001)
            replies=[resp,{},dict(tools=[{'name':x} for x in names]),
                     dict(content=[dict(type='text',text=m.REGISTRY)]),
                     dict(structuredContent=dict(returnValue={m.SKILL:'available'})),
                     dict(structuredContent=dict(returnValue={m.SKILL:dict(instructions=(BASE/'SKILL.md').read_text())}))]
            with patch.object(client,'rpc',side_effect=replies):
                return client.discover(a,True)
        self.assertTrue(discover()['skill'].startswith('matches '))
        (target/'scripts/queue_ue.py').write_text('changed')
        with self.assertRaises(ValueError):discover()

    def test_ue_readonly_check(self):
        import runpy
        from types import SimpleNamespace as N
        editor=runpy.run_path(str(BASE/'scripts/ue_check.py'))['editor_check']
        q=N(is_rendering=lambda:False,get_queue=lambda:N(get_jobs=lambda:['existing']))
        u=N(get_editor_subsystem=lambda _:q)
        for k in ('MoviePipelineQueueSubsystem','MoviePipelineExecutorJob','MoviePipelineOutputSetting',
            'MoviePipelineDeferredPassBase','MoviePipelinePIEExecutor','MoviePipelineImageSequenceOutput_PNG',
            'EditorAssetLibrary','LevelSequenceEditorBlueprintLibrary'):
            setattr(u,k,object())
        with self.assertRaisesRegex(RuntimeError,'preserved'):editor(u)

    def set_camera(self):
        h,v=[math.degrees(2*math.atan(l/130)) for l in [36,20.25]]
        src=dict(hfov=h,vfov=v,eye=[0,0,0],forward=[1,0,0],up=[0,0,1],shift=[.01,-.02],lens=65)
        target=dict(src,film=[36,20.25],offset=[.36,-.72],right=[0,1,0])
        pts=[[[8,y,z],[940.8-y*1920*65/288,501.6-z*1920*65/288]] for y in (-1,1) for z in (-.6,.6)]
        return {'front':src},{'front':target},{'front':pts}

    def test_camera_sign_lens_and_gate(self):
        b,u,a=self.set_camera()
        self.assertEqual(c.compare(b,u,a)['status'],'PROJECTION_ONLY')
        for k,val in dict(eye=[1,0,0],right=[0,-1,0],offset=[.36,.72],hfov=33,lens=48,film=[36,24]).items():
            with self.subTest(k=k):
                bad={'front':dict(u['front'],**{k:val})}
                self.assertEqual(c.compare(b,bad,a)['status'],'HOLD')
        self.assertEqual(c.compare(b,u,a,height=1200)['status'],'HOLD')

    def test_camera_missing_or_nonfinite(self):
        b,u,a=self.set_camera()
        with self.assertRaises(ValueError):c.compare(b,{},a)
        u['front']['lens']=float('nan')
        with self.assertRaises(ValueError):c.compare(b,u,a)

    def test_collinear_and_bad_anchors(self):
        b,u,a=self.set_camera()
        for index,row in enumerate(a['front']):
            row[1]=[index*100,index*120]
        with self.assertRaises(ValueError):c.compare(b,u,a)

    def test_ue_camera_component_readback(self):
        from types import SimpleNamespace as N
        import camera_readback
        def vec(x,y,z):
            return N(x=x,y=y,z=z)
        component=N(filmback=N(sensor_width=36,sensor_height=20.25,
                               sensor_horizontal_offset=.36,sensor_vertical_offset=-.72),
            get_world_location=lambda:vec(0,0,0),get_forward_vector=lambda:vec(1,0,0),
            get_up_vector=lambda:vec(0,0,1),get_right_vector=lambda:vec(0,1,0),
            current_focal_length=65,get_horizontal_field_of_view=lambda:30.95727575,
            get_vertical_field_of_view=lambda:17.70753523)
        class Actor:
            def get_actor_label(self): return 'Angle'
            def get_cine_camera_component(self): return component
        actors=[Actor()]
        ue=N(CineCameraActor=Actor,EditorActorSubsystem=object(),
             get_editor_subsystem=lambda a:N(get_all_level_actors=lambda:actors))
        with patch.dict(sys.modules,{'unreal':ue}):
            u=camera_readback.unreal_cameras({'front':'Angle'})
            b,_,a=self.set_camera()
            self.assertEqual(c.compare(b,u,a)['status'],'PROJECTION_ONLY')
            actors.append(Actor())
            with self.assertRaises(ValueError):
                camera_readback.unreal_cameras({'front':'Angle'})

    def test_camera_evidence_bound(self):
        files=dict(rig='source.json',ue='target.json',anchors='points.json')
        for fn,data in zip(files.values(),self.set_camera()):
            (self.root/fn).write_text(json.dumps(data))
        project=dict(camera_match=files,width=1920,height=1080,reference='source.json')
        token=p.context(self.root,project,{})
        with (self.root/'points.json').open('a') as f:f.write(' ')
        self.assertNotEqual(token,p.context(self.root,project,{}))
        (self.root/'target.json').write_text('{}')
        with self.assertRaises(ValueError):p.context(self.root,project,{})


if __name__=='__main__':
    unittest.main()
