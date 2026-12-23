"""Read-only local identity and capability checks. Never renders or changes settings."""
import argparse
import asyncio
import hashlib
import http.client
import json
import os
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
REGISTRY = 'ToolsetRegistry.AgentSkillToolset'
SKILL = '/Skills/Project/cinematic-video-v2'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def matches_file(actual, expected, suffix):
    target = Path(expected).expanduser().resolve(strict=True)
    check(target.is_file() and target.suffix.lower() == suffix, 'Wrong target file type')
    check(actual and Path(actual).is_absolute() and Path(actual).resolve(strict=True) == target,
          'Unexpected active file. Stop and select the intended editor instance.')
    return target


def unpack(response):
    check(not response.get('isError'), 'Read-only MCP tool returned an error')
    data = response.get('structuredContent')
    if data is None:
        data = ''.join(x.get('text','') for x in response.get('content',[]) if x.get('type')=='text')
        try:
            data = json.loads(data)
        except json.JSONDecodeError:
            pass
    if isinstance(data,dict):
        check(data.get('status') != 'error', 'Editor reported an error')
        data = data.get('returnValue',data.get('result',data))
    return data


def blender_target(info, summary, scene, blend):
    check(summary.get('scene_name') == scene, 'Unexpected Blender scene')
    if blend:
        check(info.get('is_saved') is True,'Blender file has not been saved')
        matches_file(info.get('filepath'), blend, '.blend')
    else:
        check(info.get('is_saved') is False and info.get('filepath')=='', 'Expected an unsaved test scene')
    check(isinstance(info.get('is_dirty'),bool), 'Missing Blender dirty state')
    return dict(scene=scene, saved=bool(blend), dirty=info['is_dirty'])


async def blender(args):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    exe = args.blender_server.expanduser()
    check(exe.is_absolute() and exe.is_file() and exe.stem=='blender-mcp',
          'Specify the installed official blender-mcp executable by absolute path')
    env = {'BLENDER_MCP_HOST':'127.0.0.1','BLENDER_MCP_PORT':str(args.blender_port)}
    if args.blender_bin:
        env['BLENDER_PATH']=str(args.blender_bin.expanduser().resolve(strict=True))
    config=StdioServerParameters(command=str(exe),args=['--transport','stdio'],env=env)
    with open(os.devnull,'w') as log:
        async with stdio_client(config,errlog=log) as pipes, ClientSession(*pipes) as session:
            server=(await session.initialize()).serverInfo
            check(server.name=='blender-mcp','Unexpected Blender MCP server')
            tools={t.name for t in (await session.list_tools()).tools}
            async def read(name):
                check(name in tools, 'Missing '+name)
                result=await session.call_tool(name,{})
                return unpack(result.model_dump(by_alias=True, exclude_none=True))
            info=await read('get_blendfile_summary_path_info')
            summary=await read('get_blendfile_summary_datablocks')
            if args.inspect_blender:
                return dict(server=server.name,port=args.blender_port,scene=summary.get('scene_name'),
                            filename=Path(info.get('filepath','')).name,dirty=info.get('is_dirty'),
                            identity='unverified')
            out=blender_target(info,summary,args.scene,args.blend)
            return dict(out,server=server.name,port=args.blender_port,
                        interactive_code_tool='execute_blender_code' in tools)


class UnrealLocal:
    def __init__(self,port):
        self.port=port
        self.seq=0
        self.headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}

    def rpc(self,method,params=None,notice=False):
        self.seq+=1
        req=dict(jsonrpc='2.0',method=method,params=params or {})
        if not notice:
            req['id']=self.seq
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=12)
        try:
            conn.request('POST','/mcp',json.dumps(req),self.headers)
            reply=conn.getresponse()
            check(reply.status in (200,202,204), 'UE HTTP '+str(reply.status))
            sid=reply.getheader('Mcp-Session-Id')
            if sid:
                self.headers['Mcp-Session-Id']=sid
            if notice:
                return
            data=reply.read(4194305)
            check(len(data)<=4194304,'Response too large')
            r=json.loads(data)
            check(r.get('id')==self.seq and 'result' in r, 'Unexpected UE RPC response')
            return r['result']
        finally:
            conn.close()

    def close(self):
        if 'Mcp-Session-Id' not in self.headers:
            return
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=3)
        try:
            conn.request('DELETE','/mcp',headers=self.headers)
            conn.getresponse().close()
        except (OSError,http.client.HTTPException):
            pass
        finally:
            conn.close()

    def discover(self,expected,require_skill):
        r=self.rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},
                        clientInfo=dict(name='cinematic-readonly',version='1')))
        check(r['serverInfo']['name']=='unreal-mcp','Unexpected UE MCP server')
        self.headers['MCP-Protocol-Version']=r['protocolVersion']
        meta=r['_meta']['com.epicgames.unrealengine/instance']
        path=matches_file(meta['projectFile'],expected,'.uproject')
        self.rpc('notifications/initialized',notice=True)
        names={t['name'] for t in self.rpc('tools/list')['tools']}
        check({'describe_tools','list_toolsets','describe_toolsets','call_tool'}<=names,
              'Expected Epic tool search. Inspect tools/list for this engine version.')
        def read(name,**kwargs):
            return unpack(self.rpc('tools/call',dict(name=name,arguments=kwargs)))
        tools=str(read('list_toolsets'))
        out=dict(server='unreal-mcp',port=self.port,project=path.stem,pid=meta['processId'],
                 engine=meta['engineVersion'],instance=meta['instanceId'],skill='not_discovered',
                 sequencer='LevelSequenceEditor' in tools,python='PythonScriptingTools' in tools)
        if REGISTRY in tools:
            skills=read('call_tool',toolset_name=REGISTRY,tool_name='ListSkills',arguments={})
            out['mrq_skill']='MovieRenderQueueSkill' in str(skills)
            if SKILL in skills:
                body=read('call_tool',toolset_name=REGISTRY,tool_name='GetSkills',
                          arguments={'skillPaths':[SKILL]})[SKILL]['instructions']
                out['skill']='different_or_unverified'
                local=json.loads((BASE/'manifest.json').read_text())
                mirror=path.parent/'Skills'/local['name']
                if (mirror/'manifest.json').is_file() and json.loads((mirror/'manifest.json').read_text())==local and ('CVS '+local['version']) in body and all(
                    (mirror/f).is_file() and hashlib.sha256((mirror/f).read_bytes()).hexdigest()==d
                    for f,d in local['files'].items()):
                    out['skill']='matches '+local['version']
        if require_skill:
            check(out['skill'].startswith('matches '),'UE project skill missing, stale or different')
        return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender-server',type=Path)
    parser.add_argument('--blender-bin',type=Path)
    parser.add_argument('--scene')
    files=parser.add_mutually_exclusive_group()
    files.add_argument('--blend',type=Path)
    files.add_argument('--unsaved-test',action='store_true')
    files.add_argument('--inspect-blender',action='store_true')
    parser.add_argument('--blender-port',type=int,default=9876)
    parser.add_argument('--project',type=Path)
    parser.add_argument('--ue-port',type=int,default=8000)
    parser.add_argument('--require-skill',action='store_true')
    a=parser.parse_args()
    check(a.blender_server or a.project,'Select Blender or Unreal or both')
    check(all(1<=v<=65535 for v in (a.blender_port,a.ue_port)), 'Invalid port')
    check(not a.require_skill or a.project,'--require-skill needs --project')
    check(a.blender_server or not (a.blend or a.unsaved_test or a.scene or a.blender_bin or a.inspect_blender),
          'Specify --blender-server')
    out={}
    if a.blender_server:
        check((a.inspect_blender and not a.scene) or (a.scene and (a.blend or a.unsaved_test)),'Specify --scene and --blend or --unsaved-test')
        try:
            out['blender']=asyncio.run(asyncio.wait_for(blender(a),timeout=35))
        except Exception as exc:
            while getattr(exc,'exceptions',None):
                exc=exc.exceptions[0]
            raise exc
    if a.project:
        client=UnrealLocal(a.ue_port)
        try:
            out['unreal']=client.discover(a.project,a.require_skill)
        finally:
            client.close()
    print(json.dumps(dict(status='READ_ONLY',**out),ensure_ascii=False,indent=2))


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        sys.exit('HOLD '+type(exc).__name__+' '+str(exc)[:240])
