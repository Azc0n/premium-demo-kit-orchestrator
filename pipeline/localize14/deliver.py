"""Export only actual simulator masters. Keep work files and manifests outside premium/."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse, subprocess as sp, hashlib, os, json, sys, time, tempfile
import numpy as np
import cv2 as cv
from PIL import Image
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'.local/locale14'
HOME=Path(os.environ.get('PREMIUM_PROJECT',ROOT/'.local/output'))
MASKS=Path(os.environ.get('BEZELS',HERE/'bootstrap/bezels'))
DEST=HOME/'premium'
PREV=HOME/'Review-13'
PLAT={'iOS':'iOS','Android':'android'}
from scene_spec import CATALOG,SCENE,SCENES,BOTTOM,recipe,DIRS
assert len(SCENES)==32 and len(DIRS)==20
os.environ['PATH']=str(ROOT/'.local/current/pipeline/bin')+os.pathsep+os.environ['PATH']
runtime_tools=ROOT/'.local/current/pipeline/tools'
sys.path.insert(0,str(runtime_tools if (runtime_tools/'finish_clip.py').is_file() else ROOT/'pipeline/tools'))
import finish_clip as engine
cv.setNumThreads(1)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source(lang,platform,key):
    """Only a signed-off grade of this exact scene and language is eligible."""
    from approved import result,master,english
    path=english(platform,key) if lang=='en' else result(lang,platform,key)
    info=path.with_suffix('.json')
    raw=master(lang,platform,key)
    if path.is_file() and info.is_file() and raw.is_file():
        rec=json.loads(info.read_text())
        if (rec.get('review')==13 and rec.get('recipe')==recipe(key,platform)
              and (rec['lang'],rec['platform'],rec['scene'])==(lang,platform.lower(),key)
              and raw.stat().st_mtime_ns<=info.stat().st_mtime_ns):
            return path
    return path.with_suffix('.pending')
def mask(platform,key):
    return MASKS/(platform+' '+SCENE[key]['crop']+'.png')
def target(lang,platform,key):
    return DEST/DIRS[lang]/PLAT[platform]/(key+'.mp4')
def receipt(lang,platform,key):
    return WORK/'receipts'/lang/platform/(key+'.json')
def ff(*args):
    return ['ffmpeg','-v','error','-nostdin','-xerror','-y','-threads','2',*map(str,args)]
from layout import Cube,Reactions
import persian_hint
from effect_ime import Composer
from search_inset import ChannelSearch
PASSES={('iOS','no_ads'):(ChannelSearch,'search-28pt-1'),('Android','infinite_reactions'):(Reactions,'camera-4'),
        ('Android','message_privacy'):(Cube,'cube-1'),
        ('iOS','message_privacy'):(Cube,'cube-row-1')}
def revision(platform,key,lang=None):
    if (platform,key)==('Android','effects'):
        return 'ime-1-persian-hint-5' if lang=='fa' else 'ime-1'
    if persian_hint.needed(lang,platform,key):
        if key in persian_hint.PRECISION_SCENES:return 'persian-hint-5'
        if key in persian_hint.SLIDES or key=='wallpapers':return 'persian-hint-4'
        return 'persian-hint-2'
    if platform=='Android' and key=='saved_tags':return 'native-tag-chips-2'
    return PASSES.get((platform,key),(None,None))[1]
def encode(src,art,body,n,adjust,lang=None):
    # The phone mask stays in screen coordinates, outside every animation.
    opt=['-framerate','60','-i',str(art),'-filter_complex_threads','1','-filter_complex',
         '[1:v]format=yuva420p[m];[0:v][m]overlay=format=yuv420:repeatlast=1:alpha=straight[out]',
         '-map','[out]','-an','-frames:v',str(n-1),'-c:v','libx264','-threads','3','-preset','veryfast',
         '-crf','10','-profile:v','high','-level','5.1','-pix_fmt','yuv420p','-bf','0','-g','60',
         '-x264-params','rc-lookahead=0:colorprim=bt709:transfer=bt709:colormatrix=bt709',
         '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
         '-chroma_sample_location','left','-video_track_timescale','60000','-fps_mode','passthrough',str(body)]
    if not adjust:
        sp.run(ff('-i',src,*opt),check=True)
        return
    platform,key=adjust
    passes=[]
    if adjust in PASSES:
        passes.append(PASSES[adjust][0](src,platform,engine.ease_cubic_bezier))
    if persian_hint.needed(lang,platform,key):
        passes.append(persian_hint.Placeholder(src,key))
    if adjust==('Android','effects'):
        passes.append(Composer())
    with sp.Popen(ff('-i',src,'-frames:v',n-1,'-pix_fmt','yuv420p','-f','rawvideo','-'),stdout=sp.PIPE,bufsize=4<<20) as dec,sp.Popen(ff('-f','rawvideo','-s','780x1170','-pix_fmt','yuv420p','-r',60,'-i','-',*opt),stdin=sp.PIPE,bufsize=4<<20) as enc:
        size=780*1170
        for i in range(n-1):
            data=bytearray(dec.stdout.read(size*3//2))
            if len(data)!=size*3//2:raise ValueError(i)
            for compositor in passes:compositor.apply(data,i)
            enc.stdin.write(data)
        enc.stdin.close()
        if enc.wait() or dec.wait():raise ValueError(src)
def probe(path,n):
    v=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
    try:
        dims=tuple(v.get(i) for i in [3,4,5,7])
        if dims!=(780,1170,60,n):raise ValueError((path,dims,n))
    finally:v.release()
def verify(path,n,alpha,frames=None,search=False,rails=None):
    if search:
        from search_inset import check as check_search
    probe(path,n)
    # Decode all frames and test the opaque corners and camera at every exposure.
    solid=cv.erode((alpha==255).astype('u1'),np.ones((5,5),'u1'))
    yy,xx=np.where(solid[::5,::5])
    indices=(yy*780+xx)*5
    size=780*1170*3//2
    with sp.Popen(ff('-i',path,'-pix_fmt','yuv420p','-f','rawvideo','-'),stdout=sp.PIPE,bufsize=4<<20) as d:
        worst=0
        prev=None
        delta=[]
        returns=[]
        lumas=[]
        for i in range(n):
            buf=d.stdout.read(size)
            if len(buf)!=size:raise ValueError((i,len(buf)))
            if not i:first=buf
            y=np.frombuffer(buf,'u1',780*1170).reshape(1170,780)
            if search:check_search(y)
            if rails is not None:rails.observe(i,y)
            thumb=cv.resize(y,(130,195),interpolation=cv.INTER_AREA)
            if frames is not None:
                frames[i]=cv.resize(y,(40,60),interpolation=cv.INTER_AREA)
            lumas.append(round(float(thumb.mean()),2))
            if prev is not None:
                diff=cv.absdiff(thumb,prev)
                delta.append(round(float(diff.mean()),4))
                if i>1:
                    # One-frame flashes return to the previous state unusually fast.
                    back=cv.absdiff(thumb,pen)
                    returns.append(round(float(((back<5)&(diff>32)).mean()),5))
            pen,prev=prev,thumb
            luma=y.ravel()[indices]
            worst=max(worst,int(luma.max()))
        if d.stdout.read(1) or d.wait() or buf!=first or worst>38:raise ValueError((path,worst,buf==first))
    def top(values):
        j=int(np.argmax(values))
        return [j+1,values[j]]
    return dict(blackPeak=worst,meanMotion=round(float(np.mean(delta)),4),
                maxChange=top(delta),pulse=top(returns),seamChange=delta[-1],
                darkest=min(lumas),lightest=max(lumas),still=sum(v<.01 for v in delta))
def produce(job):
    lang,platform,key=job
    src=source(*job)
    dest=target(*job)
    art=mask(platform,key)
    log=receipt(*job)
    n=SCENES[key][platform]['new']['frames']
    sig={'lang':lang,'platform':platform,'scene':key,'frames':n,'input':digest(src),'mask':art.name,'alpha':digest(art)}
    if revision(platform,key,lang):sig['layout']=revision(platform,key,lang)
    if dest.is_file() and log.is_file():
        old=json.loads(log.read_text())
        if all(old.get(k)==v for k,v in sig.items()) and old['sha256']==digest(dest):return 'cached'
    from approved import master
    meta=json.loads(src.with_suffix('.json').read_text())
    if sig['input']!=meta['output'] or digest(master(*job))!=meta['source']:
        raise ValueError('stale grade '+str(job))
    if lang!='en' and sig['input']==digest(source('en',platform,key)):
        raise ValueError('identical English source: '+str(job))
    probe(src,n)
    im=Image.open(art)
    if im.size!=(780,1170) or im.mode!='RGBA':raise ValueError(art)
    a=np.asarray(im)[:,:,3]
    if a.max()!=255 or not 0<a.mean()<5:raise ValueError(art)
    dest.parent.mkdir(parents=True,exist_ok=True)
    log.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        body=Path(tmp)/'body.mp4'
        out=Path(tmp)/'out.mp4'
        adjust=(platform,key) if (platform,key) in PASSES or (platform,key)==('Android','effects') or persian_hint.needed(lang,platform,key) else None
        encode(src,art,body,n,adjust,lang)
        engine.concat_seam(str(body),str(out))
        frames=np.empty((n,60,40),'u1')
        stats=verify(out,n,a,frames,search=(platform,key)==('iOS','no_ads'))
        sig.update(sha256=digest(out),bytes=out.stat().st_size,loop=True,**stats)
        if not src.exists() or digest(src)!=sig["input"]:return "source changed, retry"
        # Retain only a tiny luminance signature outside the delivery tree.
        # This avoids concurrently decoding the whole file a second time.
        qc=WORK/'qc'
        qc.mkdir(exist_ok=True)
        memo=qc/('-'.join(job)+'.npz')
        data=Path(tmp)/'measurement.npz'
        np.savez(data,sha256=sig['sha256'],frames=frames)
        os.replace(out,dest)
        data.replace(memo)
        tmp_log=log.with_suffix('.tmp')
        tmp_log.write_text(json.dumps(sig,ensure_ascii=False,indent=2)+'\n')
        tmp_log.replace(log)
    return 'passed'
def run():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--lang',nargs='+',default=['en'],choices=DIRS)
    arg.add_argument('--platform',nargs='+',default=list(PLAT),choices=PLAT)
    arg.add_argument('--scene',nargs='+',default=list(SCENES),choices=SCENES)
    arg.add_argument('--workers',type=int,default=3)
    arg.add_argument('--ready',action='store_true')
    opts=arg.parse_args()
    jobs=[(l,p,k) for l in opts.lang for k in opts.scene for p in opts.platform]
    if opts.ready:jobs=[j for j in jobs if source(*j).is_file()]
    fail=[]
    with ThreadPoolExecutor(opts.workers) as pool:
        tasks={pool.submit(produce,j):j for j in jobs}
        for f in as_completed(tasks):
            try:print(time.strftime('%H:%M:%S'),*tasks[f],f.result(),flush=True)
            except Exception as e:
                import traceback
                traceback.print_exc()
                fail.append(tasks[f])
    print('Passed',len(jobs)-len(fail),'failed',fail,flush=True)
    if fail:sys.exit(1)
if __name__=='__main__':run()
