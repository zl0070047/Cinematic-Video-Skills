"""Reproducible distribution. Explicit allowlist excludes projects and local settings."""
from pathlib import Path
import hashlib
import json
import zipfile

repo = Path(__file__).resolve().parents[1]
src = repo/'v2'
name = 'cinematic-video-v2'
version = '2.0.0-alpha.7'
files = """
LICENSE README.md SKILL.md install.py start.py vendor/three-r180.zip scripts/benchmark.py
references/acceptance.md references/direction.md references/setup.md examples/project.json examples/review.json
scripts/audit.py scripts/pipeline.py scripts/cycles.py scripts/queue_ue.py scripts/ue_check.py scripts/ue_probe.py scripts/reviews.py tests/smoke_ue.py scripts/surface.py scripts/surface.html
scripts/story.py references/story.md examples/application/project.json tests/test_story.py
references/camera.md references/industrial.md references/official-mcp.md scripts/camera_match.py scripts/camera_readback.py scripts/official_mcp.py tests/test_official.py
tests/smoke_blender.py tests/test_pipeline.py tests/test_setup.py
""".split()
data = {}
for key in sorted(files):
    path = src/key
    assert not path.is_symlink() and src in path.resolve().parents
    data[key] = path.read_bytes() if path.suffix=='.zip' else path.read_bytes().replace(b'\r\n',b'\n')
    if path.suffix=='.py':
        compile(data[key],key,'exec')
manifest = dict(name=name,version=version,files={k:hashlib.sha256(v).hexdigest() for k,v in data.items()})
data['manifest.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
(src/'manifest.json').write_bytes(data['manifest.json'])
out = repo/'dist'/(name+'-'+version+'.zip')
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out,'w') as archive:
    for key,content in data.items():
        entry=zipfile.ZipInfo(name+'/'+key)
        entry.create_system=3
        entry.external_attr=0o100644 << 16
        archive.writestr(entry,content)
checksum = hashlib.sha256(out.read_bytes()).hexdigest()+'  '+out.name
out.with_suffix('.zip.sha256').write_bytes((checksum+'\n').encode())
print(checksum)
