"""Probe the UE commandlet on an empty, temporary, non-rendering project."""
from pathlib import Path
import json
import argparse
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pipeline as v


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timeout',type=int,default=180)
    args = parser.parse_args()
    v.require(10<=args.timeout<=600,'Use 10-600 seconds')
    exe = v.tools()['ue']
    v.require(exe,'Set UE_BIN to the UnrealEditor executable')
    editor = Path(exe)
    if sys.platform=='darwin':
        raise ValueError('macOS: run '+str(v.HERE/'ue_check.py')+' in an open UE editor. No background render started.')
    if sys.platform=='win32':
        editor = editor.with_name('UnrealEditor-Cmd.exe')
    v.require(editor.is_file(),'UE commandlet executable missing')
    with tempfile.TemporaryDirectory(prefix='CvsProbe') as tmp:
        root = Path(tmp).resolve()
        (root/'Content').mkdir()
        (root/'Config').mkdir()
        project = root/'CvsProbe.uproject'
        plugins = ['PythonScriptPlugin','EditorScriptingUtilities','MovieRenderPipeline','SequencerScripting']
        v.write(project,dict(FileVersion=3,Plugins=[dict(Name=x,Enabled=True) for x in plugins]))
        script = root/'ue_probe.py'
        shutil.copyfile(v.HERE/script.name,script)
        log = root/'command.log'
        with log.open('wb') as f:
            status = subprocess.run([editor,project,'-run=pythonscript','-script='+str(script),
                '-nullrhi','-unattended','-nosplash','-nosound','-nop4','-NoShaderCompile','-stdout',
                '-FullStdOutLogOutput','-NoAnalytics','-NoCrashDialog','-ddc=NoShared','-abslog='+str(root/'UE.log')],
                stdout=f,stderr=subprocess.STDOUT,cwd=root,timeout=args.timeout)
        if status.returncode or not (root/'result.json').is_file():
            lines = log.read_text(errors='replace').splitlines()
            if (root/'UE.log').is_file():
                lines.extend((root/'UE.log').read_text(errors='replace').splitlines())
            errors = [x for x in lines if any(k in x.lower() for k in ('error:', 'fatal','exception','failed to'))]
            raise ValueError('UE probe failed '+str(status.returncode)+'\n'+'\n'.join((errors or lines)[-8:])[-1400:])
        report = v.read(root/'result.json')
        v.require(report['status']=='QUEUE_CONFIG_ONLY' and report['editor_api'] and report['rendered'] is False,
                  'Missing editor API or invalid probe '+str(report))
        print(json.dumps(report,indent=2))


if __name__=='__main__':
    try:
        main()
    except subprocess.TimeoutExpired:
        sys.exit('HOLD UE startup timed out. No render confirmed. In a running editor execute scripts/ue_check.py for a read-only API check.')
    except (ValueError,OSError,subprocess.SubprocessError,KeyError) as exc:
        sys.exit('HOLD '+str(exc))
