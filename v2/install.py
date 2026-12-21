"""Install the local, reviewed distribution without network or admin access."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import re

ROOT = Path(__file__).resolve().parent
NAME = 'cinematic-video-v2'
MANIFEST = 'manifest.json'


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify(root):
    file = root/MANIFEST
    if root.is_symlink() or file.is_symlink():
        raise ValueError('Refusing symbolic link')
    info = json.loads(file.read_text(encoding='utf8'))
    if info['name']!=NAME or not {'SKILL.md','scripts/pipeline.py','install.py','LICENSE'}<=info['files'].keys():
        raise ValueError('Invalid distribution')
    for name, expected in info['files'].items():
        p = root/name
        if root not in p.resolve().parents or p.is_symlink() or not p.is_file() or digest(p)!=expected:
            raise ValueError('Missing or modified: '+name)
    return info


def release_key(value):
    match = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)-alpha\.(\d+)',value)
    if not match:
        raise ValueError('Only comparable alpha builds can upgrade automatically')
    return tuple(map(int,match.groups()))


def publish(stage,target,previous):
    # Work on the same filesystem. Never erase an existing installation.
    if previous is None:
        if target.exists() or target.is_symlink():
            raise ValueError('Destination changed during installation')
        stage.rename(target)
        return
    if verify(target)!=previous:
        raise ValueError('Installation changed during upgrade')
    backups=target.parent.parent/'cinematic-video-backups'
    if backups.is_symlink():
        raise ValueError('Refusing link in backup location')
    backups.mkdir(exist_ok=True)
    backup=Path(tempfile.mkdtemp(dir=backups,prefix=previous['version']+'-'))/NAME
    target.rename(backup)
    print('Previous installation:',backup)
    try:
        if target.exists() or target.is_symlink():
            raise ValueError('Upgrade destination in use. Backup preserved.')
        stage.rename(target)
    except BaseException:
        if not target.exists() and not target.is_symlink():
            backup.rename(target)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest', type=Path, help='Parent skills directory')
    parser.add_argument('--check', action='store_true', help='Verify files and planner without installing')
    parser.add_argument('--upgrade',action='store_true',help='Back up and replace an intact older alpha')
    args = parser.parse_args()
    if sys.version_info < (3,9):
        raise ValueError('Python 3.9+ required')
    info = verify(ROOT)
    subprocess.run([sys.executable,'-B',str(ROOT/'scripts/pipeline.py'),'plan',str(ROOT/'examples')],
                   check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,'-B',str(ROOT/'scripts/pipeline.py'),'board',str(ROOT/'examples/application')],
                   check=True,stdout=subprocess.DEVNULL)
    print(info['version'],'integrity + offline plan OK')
    if args.check:
        return
    base = (args.dest or Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'skills').expanduser().resolve()
    target = base/NAME
    if target.is_symlink():
        raise ValueError('Refusing a symlink destination')
    previous = None
    if target.exists():
        previous = verify(target)
        if previous==info:
            print('Already installed:',target)
            return
        if not args.upgrade or release_key(previous['version'])>=release_key(info['version']):
            raise ValueError('Existing installation preserved. Use --upgrade only for older versions: '+str(target))
        if target==ROOT or target in ROOT.parents:
            raise ValueError('Unpack the update outside the old installation')
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        stage = Path(tmp)/NAME
        for name in [*info['files'],MANIFEST]:
            dst = stage/name
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,dst)
        verify(stage)
        publish(stage,target,previous)
    print('Installed:',target)
    print('重启本地 Codex。首次使用请在安装目录运行', 'py -3' if os.name=='nt' else 'python3', '-B start.py')


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        sys.exit('STOP: '+str(exc))
