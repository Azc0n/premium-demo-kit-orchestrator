"""Run focused validation on a dedicated idle worker, preserving each take."""
from stage import *
import batch
import sys
code,names=sys.argv[2],sys.argv[3:]
if (WORK/'latin-first').exists() and code in ('ru','ar','he'):sys.exit(0)
def selection():
    for name in names:yield code,name
batch.jobs=selection
assert code in LANGS and names and set(names)<=set(NAMES)
sys.argv=['batch.py','record',sys.argv[1],'--scale','2.5']
batch.main()
