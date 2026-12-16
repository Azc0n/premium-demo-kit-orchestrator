import sys, collections
import xml.etree.ElementTree as ET
ids = {}
def res(el):
    r = el.get('ref')
    return ids.get(r, el) if r is not None else el
w0, w1 = float(sys.argv[1]), float(sys.argv[2])
t0 = None; cnt = collections.Counter(); loads = {}
first = collections.Counter()
for ev, el in ET.iterparse('tp.xml', events=('end',)):
    i = el.get('id')
    if i is not None: ids[i] = el
    if el.tag != 'row': continue
    st = res(el.find('sample-time')); th = res(el.find('thread'))
    if 'pid: 37063' not in th.get('fmt','') or 'Main Thread' not in th.get('fmt',''): continue
    t = int(st.text)
    if t0 is None: t0 = t
    rt = (t - t0) / 1e9
    if not (w0 <= rt < w1): continue
    bt = el.find('tagged-backtrace')
    if bt is None: continue
    bt = res(bt); seen_first = False
    for fr in bt.iter('frame'):
        fr = res(fr); b = fr.find('binary')
        if b is None: continue
        b = res(b)
        if b.get('name') == 'TelegramUIFramework':
            a = fr.get('addr'); loads[b.get('name')] = b.get('load-addr'); cnt[a] += 1
            if not seen_first: first[a] += 1; seen_first = True
print('load', loads)
print('first-app-frame top:', ' '.join(a for a, _ in first.most_common(12)))
print('any-depth top:', ' '.join(a for a, _ in cnt.most_common(25)))
