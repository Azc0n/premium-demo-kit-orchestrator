"""Resume independent capture and processing queues on disposable AVDs."""
import argparse,fcntl,time,os,sys,shutil,json,subprocess,traceback
from stage import *

LEAD='business_hours business_location folder_tags advanced_chat_management no_ads business_intro quick_replies effects ai_compose last_seen more_upload business_bots profile_badge business_links greeting_message away_message'.split()
ORDER=LEAD+[k for k in NAMES if k not in LEAD]
def jobs():
    first=['de','nl','es']
    latin='de nl es it pt-br ms fr id uz pl tr'.split()
    restricted=(WORK/'latin-first').exists()
    if not restricted:first=['ru','ar','de','he']
    for lang,name in read(WORK/'priority.json') if (WORK/'priority.json').exists() else []:
        if not restricted or lang in latin:yield lang,name
    for code in [first,[k for k in (latin if restricted else LANGS) if k not in first]]:
        for key in ORDER:
            for lang in code:yield lang,key

def claim(mode,worker,limit):
    with open(WORK/'index.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        for code,name in jobs():
            pair=code+'-'+name
            if (WORK/'masters'/code/(name+'.mp4')).exists():continue
            if code!='en' and not (UI/'translations'/(code+'.json')).exists():continue
            folder=WORK/'takes'/code/name
            captured=(folder/'out/done.json').exists()
            if (mode=='record')==captured:continue
            state=WORK/'jobs'/mode/(pair+'.json')
            prev=read(state) if state.exists() else {}
            if prev.get('status')=='busy':
                try:os.kill(prev['owner'],0)
                except ProcessLookupError:pass
                else:continue
            if prev.get('status')=='failed' and prev.get('attempt',0)>=limit:continue
            if prev.get('status')=='failed' and time.time()-prev['end']<20:continue
            if mode=='record' and (WORK/f'skip-{name}').exists():continue
            info={'status':'busy','lang':code,'name':name,'worker':worker,'owner':os.getpid(),'start':time.time(),'attempt':prev.get('attempt',0)+1}
            save(state,info)
            return state,info,folder

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['record','process'])
    parser.add_argument('worker',type=int)
    parser.add_argument('--limit',type=int,default=1)
    parser.add_argument('--linger',type=int,default=0)
    parser.add_argument('--scale',type=float,default=2.)
    args=parser.parse_args()
    mode=args.mode
    if mode=='record':
        from capture import Session
        ses=Session(args.worker)
        ses.prepare()
    last=time.time()
    while not ((WORK/f'stop-{mode}-{args.worker}').exists() or (WORK/'stop').exists()):
        if shutil.disk_usage(WORK).free<50*2**30:
            print('Low space, waiting',flush=True);time.sleep(20);continue
        task=claim(mode,args.worker,args.limit)
        if task is None:
            if time.time()-last>=args.linger:break
            time.sleep(5);continue
        state,info,folder=task
        name,code=info['name'],info['lang']
        print(time.strftime('%H:%M:%S'),mode,code,name,flush=True)
        try:
            if mode=='record':
                if folder.exists():
                    prev=WORK/'rejected'/code/(name+'-'+str(int(time.time())))
                    prev.parent.mkdir(exist_ok=True,parents=True)
                    folder.rename(prev)
                import importlib, stage, capture, targets
                for module in ('casting','personas','market'):
                    if module in sys.modules:importlib.reload(sys.modules[module])
                importlib.reload(targets)
                importlib.reload(stage)
                importlib.reload(capture)
                ses.__class__=capture.Session
                ses.capture(folder,code,name,args.scale)
            else:
                logfile=WORK/'logs'/f'{code}-{name}.log'
                with logfile.open('a') as out:
                    subprocess.run([sys.executable,'-u',Path(__file__).with_name('process.py'),code,name],stdout=out,stderr=out,timeout=480,check=True)
            info.update(status='ok')
        except (Exception,SystemExit) as e:
            traceback.print_exc()
            print('FAILED',code,name,str(e)[:260],flush=True)
            if isinstance(e,(ImportError,SyntaxError)):
                info.update(status='pending',attempt=info['attempt']-1,error=str(e))
                save(state,info)
                raise
            info.update(status='failed',error=str(e)[:2000])
        info.update(end=time.time())
        save(state,info)
        last=time.time()
    if mode=='record' and (WORK/f'stop-record-{args.worker}').exists():
        # The controller is draining a dedicated read-only Pixel. Release
        # the live GIF/TGS render loop until it accepts another shot.
        import capture
        ses.verified()
        ses.shell('am force-stop '+capture.rec.PKG)
if __name__=='__main__':main()
