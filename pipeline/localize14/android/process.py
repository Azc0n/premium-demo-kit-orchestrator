"""Normalize true AVD timestamps, render native-coordinate touches and verify each output."""
from stage import *
import hashlib,subprocess,time,traceback
import cv2 as cv, numpy as np
cv.setNumThreads(1)
# The screenshot card uses the system SFNS caption used by the review
# captures. The legacy scene helper reads P directly, even on a fresh shell.
os.environ.update(P=str(Path(__file__).resolve().parent),PW=str(ROOT/'.local/current'),W=str(WORK),
                  PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1')
sys.path[:0]=[str(CUR.parent/'tools'),str(CUR/'post'),str(CUR.parent/'review5-ios/post')]
if not os.environ.get('ANDROID_REVIEW_FFMPEG'):
    os.environ['ANDROID_REVIEW_FFMPEG']=shutil.which('ffmpeg')
    os.environ['PATH']=str(Path(__file__).parent/'bin')+os.pathsep+os.environ['PATH']
import finish_clip as film

def normalize(take):
    cut=Path(str(take).replace('take.json','cut.mov'))
    if cut.is_file() and (cut.stat().st_mtime>take.stat().st_mtime or not Path(str(take).replace('take.json','raw.webm')).exists()):return cut
    source=(CUR/'normalize.py').read_text()
    source=source.replace("else (180 if f=='effects'","else (369 if f in ('todo','wallpapers') else 180 if f=='effects'")
    source=source.replace('scale=224:488:','scale=112:244:').replace('reshape(-1,488,224)','reshape(-1,244,112)')
    source=source.replace("'-threads','3'","'-threads','2'").replace("'-threads','4'","'-threads','2'")
    source=source.replace('vf="select=', '''probe=subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height','-of','csv=p=0',raw],text=True).strip()
if probe=='804,1748':
    crop=crop.replace('1206:1809','804:1206').replace(':813:',':542:').replace(':369:',':246:').replace(':180:',':120:')
elif probe!='1206,2622':
    raise ValueError('Unexpected Android capture dimensions '+probe)
vf="select=''')
    subprocess.run([sys.executable,'-c',source,str(take)],cwd=CUR,check=True)
    return cut

def inputs_for(folder,name,code):
    out=folder/'out'
    def path(tag='',suffix='cut.mov'):return out/f'{name}.android.en{tag}.{suffix}'
    for tag in profiles(name):
        normalize(path(tag,'take.json'))
    vid,taps=path(),path('','taps.json')
    r=RECIPE[name]
    def run(*args):
        # The Android compositor has the Review 13 bidirectional sheet
        # transition. The generic tool always raises the incoming card.
        helper=CUR/'finish.py' if name=='last_seen' else CUR.parent/'tools/finish_clip.py'
        subprocess.run([sys.executable,str(helper),*map(str,args)],check=True)
    if 'takes' in r:
        timeline=r['timeline']
        if name=='last_seen':
            timeline='A:0-448,swap:A@448>B:449-481:up,B:482-950,swap:B@950>A@0:951-981:down,A@0:982-989'
        if name=='message_privacy_legacy':
            # The second account's chat plays live, with the stock lock animation.
            timeline='A:0-379,flip:A@379>B@436:380-435:left,B:436-564,flip:B@564>A@0:565-612:right,A@0:613-629'
        if name=='message_privacy':
            timeline='S:0-59,cube:S>B:60-90:left,B:91-179,cube:B>S:180-210:right,S:211-389,cube:S@389>C:390-419:left,C:420-959,cube:C@960>S@0:960-989:right'
        vid,taps=out/'composed.mkv',out/'composed.taps.json'
        args=[]
        for k in profiles(name):
            args+=['--take',f'{k}={path(k)}','--taps',f'{k}={path(k,"taps.json")}']
        if name=='message_privacy':args+=['--take',f'B={path("C")}']
        run('compose',*args,'--timeline',timeline,'--region','top','--out',vid,'--taps-out',taps)
    elif name=='pm_noforwards':
        meta,_,_,_=language(code)
        # The earlier Android recorder had one AVD layer for the system
        # keyboard, hidden in captures while the screenshot alert is active.
        # Reuse the exact Review 13 curve and screen from the same client.
        helper=PIPE/'review9/droid/capture/make_scene.py'
        original="--label','Screenshot Blocked'"
        source=helper.read_text()
        assert source.count(original)==1
        source=source.replace(original,"--label',caption")
        caption=read(UI/'post/android'/(code+'.json')).get('Screenshot Blocked',meta['screenshotBlocked'])
        api={'__name__':'localized_screen','caption':caption}
        exec(compile(source,str(helper),'exec'),api)
        keys=WORK/'takes/en/effects/out/effects.android.en.cut.mov'
        kb=out/'keyboard.android.en.cut.mov'
        if not kb.exists():os.link(keys,kb)
        try:
            api['prepare'](ROOT,out)
        finally:
            if os.path.samefile(kb,keys):kb.unlink()
        vid=out/'scene8.mkv'
    doc=read(taps)
    points=doc['taps']
    sc=read(folder/read(folder/next(iter(profiles(name).values())))['script'])
    dy=271 if r['region']=='bottom' else 0
    for t in points:
        t['y']-=dy
        if 'to' in t:t['to'][1]-=dy
        if name=='emoji_status' and t['kind']=='press':t['hold']=.19
        if name=='infinite_reactions' and t['kind']=='press':t['hold']=1.11
        if t['kind']=='drag':t['easing']='easeInOutQuad'
    if name=='peer_colors':doc['taps']=[t for t in points if any(abs(t['t']*60-k)<5 for k in (30,205))]
    if name=='wallpapers':doc['taps']=[t for t in points if t['kind']!='drag']
    save(out/'touches.json',doc)
    return vid,out/'touches.json'

def verify(path,n):
    cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
    assert (cap.get(3),cap.get(4),cap.get(5),cap.get(7))==(780,1170,60,n)
    ok,a=cap.read()
    assert ok and a.std()>9.
    cap.set(1,n-1)
    ok,b=cap.read()
    assert ok and np.array_equal(a,b),'loop mismatch'
    cap.release()

def render(code,name):
    ts=time.monotonic()
    folder=WORK/'takes'/code/name
    out=folder/'out'
    assert read(out/'done.json')['lang']==code
    target=WORK/'masters'/code/(name+'.mp4')
    target.parent.mkdir(parents=True,exist_ok=True)
    vid,taps=inputs_for(folder,name,code)
    r=RECIPE[name]
    n=r['and_frames']
    dissolve=r.get('dissolve',0)
    tmp=out/'audition.mp4'
    args=film.build_parser().parse_args(['finish','--in',str(vid),'--out',str(tmp),'--region','top','--taps',str(taps),'--frames',str(n),'--preset','veryfast','--crf','12','--seam','force','--allow-seam','--dissolve-to-start',str(dissolve)])
    if name=='effects':
        from effect_status import StatusReturn
        args.edit_frame=StatusReturn(vid)
    old=film.tap_schedule
    def smooth(t,*a):
        sched=old(t,*a)
        k=t.frame
        if t.kind=='tap' and {k-2,k-1,k}.issubset(sched):
            sched[k-1]=tuple(x*.43+y*.57 for x,y in zip(sched[k-2],sched[k]))
        return sched
    film.tap_schedule=smooth
    try:
        if name=='wallpapers':
            from grade14 import Bake
            # A single playback of the native stream supplies both the checked
            # master and the export. Avoid baking touches into the source twice.
            edit=Bake(code,name,capture=vid)
            edit.finish(render_only=tmp)
        else:
            film.cmd_finish(args)
    finally:
        film.tap_schedule=old
    verify(tmp,n)
    meta={'lang':code,'name':name,'frames':n,'sha256':hashlib.sha256(tmp.read_bytes()).hexdigest(),'seconds':round(time.monotonic()-ts,2),'taps':read(taps)['taps']}
    if name=='wallpapers':
        meta.update(notes=edit.note,taps=edit.taps)
    save(out/'master.json',meta)
    tmp.replace(target)
    for ext in ('*.cut.mov','*.mkv'):
        if ext=='*.cut.mov':continue
        for file in out.glob(ext):
            if file.name!='composed.mkv':file.unlink()
    print('MASTER',code,name,n,meta['seconds'],flush=True)
if __name__=='__main__':render(sys.argv[1],sys.argv[2])
