"""Executed inside a disposable Unreal Python commandlet, never in a user project."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parent
project_file = u.Paths.get_project_file_path()
if not project_file:
    raise RuntimeError('No active UE project file')
project = Path(u.Paths.convert_relative_path_to_full(project_file)).resolve()
if project != root/'CvsProbe.uproject':
    raise RuntimeError('Unexpected project')
queue = u.MoviePipelineQueue()
job = queue.allocate_new_job(u.MoviePipelineExecutorJob)
add = job.get_configuration().find_or_add_setting_by_class
out = add(u.MoviePipelineOutputSetting)
out.output_resolution = u.IntPoint(320,180)
out.use_custom_playback_range = True
out.custom_start_frame = 1
out.custom_end_frame = 7
out.zero_pad_frame_numbers = 6
add(u.MoviePipelineDeferredPassBase)
add(u.MoviePipelineImageSequenceOutput_PNG)
if len(queue.get_jobs())!=1 or out.custom_end_frame!=7 or out.output_resolution.x!=320:
    raise RuntimeError('Queue settings did not persist')
queue.delete_job(job)
if queue.get_jobs():
    raise RuntimeError('Temporary queue cleanup failed')
report = {'engine':u.SystemLibrary.get_engine_version(),'status':'QUEUE_CONFIG_ONLY',
          'editor_api':all(hasattr(u,n) for n in ['MoviePipelineQueueSubsystem','MoviePipelinePIEExecutor',
                                                 'EditorAssetLibrary','LevelSequenceEditorBlueprintLibrary']),
          'rendered':False}
(root/'result.json').write_text(json.dumps(report),encoding='utf8')
