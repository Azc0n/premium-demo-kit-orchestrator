"""Keep a live simulator queue available for review retries after the first batch."""
from native import *
from batch import jobs,langs
import fcntl

def pending():
    if any((I/'priority').glob('*.json')):return True
    if (I/'replacements.json').is_file() and read(I/'replacements.json'):return True
    return False

def running():
    procs=subprocess.check_output(['ps','-axo','command='],text=True)
    return any(('Python ' in line or 'python ' in line) and (str(P/'batch.py') in line or str(P/'native.py') in line) for line in procs.splitlines())

def run():
    guard=(I/'drain-lock').open('a')
    fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    while not (I/'pause').exists():
        state=read(I/'progress.json')
        if state['counts']['graded']==state['counts']['total'] and not pending():return
        if not running() and pending():
            print(time.strftime('%T'),'Restarting on-demand capture',flush=True)
            with (I/'full4.log').open('a') as log:
                subprocess.run([sys.executable,P/'batch.py'],env={**os.environ,'DEVICES':'1 2 3 4'},stdout=log,stderr=subprocess.STDOUT)
        time.sleep(20)

if __name__=='__main__':run()
