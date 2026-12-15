"""Synthetic workload only. Never consumes a customer scene or approval files."""
import zlib
from pathlib import Path
import statistics
import tempfile
import time

import pipeline as v

SCENE = """
import bpy,sys,math
s=bpy.context.scene
s.cycles.samples=4
s.cycles.use_denoising=False
s.render.fps=24
cube=bpy.data.objects['Cube']
bevel=cube.modifiers.new('Round edges','BEVEL')
bevel.width=.15
bevel.segments=5
mat=bpy.data.materials.new('Calibration')
mat.use_nodes=True
cube.data.materials.clear()
cube.data.materials.append(mat)
nodes=mat.node_tree.nodes
shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
tex=nodes.new('ShaderNodeTexImage')
tex.name='Surface'
if sys.argv[-1]=='texture':
    mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
else:
    shader.inputs['Base Color'].default_value=(.18,.35,.6,1)
for frame in range(1,7):
    cube.rotation_euler.z=math.radians(frame*6)
    cube.keyframe_insert('rotation_euler',frame=frame)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-2])
"""


def grade(seconds):
    # Local scheduling bands for this workload, not a hardware model ranking.
    if seconds<=0:
        raise ValueError('Invalid timing')
    return '快速试样' if seconds<=0.5 else '短段试样' if seconds<=2 else '优先单帧'


def benchmark(device,texture=None,webgpu=False):
    tools=v.tools()
    if not all(tools[k] for k in ('blender','ffmpeg','ffprobe')):
        raise ValueError('请先完成 Blender 和媒体工具配置')
    if device=='METAL' and v.doctor('blender')['runtime']['metal']!='enumerated':
        raise ValueError('后台进程未枚举到 Metal，已停止，不会切换到 CPU')
    with tempfile.TemporaryDirectory(prefix='cvs-calibration-') as temp:
        root=Path(temp).resolve()
        if webgpu:
            from surface import bake
            texture=root/'texture.png'
            bake(v.three_root(),texture)
        if texture:
            texture=texture.resolve()
            if v.png_header(texture)[0:8]!=b'\x89PNG\r\n\x1a\n' or v.png_header(texture)[16:24]!=bytes.fromhex('0000080000000800'):
                raise ValueError('期望 2048 × 2048 的 PNG 数据贴图')
            v.run([tools['ffmpeg'],'-v','error','-xerror','-i',texture,'-f','null','-'])
        scene=root/'fixture.blend'
        base=[tools['blender'],'-b','--factory-startup','--disable-autoexec','--python-exit-code','1']
        v.run(base+['--python-expr',SCENE,'--',scene,'texture' if texture else 'plain'])
        job=dict(scene=str(scene),folder=str(root),first=1,count=6,width=320,height=180,fps=24,
                 texture=str(texture) if texture else None,shot=dict(device=device,binding='Calibration/Surface'))
        v.write(root/'job.json',job)
        start=time.monotonic()
        log=v.run(base+[scene,'-P',v.HERE/'cycles.py','--',root/'job.json'])
        elapsed=time.monotonic()-start
        times=[float(line.split('=')[1]) for line in log.splitlines() if line.startswith('CVS_FRAME_SECONDS=')]
        v.require(len(times)==6,'缺少逐帧计时')
        clip=root/'calibration.mov'
        v.run([tools['ffmpeg'],'-v','error','-xerror','-framerate',24,'-start_number',1,
               '-i',root/'f_%06d.png','-frames:v',6,'-c:v','copy',clip])
        v.probe(clip,job,6)
        # Exclude PNG metadata and compare the decompressed scanline streams.
        distinct=len({scanlines(root/('f_%06d.png'%i)) for i in range(1,7)})
        v.require(distinct==6,'Six distinct frames required')
        median=statistics.median(times[1:])
        return dict(device=device,frame_size='320x180',samples=4,frames=distinct,
                    first_seconds=round(times[0],4),median_seconds=round(median,4),
                    blender_seconds=round(elapsed,3),band=grade(median),video='DECODE_OK',
                    texture_sha256=v.sha(texture) if texture else None)


def scanlines(path):
    b=path.read_bytes()
    pos=8
    payload=[]
    while pos+12<=len(b):
        n=int.from_bytes(b[pos:pos+4],'big')
        if b[pos+4:pos+8]==b'IDAT':
            payload.append(b[pos+8:pos+8+n])
        pos+=n+12
    return zlib.decompress(b''.join(payload))
