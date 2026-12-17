"""Register the original motion graphics against the actual localized simulator takes."""
from pathlib import Path
import sys,os,subprocess,json,time,tempfile,traceback,hashlib
import cv2 as cv,numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from approved import master,result,sha,publish,BASE,ROOT
from deliver import engine,SCENES,DIRS,PLAT
WORK=BASE/'art'
WORK.mkdir(exist_ok=True)
class Source:
    crop=None
    def __init__(self,p):
        self.path=p
        self.v=cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
    def frame(self,unused,i):
        if self.v.get(1)!=i:self.v.set(1,i)
        ok,f=self.v.read()
        if not ok:raise ValueError((self.path,i))
        return cv.cvtColor(f,cv.COLOR_BGR2RGB)
    def close(self):self.v.release()
def renderer(platform,code,name,src):
    if name=='no_ads' and platform=='iOS':
        from channel_native import NativeBite
        return NativeBite(code,src,SCENES[name][platform]['new']['frames'])
    if name=='no_ads':
        from channel_pixel import PixelBite
        return PixelBite(code,src,SCENES[name][platform]['new']['frames'])
    from icons import build
    return build(platform,code,name,src)
def run(platform,code,name,test=False):
    src=master(code,platform,name)
    if test and not src.exists():src=BASE/platform.lower()/'finished'/code/(name+'.mp4')
    original=sha(src)
    n=SCENES[name][platform]['new']['frames']
    dest=WORK/('tests' if test else 'films')/platform/code/(name+'.mp4')
    dest.parent.mkdir(exist_ok=True,parents=True)
    # The Android bite is drawn on the lossless take, before any touch rings.
    cut=BASE/'android/takes'/code/name/'out'/(name+'.android.en.cut.mov')
    reader=Source(cut if (platform,name)==('Android','no_ads') else src)
    start=time.monotonic()
    try:
        effect=renderer(platform,code,name,reader)
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            body=Path(tmp)/'body.mp4'
            stage=Path(tmp)/'final.mp4'
            cmd=engine.encoder_cmd(str(body),10,'veryfast',dict(chroma_sample_location='left',color_primaries='bt709',color_trc='bt709',colorspace='bt709',color_range='tv'))
            cmd[-1:-1]=['-threads','3','-filter_threads','1']
            with subprocess.Popen(cmd,stdin=subprocess.PIPE,bufsize=4194304) as enc:
                try:
                    frames=(effect(i,reader.frame(None,i)) for i in range(n-1))
                    for f in frames:
                        assert f.shape==(1170,780,3) and f.dtype==np.uint8
                        enc.stdin.write(np.ascontiguousarray(f))
                finally:enc.stdin.close()
                if enc.wait()!=0:raise RuntimeError('encoder')
            engine.concat_seam(str(body),str(stage))
            stage.replace(dest)
        meta=dict(scene=name,source=original,registration=effect.data)
        dest.with_suffix('.json').write_text(json.dumps(meta,indent=1)+'\n')
        if not test:publish(code,platform,name,dest,meta,expected=original)
        print(time.strftime('%T'),platform,code,name,'OK',round(time.monotonic()-start,1),flush=True)
    finally:reader.close()
if __name__=='__main__':
    try:run(*sys.argv[1:4],test='--test' in sys.argv)
    except ValueError as exc:
        # A missed presentation requires a real new take. Do not
        # interpolate it or retry for missing assets or code errors.
        if sys.argv[3]=='no_ads' and any(t in str(exc) for t in (
                'post beside the ad','sticker exposures','sticker interval','sticker join',
                'movie post','returning movie','moving channel background')):
            print(exc,file=sys.stderr)
            raise SystemExit(75)
        raise
