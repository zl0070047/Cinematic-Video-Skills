"""Read-only project checks. Reused by the editor submission path."""
import json
from pathlib import Path
import re


def project_checks(root,shot):
    root=Path(root).resolve()
    path=(root/shot['scene']).resolve()
    if root not in path.parents or not path.is_file() or path.suffix!='.uproject':
        raise ValueError('Missing local .uproject')
    descriptor=json.loads(path.read_text(encoding='utf-8-sig'))
    required={'PythonScriptPlugin','MovieRenderPipeline','SequencerScripting','EditorScriptingUtilities'}
    plugins={p['Name']:p.get('Enabled') for p in descriptor.get('Plugins',[])}
    disabled=sorted(k for k in required if plugins.get(k) is False)
    if disabled:
        raise ValueError('Explicitly disabled plugins: '+', '.join(disabled))
    deps={(root/name).resolve() for name in shot['dependencies']}
    for key,extension in [('map','.umap'),('sequence','.uasset')]:
        match=re.fullmatch(r'/Game/([\w/-]+)\.([\w-]+)',shot[key])
        if not match or match[1].split('/')[-1]!=match[2]:
            raise ValueError('Expected /Game/path/Name.Name for '+key)
        asset=(path.parent/'Content'/(match[1]+extension)).resolve()
        if root not in asset.parents or not asset.is_file() or not asset.stat().st_size:
            raise ValueError('Missing '+key+' asset '+str(asset))
        if asset not in deps:
            raise ValueError('Include '+key+' in dependencies')
    return dict(status='FILES_ONLY',engine=descriptor.get('EngineAssociation'),
                verify_in_editor=sorted(k for k in required if plugins.get(k) is not True))


def editor_check(u):
    names=('MoviePipelineQueueSubsystem','MoviePipelineExecutorJob','MoviePipelineOutputSetting',
           'MoviePipelineDeferredPassBase','MoviePipelinePIEExecutor','MoviePipelineImageSequenceOutput_PNG',
           'EditorAssetLibrary','LevelSequenceEditorBlueprintLibrary')
    missing=[name for name in names if not hasattr(u,name)]
    if missing:
        raise RuntimeError('Missing UE APIs: '+', '.join(missing))
    sub=u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
    if not sub or sub.is_rendering() or sub.get_queue().get_jobs():
        raise RuntimeError('MRQ busy or not empty. Existing queue preserved.')
    return sub


if __name__=='__main__':
    import unreal
    editor_check(unreal)
    unreal.log('CVS EDITOR_API_ONLY | '+unreal.SystemLibrary.get_engine_version()+' | MRQ idle')
