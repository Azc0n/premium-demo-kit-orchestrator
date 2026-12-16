"""Publish a localization only after the scene-specific Review 13 pass."""
from pathlib import Path
import hashlib,time,json,os,shutil,uuid
import cv2 as cv
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'.local/locale14'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def master(code,platform,scene):
    return BASE/platform.lower()/'masters'/code/(scene+'.mp4')
def result(code,platform,scene):
    return BASE/'graded'/platform.lower()/code/(scene+'.mp4')
def english(platform,scene):
    platform={'ios':'iOS','android':'Android'}[platform.lower()]
    root=BASE/'unified' if os.getenv('PREMIUM_STAGE_EN')=='1' else BASE
    return root/'english'/platform/(scene+'.mp4')

def publish(code,platform,scene,rendered,notes,expected=None):
    """rendered may equal master when it already includes all necessary scene passes."""
    src=master(code,platform,scene)
    dest=english(platform,scene) if code=='en' else result(code,platform,scene)
    dest.parent.mkdir(parents=True,exist_ok=True)
    original=sha(src)
    if expected and expected!=original:raise ValueError('master changed')
    rendered=Path(rendered)
    assert notes and dest!=rendered
    from scene_spec import frames,recipe
    label={'ios':'iOS','android':'Android'}[platform.lower()]
    count=frames(scene,label)
    v=cv.VideoCapture(str(rendered),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    try:
        assert [v.get(i) for i in (3,4,5,7)]==[780,1170,60,count],rendered
        ok,a=v.read();assert ok
        v.set(1,count-1);ok,b=v.read();assert ok and cv.norm(a,b,cv.NORM_INF)==0,rendered
    finally:v.release()
    tmp=dest.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    try:os.link(rendered,tmp)
    except OSError:shutil.copyfile(rendered,tmp)
    receipt=dict(review=13,recipe=recipe(scene,label),lang=code,platform=platform.lower(),scene=scene,frames=count,source=original,output=sha(tmp),notes=notes,time=time.time())
    temp=tmp.with_suffix('.json')
    temp.write_text(json.dumps(receipt,ensure_ascii=False,indent=1)+'\n')
    if original!=sha(src):raise RuntimeError('master changed during review')
    if dest.is_file() and sha(dest)==receipt['output']:
        tmp.unlink()
    else:
        tmp.replace(dest)
    temp.replace(dest.with_suffix('.json'))
    return dest
