import sys,subprocess,fcntl,time
from pathlib import Path
base=Path(__file__).resolve().parent
while True:
 for slot in (1,2):
  with open(base/('encoder-'+str(slot)+'.lock'),'a+') as file:
   try:fcntl.flock(file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:continue
   try:
    file.write(f'{time.ctime()} {sys.argv[1]}\n');file.flush()
    raise SystemExit(subprocess.run(['bash',str(base/'render-unlocked.sh'),*sys.argv[1:]]).returncode)
   finally:fcntl.flock(file.fileno(),fcntl.LOCK_UN)
 time.sleep(2)
