"""Review 13 finishing passes on localized 780x1170 recordings. Never touch a master."""
from pathlib import Path
import argparse, fcntl, importlib, json, os, subprocess, sys, tempfile, time
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=ROOT/'.local/locale14'
WORK=BASE/'polish'
WORK.mkdir(parents=True, exist_ok=True)
sys.path[:0]=[str(HERE.parent),str(ROOT/'pipeline/review13'),str(BASE/'ios/backend')]
os.environ.setdefault('REVIEW9_PROJECT',str(ROOT))
# Use the pipeline's installed ffmpeg when present, otherwise the user's PATH.
os.environ['PATH']=os.pathsep.join((str(ROOT/'.local/current/pipeline/bin'),os.getenv('PATH','')))
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
from approved import publish,master,result,sha,english
from scene_spec import DIRS,POLISH,frames,recipe

SCENES={'effects':'thumbs14','pm_noforwards':'sharing14','peer_colors':'sweep14','faster_download':'counter14'}
ALL_LANGS=list(DIRS)
LANGS=[code for code in ALL_LANGS if code!='en']
PLATFORMS=['ios','android']
DEVICES={'ios':'iOS','android':'Android'}
if set(SCENES)!=POLISH:raise ValueError('Scene registry and polish modules disagree')
def destination(code,plat,name):
    return english(plat,name) if code=='en' else result(code,plat,name)
def read(p):return json.loads(p.read_text())

class Take:
    def __init__(self,code,plat,name):
        import av
        plat=plat.lower()
        if code not in ALL_LANGS or plat not in PLATFORMS or name not in SCENES:
            raise ValueError(('Invalid language, platform or scene',code,plat,name))
        self.code,self.platform,self.name=code,plat,name
        self.ios=plat=='ios'
        self.input=master(code,plat,name)
        self.base=BASE
        self.raw=BASE/plat/('raw' if self.ios else 'takes')/code/name
        self.strings=read(BASE/'ui/post'/plat/(code+'.json'))
        self.ref=sha(self.input)
        self.container=av.open(str(self.input))
        self.v=self.container.streams.video[0]
        self.v.thread_count=1
        self.n=self.v.frames
        if self.n!=frames(name,DEVICES[plat]):raise ValueError(('Unexpected capture length',self.input,self.n))
        assert (self.v.width,self.v.height,self.v.average_rate)==(780,1170,60)
        self.cache={}
    def stream(self,start=0,end=None):
        if end is None:end=self.n
        self.container.seek(int(start/(self.v.time_base*60)),stream=self.v,backward=True)
        expected=start
        for f in self.container.decode(self.v):
            frame=round(f.pts*f.time_base*60)
            if frame<start:continue
            if frame>=end:break
            assert frame==expected,(frame,expected)
            expected+=1
            # FFmpeg BT.709 throughout, including the prepass used for tracking.
            yield f.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_ndarray()
        assert expected==end
    def frame(self,i):
        if i not in self.cache:self.cache[i]=next(self.stream(i,i+1))
        return self.cache[i]
    def encode(self,editor,path):
        import numpy as np
        from overlay import engine
        body=path.with_name('body.mp4')
        cmd=engine.encoder_cmd(str(body),12,'veryfast',engine.COLOUR_TAGS)
        cmd[-1:-1]=['-threads','2','-filter_threads','1']
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i,rgb in enumerate(self.stream(0,self.n-1)):
                out=editor(i,rgb)
                assert out.shape==(1170,780,3) and out.dtype==np.uint8
                proc.stdin.write(np.ascontiguousarray(out))
        finally:
            proc.stdin.close()
            proc.wait()
        if proc.returncode:raise RuntimeError('encoder failed')
        engine.concat_seam(str(body),str(path))
    def run(self,test=False):
        import cv2 as cv
        cv.setNumThreads(1)
        rebuilding=os.environ.get('PREMIUM_REBUILD')=='1'
        self.can_feedback=not test and not rebuilding
        self.test=test
        self.plate_device=None if test or not rebuilding else os.environ.get('PREMIUM_DEVICE')
        with tempfile.TemporaryDirectory(dir=WORK) as folder:
            self.dir=Path(folder)
            path=self.dir/'finished.mp4'
            try:
                editor=importlib.import_module(SCENES[self.name]).Edit(self)
                print(self.name,self.platform,self.code,editor.notes,flush=True)
                self.encode(editor,path)
                if hasattr(editor,'check'):editor.check()
                if test:
                    return path.replace(WORK/f'{self.platform}-{self.code}-{self.name}.mp4')
                return publish(self.code,DEVICES[self.platform],self.name,path,editor.notes,expected=self.ref)
            finally:self.container.close()

def finish(code,plat,name,test=False):
    # In a standalone rebuild there is no live capture queue. The client's
    # prior capture has finished, so reuse that device for one clean scroll.
    from track14 import NeedsPlate
    take=Take(code,plat,name)
    try:
        return take.run(test)
    except NeedsPlate:
        if not take.plate_device:raise
        subprocess.run([sys.executable,HERE.parent/'ios/rebuild.py','capture',code,
                        'plate/effects','--device',take.plate_device],check=True)
    if sha(take.input)!=take.ref:
        raise RuntimeError('Master changed during auxiliary capture')
    return Take(code,plat,name).run(test)

def active():
    # A pass is enabled independently per platform after its visual checks.
    config=WORK/'ready.json'
    if config.exists():return read(config)
    return {p:list(SCENES) for p in PLATFORMS}

def complete(src,dst):
    rec=dst.with_suffix('.json')
    if not (src.is_file() and dst.is_file() and rec.is_file()):return False
    try:
        r=read(rec)
        platform=src.parents[2].name
        if (r.get('lang'),r.get('platform'),r.get('scene'))!=(src.parent.name,platform,src.stem):return False
        if r.get('recipe')!=recipe(src.stem,DEVICES[platform]):return False
        return r['review']==13 and sha(src)==r['source'] and sha(dst)==r['output']
    except (KeyError,ValueError,FileNotFoundError):return False

def watch(once=False):
    lock=(WORK/'watch.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    retries={}
    checked=set()
    while not (WORK/'pause').exists():
        done=0
        queue=[]
        ready=active()
        for p in PLATFORMS:
            for code in ALL_LANGS:
                for s in ready.get(p,[]):
                    src=master(code,p,s);dst=destination(code,p,s)
                    if not src.is_file():continue
                    info=src.stat()
                    rec=dst.with_suffix('.json')
                    key=(src,info.st_mtime_ns,info.st_size,
                         dst.stat().st_mtime_ns if dst.is_file() else 0,
                         rec.stat().st_mtime_ns if rec.is_file() else 0)
                    if key in checked or complete(src,dst):
                        checked.add(key)
                        done+=1
                    elif info.st_mtime+1<time.time():queue.append((info.st_mtime,p,code,s,key))
        if done==len(SCENES)*len(PLATFORMS)*len(ALL_LANGS):break
        for ts,p,code,s,key in sorted(queue):
            script=HERE/(SCENES[s]+'.py')
            if not script.exists():continue
            # Auxiliary simulator recordings can arrive long after a
            # failed picker check. Recheck them as soon as the time map
            # and raw layer have both been finalized.
            plate=BASE/'ios/raw'/code/'plate/effects/ok.json'
            stamp=plate.stat().st_mtime_ns if p=='ios' and s=='effects' and plate.is_file() else 0
            k=(key,script.stat().st_mtime_ns,stamp)
            if retries.get(k,0)>time.time():continue
            print(time.strftime('%H:%M:%S'),done,'published,',len(queue),'waiting',p,code,s,flush=True)
            rc=subprocess.call([sys.executable,'-u',__file__,'--one',code,p,s])
            if rc:retries[k]=time.time()+900
            break
        else:
            if once:break
            time.sleep(8)
def batch(code):
    # Explicit batches require all sources, unlike the live capture watcher.
    missing=[];failed=[]
    for lang in (ALL_LANGS if code=='all' else [code]):
        for p in PLATFORMS:
            for name in SCENES:
                src=master(lang,p,name)
                dest=destination(lang,p,name)
                if not src.exists():
                    missing.append(str(src))
                    continue
                if complete(src,dest):continue
                command=[sys.executable,'-u',__file__,'--one',lang,p,name]
                if subprocess.call(command):failed.append('/'.join([lang,p,name]))
    if missing or failed:
        raise SystemExit('Missing masters: '+str(len(missing))+'\n'+'\n'.join(missing)
                         +'\nFailed checks: '+str(len(failed))+'\n'+'\n'.join(failed))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--one',nargs=3,metavar=('lang','platform','scene'))
    mode.add_argument('--watch',action='store_true',help='Process English and localized takes as they arrive.')
    mode.add_argument('--batch',choices=[*ALL_LANGS,'all'],help='Check and finish every master for a locale.')
    parser.add_argument('--test',action='store_true',help='Write a preview only, without approving the master.')
    a=parser.parse_args()
    if a.test and not a.one:parser.error('--test requires --one')
    os.nice(7)
    if a.one:print(finish(*a.one,test=a.test))
    elif a.batch:batch(a.batch)
    else:watch(once=not a.watch)
