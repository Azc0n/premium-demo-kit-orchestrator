"""Match the current simulator job, its measured inputs and the scene grade."""
from approved import BASE,master,sha
import json
from pathlib import Path
from scene_spec import frames,recipe

IOS_PASSES=json.loads((Path(__file__).resolve().parent/'ios/passes.json').read_text())

def load():
    def read(filename):
        path=BASE/filename
        return json.loads(path.read_text()) if path.exists() else {}
    return {'iOS':read('ios/inputs.json'),'Android':read('android/inputs.json').get('shots',{})}

def validate(job,grade,registry):
    code,platform,name=job
    label='/'.join(job)
    def require(test,reason):
        if not test:raise ValueError(label+' '+reason)
    ref=registry[platform].get(label)
    require(ref,'has no current input report')
    require(grade['recipe']==recipe(name,platform),'uses an outdated recipe')
    require(ref.get('recipe')==grade['recipe'],'different capture and grading recipes')
    require(grade['frames']==frames(name,platform),'wrong duration')
    require((grade['lang'],grade['platform'],grade['scene'])==(code,platform.lower(),name),'wrong take')
    if platform=='iOS':
        require(ref.get('version')==IOS_PASSES[name]['v'],'superseded simulator pass')
        require(all(ref[key]==grade[key] for key in ('recipe','source','output')),'changed after input audit')
        require(ref['takes'] and not any(t['changed'] for t in ref['takes'].values()),'changed scenario')
    else:
        require(ref['state']=='current' and not (ref['delta'] or ref['visible_ui']),'changed scenario')
        require(ref['frames']==grade['frames'] and ref['master']==grade['source'],'changed after input audit')
    return True


def capture_id(job,registry):
    # Stable identifiers only. The verification machine and capture times
    # must never change the selection of the English and localized pair.
    import hashlib
    key='/'.join(job)
    record=registry[job[1]][key]
    fields=('actual','expected','raw','log','slots','taps')
    if job[1]=='iOS':
        take={k:{a:t.get(a) for a in fields} for k,t in record['takes'].items()}
    else:
        take={a:record[a] for a in ('take','scale','clock','master')}
    return hashlib.sha256(json.dumps([key,record['recipe'],take],sort_keys=True).encode()).hexdigest()
