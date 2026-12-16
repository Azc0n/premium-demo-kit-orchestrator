"""parse.py <time-profile.xml>: Telegram main-thread samples -> per-100ms busy histogram + heaviest app frames in the
busiest windows."""
import sys, re, collections
import xml.etree.ElementTree as ET
path = sys.argv[1]
ids = {}
def resolve(el):
    r = el.get('ref')
    if r is not None:
        return ids.get(r, el)
    i = el.get('id')
    if i is not None:
        ids[i] = el
    return el
rows = []
for ev, el in ET.iterparse(path, events=('end',)):
    # register every element with an id as it closes (children first)
    i = el.get('id')
    if i is not None:
        ids[i] = el
    if el.tag == 'row':
        st = el.find('sample-time'); th = el.find('thread'); bt = el.find('tagged-backtrace')
        if st is None or th is None:
            continue
        st = resolve(st); th = resolve(th)
        t = int(st.text) if st.text else 0
        tf = th.get('fmt', '')
        if 'pid: 37063' not in tf:
            continue
        frames = []
        if bt is not None:
            bt = resolve(bt)
            for fr in bt.iter('frame'):
                fr = resolve(fr)
                n = fr.get('name') or '?'
                b = fr.find('binary')
                bn = resolve(b).get('name') if b is not None else ''
                if n.startswith('0x'):
                    n = '[' + (bn or '?') + ']'
                frames.append(n)
        rows.append((t, tf, frames))
print('telegram samples', len(rows))
main = [r for r in rows if 'Main Thread' in r[1]]
print('main samples', len(main))
if not main:
    sys.exit()
t0 = main[0][0]
hist = collections.Counter(int((t - t0) / 1e8) for t, _, _ in main)
last = max(hist)
print('busy ms per 100 ms bucket (main thread), from the first main sample:')
line = []
for b in range(0, last + 1):
    line.append(f'{b/10:.1f}:{hist.get(b,0)}')
print(' '.join(line))
# heaviest 300 ms windows
wins = [(sum(hist.get(b + k, 0) for k in range(3)), b) for b in [int(float(x)*10) for x in sys.argv[2].split(',')]] if len(sys.argv) > 2 else sorted(((sum(hist.get(b + k, 0) for k in range(3)), b) for b in range(0, last + 1)), reverse=True)[:6]
SKIP = re.compile(r'^(0x|_dispatch|dispatch_|__CF|CF|_CF|objc_|swift_|_swift|-\[NS|\+\[NS|NS|start|main$|UIApplicationMain|-\[UIApplication|GSEvent|_UI|-\[_UI|CA::|-\[CA|mach_|__psynch|pthread|_pthread|thread_start|RunLoop|__RunLoop)')
for total, b in wins:
    sel = [fr for t, _, fr in main if b <= int((t - t0) / 1e8) < b + 3]
    c = collections.Counter()
    for fr in sel:
        app = [f for f in fr if not SKIP.match(f)][:6]
        if app:
            c[' < '.join(app[:5])] += 1
    print(f'\n== window {b/10:.1f}-{(b+3)/10:.1f} s: {total} busy samples; top app stacks:')
    for k, v in c.most_common(8):
        print(f'  {v:4d}  {k[:300]}')
