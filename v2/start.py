"""First use. No software downloads or updates, no customer scenes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'scripts'))
import pipeline as v
import install

LABELS={'plan':'镜头规划','media':'检查与合片','surface':'程序化贴图','blender':'Blender 渲染','ue':'UE 队列'}
LINKS={'ffmpeg':'https://ffmpeg.org/download.html','ffprobe':'https://ffmpeg.org/download.html',
       'blender':'https://www.blender.org/download/','ue':'https://www.unrealengine.com/download'}
PYTHON='py -3' if os.name=='nt' else 'python3'


def bind(pairs):
    target=v.config_path()
    v.require(not target.is_symlink(),'请勿写入链接文件')
    settings=v.settings() if target.exists() else {}
    for pair in pairs:
        key,sep,val=pair.partition('=')
        v.require(sep and key in LINKS,'格式为 blender=/absolute/path 或 ffmpeg、ffprobe、ue')
        path=Path(val).expanduser()
        v.require(path.is_absolute() and path.is_file() and os.access(path,os.X_OK),'请选择可执行文件的绝对路径')
        v.require(key not in settings or settings[key]==str(path),'保留原有设置，请先备份并手动修改 '+str(target))
        settings[key]=str(path)
    if target.exists():
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix='tools-backup-',suffix='.json',delete=False) as f:
            f.write(target.read_bytes())
        print('已保留原配置',f.name)
    v.write(target,settings)
    print('只写入当前用户的工具配置',target)


def guide(profile):
    jobs=v.plan(v.read(BASE/'examples'/'project.json'))
    print('规划示例通过。', '  '.join(k+' → '+j['engine'] for k,j in jobs.items()))
    names=list(LABELS) if profile=='all' else [profile]
    failed=False
    for name in names:
        if name=='plan':
            print('镜头规划可用。只写分镜可以到这里结束。')
            continue
        try:
            report=v.doctor(name) if name not in ('surface',) else {}
            errors=v.readiness(name,report,v.three_root() if name=='surface' else None)
        except (ValueError,OSError,KeyError) as e:
            print(LABELS[name],'配置错误',e)
            failed=True
            continue
        if errors:
            failed=True
            print(LABELS[name],'暂不可用')
            for error in errors:
                key=error.split('_BIN')[0].split()[-1].lower()
                if key in LINKS:
                    print('  请检查',key,'可执行文件或从官方获取',LINKS[key])
                    print('  已安装但找不到时运行',PYTHON,'-B start.py --bind "'+key+'=绝对路径"')
                else:
                    print(' ',error)
            continue
        print(LABELS[name],'依赖已找到。',{'media':'合片可进一步试测。',
              'ue':'在已打开的 UE 编辑器执行 scripts/ue_check.py，检查 API 与队列。另需核验地图与序列。',
              'surface':'浏览器 WebGPU 仍需实测。',
              'blender':'后台 Metal 检测结果为 '+report.get('runtime',{}).get('metal','unverified')}[name])
    if profile in ('blender','all'):
        print('试跑临时场景',PYTHON,'-B start.py --benchmark CPU')
    if profile in ('surface','all'):
        print('联测浏览器与 Blender',PYTHON,'-B start.py --benchmark CPU --webgpu')
    return not failed


def main():
    parser=argparse.ArgumentParser(description='首次使用与本机验证')
    parser.add_argument('--profile',choices=[*LABELS,'all'])
    parser.add_argument('--bind',action='append',metavar='KEY=PATH')
    parser.add_argument('--benchmark',choices=['CPU','METAL'])
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--webgpu',action='store_true')
    group.add_argument('--texture',type=Path)
    args=parser.parse_args()
    info=install.verify(BASE)
    print('本地制作环境检查',info['version'],flush=True)
    if args.bind:
        bind(args.bind)
    if args.benchmark:
        from benchmark import benchmark
        print('使用独立临时场景，320 × 180，4 采样，6 帧。结束后自动清理。',flush=True)
        result=benchmark(args.benchmark,args.texture,args.webgpu)
        print(json.dumps(result,indent=2,ensure_ascii=False))
        print('分档只适用于这组测试。真实项目须用同规格动态短段测算整段成本。')
        return
    v.require(not args.webgpu and not args.texture,'请同时指定 --benchmark CPU 或 METAL')
    choice=args.profile
    if choice is None and sys.stdin.isatty() and not args.bind:
        print('请选择用途。plan 只做分镜，media 合片，surface 贴图，blender 渲染，ue 检查编辑器，all 全部检查。')
        choice=input('按回车只检查镜头规划 > ').strip().lower() or 'plan'
    choice=choice or 'plan'
    v.require(choice in (*LABELS,'all'),'未知用途，请输入 --help 查看选项')
    if not guide(choice):
        sys.exit('HOLD 部分依赖缺失，其他可用功能不受影响。')


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as exc:
        sys.exit('HOLD '+str(exc))
