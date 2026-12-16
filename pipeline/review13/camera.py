"""Front camera for top-of-device Android crops, after native window composition."""
from pathlib import Path
import argparse,os,subprocess,sys,tempfile,hashlib,json
from concurrent.futures import ThreadPoolExecutor
from overlay import R12,ROOT,D,np,cv,engine,read

BOTTOM={'animated_emoji','more_upload','no_ads'}
SCENES={s['id']:s['tracks']['Android']['new'] for s in read(R12/'clips.json')['shows']}
TOP=set(SCENES)-BOTTOM
assert len(TOP)==29
X,Y,R=390,40,17.5

def source(key):
    filename=SCENES[key]['file']
    edited=D/'edits'/filename
    if edited.is_file():return edited
    src=R12/filename
    assert hashlib.sha256(src.read_bytes()).hexdigest()==SCENES[key]['sha256']
    return src

def inspect(key):
    # Find the strongest edges in the safe area on every single exposure.
    # Keep widely separated peaks so a short overshoot is not missed.
    src=source(key)
    cap=cv.VideoCapture(str(src),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
    y,x=np.ogrid[14:85,356:424]
    zone=np.hypot(x+.5-X,y+.5-Y)<R+6
    best=[]
    for i in range(SCENES[key]['frames']):
        ok,f=cap.read()
        assert ok,(key,i)
        roi=f[14:85,356:424]
        edge=cv.morphologyEx(roi,cv.MORPH_GRADIENT,np.ones((3,3),'u1')).max(2)
        score=float(np.mean((edge[zone]/255.)**2)**.5*255.)
        if not best or i-best[-1][1]>12 or score>best[-1][0]:
            if best and i-best[-1][1]<=12:best.pop()
            best.append((score,i,f[:137,232:548].copy()))
    cap.release()
    result=[]
    for score,i,frame in sorted(best,reverse=True)[:4]:
        img=cv.resize(frame,(196,85),interpolation=cv.INTER_AREA)
        cv.putText(img,'%d %.1f'%(i,score),(1,79),0,.4,(10,36,246),1,16)
        result.append(img)
    while len(result)<4:result.append(np.zeros_like(result[0]))
    return cv.putText(cv.copyMakeBorder(np.hstack(result),0,0,190,0,0),key,(3,40),0,.47,(255,255,255),1,16)

def camera(key):
    filename=SCENES[key]['file']
    output=D/'final'/filename
    src=source(key)
    digest=hashlib.sha256(src.read_bytes()+Path(__file__).read_bytes()).hexdigest()
    mark=D/'camera'/(key+'.sha256')
    if output.exists() and mark.exists() and mark.read_text()==digest:return
    body=D/'camera'/(key+'.mp4')
    # Composite as a fixed hardware aperture, *outside* the window.
    # Avoid a YUV→RGB conversion of the already graded simulator capture.
    # Supersample luma and chroma coverages around the rim separately.
    y,x=np.ogrid[14*8:66*8,366*8:414*8]
    disc=np.hypot((y+.5)/8-Y,(x+.5)/8-X)<R
    args=engine.encoder_cmd(str(body),9.,'fast',dict(chroma_sample_location='left',color_primaries='bt709',color_trc='bt709',colorspace='bt709',color_range='tv'))
    args[args.index('rgb24')]='yuv420p'
    pos=args.index('-vf')
    args[pos:pos+2]=['-threads','4']
    with subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-threads','2','-i',str(src),
            '-f','rawvideo','-pix_fmt','yuv420p','-'],stdout=subprocess.PIPE,bufsize=4<<20) as dec,subprocess.Popen(args,stdin=subprocess.PIPE,bufsize=4<<20) as enc:
        size=780*1170
        spans=[]
        for offset,factor,ink in [(0,1,16),(size,2,128),(size+size//4,2,128)]:
            a=disc.reshape(52//factor,8*factor,48//factor,8*factor).mean((1,3)).astype('f')
            spans.append((offset,factor,ink,a))
        for i in range(SCENES[key]['frames']):
            data=bytearray(dec.stdout.read(size*3//2))
            assert len(data)==size*3//2,(key,i)
            if i==SCENES[key]['frames']-1:break
            pull=0.
            if key=='message_privacy':
                for start,stop in ((60,90),(180,210),(390,419),(960,989)):
                    if start<i<stop:
                        # Pull the rotating pair away from the aperture.
                        # The clock and Wi-Fi remain on their respective
                        # panes, clear of the camera at the central hinge.
                        pull=64.*np.sin(np.pi*(i-start)/(stop-start))**2
            for offset,k,ink,a in spans:
                plane=np.frombuffer(data,dtype='u1',count=size//(k*k),offset=offset).reshape(1170//k,780//k)
                if pull>.01:
                    mat=np.float32([[1,0,0],[0,1,pull/k]])
                    plane[:]=cv.warpAffine(plane,mat,(780//k,1170//k),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
                part=plane[14//k:66//k,366//k:414//k]
                part[:]=np.rint(part*(1-a)+ink*a)
            enc.stdin.write(data)
        assert dec.stdout.read(1)==b''
        enc.stdin.close()
        assert dec.wait()==enc.wait()==0
    engine.concat_seam(str(body),str(output))
    body.unlink()
    mark.write_text(digest)
    print(key,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('clips',nargs='*')
    parser.add_argument('--inspect',action='store_true')
    parser.add_argument('--workers',type=int,default=2)
    options=parser.parse_args()
    keys=sorted(options.clips or TOP)
    assert set(keys)<=TOP
    (D/'camera').mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(options.workers) as pool:
        if options.inspect:
            images=list(pool.map(inspect,keys))
            for n in range(0,len(images),10):cv.imwrite(str(D/f'audit/risk{n}.jpg'),np.vstack(images[n:n+10]))
        else:list(pool.map(camera,keys))
