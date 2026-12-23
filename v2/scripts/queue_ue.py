"""Executed through runpy in an isolated UE editor with the project already open."""
import hashlib
import json
from pathlib import Path
import time
import runpy
import unreal as u

path = Path(JOB)
digest = hashlib.sha256(path.read_bytes()).hexdigest()
job = runpy.run_path(str(Path(__file__).with_name('pipeline.py')))['validate_ticket'](path)
s = job['shot']
folder = path.parent
project_file = u.Paths.get_project_file_path()
if not project_file:
    raise RuntimeError('No active UE project file')
project = Path(u.Paths.convert_relative_path_to_full(project_file)).resolve()
if project!=Path(job['scene']) or job['engine']!='ue' or folder!=Path(job['folder']):
    raise RuntimeError('Wrong editor or job')
sub = runpy.run_path(str(Path(__file__).with_name('ue_check.py')))['editor_check'](u)
queue = sub.get_queue()
if sub.is_rendering() or queue.get_jobs() or list(folder.glob('*.png')):
    raise RuntimeError('Use a clean queue and new output directory')
seq = u.load_asset(s['sequence'])
if not seq or not u.EditorAssetLibrary.does_asset_exist(s['map']):
    raise RuntimeError('Missing map or sequence')
if job['first']<seq.get_playback_start() or job['first']+job['count']>seq.get_playback_end():
    raise RuntimeError('Requested frames exceed sequence playback range')
rate = seq.get_display_rate()
if rate.numerator!=rate.denominator*job['fps']:
    raise RuntimeError('Sequence display rate mismatch')
if job['texture']:
    # The material is authored in UE. Require its imported texture to match the bake.
    tex = u.load_asset(s['binding'])
    imported = Path(tex.get_editor_property('asset_import_data').get_first_filename()).resolve()
    if imported!=Path(job['texture']) or tex.get_editor_property('sRGB'):
        raise RuntimeError('Import the matching linear texture and bind it first')
item = queue.allocate_new_job(u.MoviePipelineExecutorJob)
item.job_name = s['id']
item.map = u.SoftObjectPath(s['map'])
item.sequence = u.SoftObjectPath(s['sequence'])
add = item.get_configuration().find_or_add_setting_by_class
o = add(u.MoviePipelineOutputSetting)
o.output_directory = u.DirectoryPath(str(folder))
o.file_name_format = 'f_{frame_number}'
o.zero_pad_frame_numbers = 6
o.output_resolution = u.IntPoint(job['width'],job['height'])
o.use_custom_playback_range = True
o.custom_start_frame = job['first']
o.custom_end_frame = job['first']+job['count']
o.override_existing_output = False
add(u.MoviePipelineDeferredPassBase)
add(u.MoviePipelineImageSequenceOutput_PNG)
started = time.monotonic()


def finished(executor,ok):
    if ok:
        (folder/'done.json').write_text(json.dumps(dict(seconds=time.monotonic()-started,job=digest)))
    else:
        u.log_error('MRQ failed, no receipt')
    if item in queue.get_jobs():
        queue.delete_job(item)
    u.cvs_v2_active = None


executor = u.MoviePipelinePIEExecutor(sub)
u.cvs_v2_active = (executor,finished)
executor.on_executor_finished_delegate.add_callable_unique(finished)
sub.render_queue_with_executor_instance(executor)
