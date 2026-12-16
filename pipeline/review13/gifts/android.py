"""Run the R12 edit with the five-symbol rollout and unobstructed selector."""
import importlib.util
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('droid12',ROOT/'pipeline/review12/gifts/android.py')
r12=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r12)
if __name__=='__main__':
    source,scene=r12.shots()
    for tap in scene['taps'][4:6]:tap.update(y=392.3)
    r12.render.HERE=Path(__file__).resolve().parent
    r12.render.finish(ROOT,'gifts',source,scene,Path(sys.argv[1]).resolve()/'gifts.mp4')
