from paths import *
import iosstep
k='advanced_chat_management'
d=V/'ios'/k
b=V/'archive/startfix'/k
b.parent.mkdir(exist_ok=True,parents=True)
if not b.exists():
 sp.run(['cp','-cR',d,b],check=True)
 sp.run(['cp','-c',V/'candidates'/(k+'.mp4'),b/'firstcut.mp4'],check=True)
m=json.load(open(b/'trimmed.map.json'))
assert m[31:36]==[4,5,6,7,8]
# The live chat list moved before the masked transition layer took over.
# Skip that one early update, preserving the animation's start and landing.
m[32:34]=[4,5]
(d/'better.map.json').write_text(json.dumps(m))
(d/'manual').touch()
iosstep.render(k)
