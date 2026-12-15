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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest', type=Path, help='Parent skills directory')
    parser.add_argument('--check', action='store_true', help='Verify files and planner without installing')
    args = parser.parse_args()
    if sys.version_info < (3,9):
        raise ValueError('Python 3.9+ required')
    info = verify(ROOT)
    subprocess.run([sys.executable,'-B',str(ROOT/'scripts/pipeline.py'),'plan',str(ROOT/'examples')],
                   check=True,stdout=subprocess.DEVNULL)
    print(info['version'],'integrity + offline plan OK')
    if args.check:
        return
    base = (args.dest or Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'skills').expanduser().resolve()
    target = base/NAME
    if target.is_symlink():
        raise ValueError('Refusing a symlink destination')
    if target.exists():
        if verify(target)==info:
            print('Already installed:',target)
            return
        raise ValueError('Existing installation preserved. Back up outside skills and retry: '+str(target))
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        stage = Path(tmp)/NAME
        for name in [*info['files'],MANIFEST]:
            dst = stage/name
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,dst)
        verify(stage)
        if target.exists() or target.is_symlink():
            raise ValueError('Destination changed during installation')
        stage.rename(target)
    print('Installed:',target)
    print('Restart the local Codex client. Run the installed install.py --check to verify.')


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        sys.exit('STOP: '+str(exc))
