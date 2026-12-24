"""Keep launch and live capture contention bounded on the shared Mac."""
import os,fcntl,time,sys
from pathlib import Path
_lease=None
def pace(base,lang=None,key=None):
    global _lease
    # A file lease follows the native process even when the parent queue
    # is restarted. Four devices may remain booted but at most three take
    # frames. On a busy machine avoid a new launch while two are rolling.
    started=time.monotonic()
    # A calibration retry runs in this same process and still owns the
    # original lock. Keep pacing starts even when no new lock is needed.
    i='retained'
    pressure=os.getloadavg()[0]
    waiting=base/'waiting';waiting.mkdir(exist_ok=True)
    order=waiting/(str(time.time_ns())+'-'+str(os.getpid()))
    order.touch()
    while _lease is None:
        line=sorted(waiting.glob('*-*'))
        if line and line[0]!=order:
            try:os.kill(int(line[0].name.split('-')[-1]),0)
            except ProcessLookupError:line[0].unlink(missing_ok=True)
            time.sleep(.28)
            continue
        if (base/'pause').exists():raise RuntimeError('Paused')
        pressure=os.getloadavg()[0]
        maximum=int((base/'limit').read_text()) if (base/'limit').exists() else 3
        count=min(maximum,2 if pressure>31 else 3)
        isolation=base/'serial'/str(lang)/str(key)
        if isolation.exists():
            # Heavy simultaneous Lottie playback occasionally saturates the
            # simulator compositor. Reserve the existing devices' frame slots
            # for a corrective take only. The other devices stay booted.
            slots=[]
            for j in range(3):
                handle=(base/('active-'+str(j))).open('a+')
                try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:
                    handle.close()
                    break
                slots.append(handle)
            if len(slots)==3:
                _lease=slots
                i='dedicated'
                break
            for handle in slots:handle.close()
            time.sleep(.3)
            continue
        for i in range(count):
            lock=(base/('active-'+str(i))).open('a+')
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                lock.close()
                continue
            _lease=lock
            break
        if not _lease:time.sleep(.61)
    order.unlink(missing_ok=True)
    path=base/'last-start'
    with path.open('a+') as f:
        fcntl.flock(f.fileno(),fcntl.LOCK_EX)
        f.seek(0)
        last=float(f.read() or 0)
        time.sleep(max(0,min(4.1,last+4.1-time.monotonic())))
        f.seek(0);f.truncate();f.write(str(time.monotonic()));f.flush()
    print('Capture slot',i,'pressure',round(pressure,1),'delay',round(time.monotonic()-started,1),flush=True)
