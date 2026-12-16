"""Scan every delivery frame and register content and timing against the English take."""
from deliver import *
from collections import Counter
import fcntl
AUDIT=WORK/'qc'
AUDIT.mkdir(exist_ok=True)
def storefile(job):
    lang,platform,scene=job
    return AUDIT/(lang+'-'+platform+'-'+scene+'.npz')
def save_result(job,identity,frames):
    dest=storefile(job)
    tmp=dest.with_suffix('.part.npz')
    np.savez(tmp,sha256=identity,frames=frames)
    tmp.replace(dest)
def signature(job,h):
    file=storefile(job)
    if file.is_file():
        with np.load(file) as a:
            if str(a['sha256'])==h:return a['frames']
    dest=target(*job)
    n=SCENES[job[-1]][job[1]]['new']['frames']
    pix=sp.check_output(ff('-i',dest,'-filter_threads','1','-vf','extractplanes=y,scale=40:60:flags=area','-pix_fmt','gray','-threads','1','-f','rawvideo','-'))
    data=np.frombuffer(pix,'u1').reshape(n,60,40)
    if digest(dest)!=h:raise ValueError('changed during audit')
    save_result(job,h,data)
    return data
def score(a,b):
    def l1(p,q):return np.abs(p-q).mean((1,2))
    a=a.astype('f');b=b.astype('f')
    da=l1(a[1:],a[:-1]);db=l1(b[1:],b[:-1])
    cuts=cv.dilate(db[:,None],np.ones((19,1),'u1')).ravel()
    flash=da[:-1]+da[1:]-l1(a[2:],a[:-2])
    base=db[:-1]+db[1:]-l1(b[2:],b[:-2])
    spike=flash-cv.dilate(base[:,None],np.ones((17,1),'u1')).ravel()
    # Check at nearby ticks as well so a one-frame phase difference is harmless.
    idx=np.arange(len(a))
    residual=np.minimum.reduce([l1(a,b[np.clip(idx+j,0,len(a)-1)]) for j in (-12,-6,-3,0,3,6,12)])
    block=abs(a.mean((1,2))-b.mean((1,2)))
    def peak(s,n=0):
        j=int(s.argmax());return [round(float(s[j]),2),j+n]
    def sustained(s):return np.convolve(s,np.ones(19)/19.,mode='valid')
    return dict(single=peak(spike,1),jump=peak(da-cuts,1),image=peak(sustained(residual),9),
                luma=peak(sustained(block),9),still=round(float((da<.03).mean()-(db<.03).mean()),3),
                total=round(float(residual.mean()),2),motion=round(float(da.mean()/max(.01,db.mean())),2))
def read(p):return json.loads(p.read_text())
def scan(once=False):
    lock=(AUDIT/'lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    output=AUDIT/'all.json'
    records=read(output) if output.exists() else {}
    while not (WORK/'pause-export').exists():
        count=0;new=0;valid=set()
        for lang in DIRS:
            for scene in SCENES:
                for platform in PLAT:
                    job=lang,platform,scene
                    key='/'.join(job);ref='en',platform,scene
                    try:
                        if not target(*job).exists():continue
                        item=read(receipt(*job))
                        sig=item['sha256'];base=read(receipt(*ref))['sha256']
                        valid.add(key)
                        if records.get(key,{}).get('key')==[sig,base]:count+=1;continue
                        b=signature(ref,base)
                        if lang=='en':
                            result={}
                        else:
                            a=signature(job,sig)
                            result=score(a,b)
                        records[key]={'key':[sig,base],**result};count+=1;new+=1
                        if new%10==0:
                            tmp=output.with_suffix('.tmp')
                            tmp.write_text(json.dumps(records));tmp.replace(output)
                            print(time.strftime('%T'),count,new,key,flush=True)
                    except (FileNotFoundError,ValueError,sp.CalledProcessError) as e:print(key,str(e)[:144],flush=True)
                    if (WORK/'pause-export').exists():return
        records={k:v for k,v in records.items() if k in valid}
        tmp=output.with_suffix('.tmp')
        tmp.write_text(json.dumps(records));tmp.replace(output)
        if count==1280 or once:break
        if new<3:time.sleep(24)
def report(n):
    all=read(AUDIT/'all.json')
    print('Compared:',len(all))
    for name in ['single','jump','image','luma','still','total']:
        rows=[(v[name],k) for k,v in all.items() if name in v]
        print(name,sorted(rows,reverse=True)[:n])
if __name__=='__main__':
    if '--report' in sys.argv:report(int(sys.argv[-1]))
    else:scan('--once' in sys.argv)
