"""Choose native screen samples, preserving the measured simulator clock and sharp text.
The display produces 60-120 samples a second while motion is present, and can stop
producing samples entirely at rest. No optical-flow synthesis or frame blending.
"""
from common import *
import normalize as norm
import subprocess
from functools import lru_cache
from math import log

def probe(path):
    root=path/'source'
    src=root/'take.raw.mp4'
    info=read(root/'take.json')
    times=(np.array(norm.frame_times(str(src)))-info['frame0_take_seconds'])*60
    old=np.array(read(root/'mapping.json'),dtype=int)
    region=read(path/'script.json')['region']
    origin=0 if region=='top' else 814 if region=='bottom' else int(float(region)*3)
    cache=path/'light.npz'
    if cache.exists():
        x=np.load(cache)['x']
    else:
        ff=['-hide_banner','-v','error','-threads','2','-filter_threads','1','-fflags','+igndts','-i',str(src),
            '-vf',f'crop=1206:1808:0:{origin},scale=178:267:flags=area,format=gray,setpts=N/(60*TB)',
            '-fps_mode','passthrough','-enc_time_base','1/6000','-f','rawvideo','-']
        raw=subprocess.check_output([norm.FFMPEG,*ff])
        x=np.frombuffer(raw,np.uint8).reshape(-1,267,178)
        np.savez(cache,x=x)
    assert len(times)==len(x) and len(old)==info['frames']
    return old,x,times

def fit(path):
    base,x,times=probe(path)
    n=len(base)
    @lru_cache(maxsize=None)
    def diff(a,b):
        if a==b:return 0.
        return cv.mean(cv.absdiff(x[a],x[b]))[0]
    def steps(seq):return np.array([0]+[diff(a,b) for a,b in zip(seq,seq[1:])])
    b=steps(base)
    # Keep timing local. A transition that has a scarce frame may borrow two
    # nearby ticks, but no tap has to be moved to a different control.
    mesh=[];prev=-1
    for i in range(n):
        radius=2.58 if i not in (0,n-1) else 1.23
        start,end=np.searchsorted(times,[i-radius,i+radius])
        cand=sorted(set([*range(start,end),int(base[i])]))
        mesh.append(cand)
    def timing(j,i):
        return max(-3.,min(3.,times[j]-i))
    state={j:(.51*timing(j,0)**2,j) for j in mesh[0]}
    links=[]
    for i,available in enumerate(mesh[1:],1):
        window=b[max(1,i-3):min(i+4,n)]
        typical=float(np.median(window))
        active=min(1.,(typical/.47)**1.45)
        nextstate={}
        for j in available:
            options=[]
            for last,(cost,penult) in state.items():
                if last>j:continue
                dt=times[j]-times[last]
                mag=diff(last,j)
                prev=diff(penult,last)
                ratio=(mag+.047)/(typical+.047)
                velocity=min(2.8,abs(log(ratio)))**2
                accel=min(2.4,abs(log((mag+.13)/(prev+.13))))**2
                # Penalize full stops only in the interior of moving runs.
                stuck=(55. if last==j else 24.)*max(0.,1.-ratio*2.55)**2
                flash=0.
                if min(mag,prev)>.37 and diff(penult,j)<min(mag,prev)*.40:flash=18.
                local=active*(.68*velocity+.72*accel+stuck)+flash
                local+=.132*min(3.,abs(dt-1.))**2+.178*timing(j,i)**2
                options.append((cost+local,last))
            if options:nextstate[j]=min(options)
        if not nextstate:raise RuntimeError('No monotone frame path at '+str(i))
        links.append({j:v[1]for j,v in nextstate.items()})
        state=nextstate
    seq=[min(state,key=lambda j:state[j][0])]
    for row in reversed(links):seq.append(row[seq[-1]])
    seq=list(map(int,reversed(seq)))
    assert len(seq)==n and all(i<=j for i,j in zip(seq,seq[1:]))
    def holds(m):
        return [i for i in range(2,len(m)-1)if min(m[i-1],m[i+1])>max(.43,m[i]*5.35)]
    def peaks(m):
        return [i for i in range(2,len(m)-1)if m[i]>max(1.,m[i-1]*5.35,m[i+1]*5.35)]
    final=steps(seq)
    write(path/'slots.json',seq)
    write(path/'steps.json',dict(default=b.round(3).tolist(),selected=final.round(3).tolist(),holds=holds(final),peaks=peaks(final)))
    print(path.parent.name,path.name,n,'gaps',len(holds(b)),'->',len(holds(final)),holds(final)[:10],'abrupt',peaks(final)[:14],flush=True)
    return seq

def encode(path,seq,output):
    src=str(path/'source/take.raw.mp4')
    n=norm.encode(src,norm.probe(src),seq,str(output))
    assert n==len(seq)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        path=Path(arg)
        sel=fit(path)
        if os.getenv('ENCODE')=='yes':encode(path,sel,path/'sample.mp4')
