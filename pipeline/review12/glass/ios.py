"""Apply the lift in the original 3x simulator coordinate system."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / '.local/create12/glass/ios'
OUT = ROOT / '.local/create12/final/iOS'
sys.path.insert(0, str(ROOT / 'pipeline/review9/ios17'))
KEY = 'advanced_chat_management'


if __name__ == '__main__':
    sys.argv = ['render.py', KEY, 'n12', 'glass', '--output', str(SCRATCH)]
    import render
    from reorder import reorder

    class Cut(render.Cut):
        def image(self, i, f):
            return reorder(self, super().image(i, f), i, True)

    Cut(KEY, 'n12', 'glass').finish()
    OUT.mkdir(exist_ok=True, parents=True)
    (SCRATCH / (KEY+'.mp4')).replace(OUT / (KEY+'.mp4'))
