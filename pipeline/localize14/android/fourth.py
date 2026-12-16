"""Admit additional recorders between takes only while the host has capacity."""
from stage import *
import subprocess,time,os
def run(port=5588):
    assert port in (5582,5588,5590,5592)
    cutoff,resume={5582:(72,39),5588:(46,29),5590:(39,27),5592:(82,47)}[port]
    sentinel=WORK/f'stop-record-{port}'
    sample=0;over=0
    while not (WORK/'stop').exists() and not (WORK/'stop-fourth').exists():
        load=os.getloadavg()[0]
        over=(over+1 if load>cutoff else 0)
        sample=(sample+1 if load<resume else 0)
        if over>=3 and not sentinel.exists():
            print(time.strftime('%T'),'draining AVD',port,load,flush=True)
            sentinel.touch()
        if sample>=4 and sentinel.exists():
            ps=subprocess.check_output(['ps','-ax','-o','command='],text=True)
            owned=WORK/'workers'/f'{port}.pid'
            if not owned.is_file() or f'pixel-paywall -read-only' not in ps:
                return
            try:os.kill(read(owned),0)
            except ProcessLookupError:return
            if f'/android/batch.py record {port} ' not in ps:
                if (WORK/'stop').exists():return
                print(time.strftime('%T'),'resuming AVD',port,load,flush=True)
                sentinel.rename(WORK/'workers'/f'govern-{port}-{int(time.time())}')
                with (WORK/'logs'/f'record-{port}.log').open('a') as sink:
                    subprocess.Popen([sys.executable,'-u',Path(__file__).with_name('batch.py'),'record',str(port),'--scale','3','--linger','43200','--limit','2'],stdout=sink,stderr=sink)
        time.sleep(15)
if __name__=='__main__':run(int(sys.argv[1]) if sys.argv[1:] else 5588)
