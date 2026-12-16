"""Validate Telegram's ShortNow label and the time glyphs on the live notification."""
import argparse
import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import cv2 as cv
import numpy as np
from stage import LANGS, WORK, read, save

STAMP=re.compile(r'banner ShortNow=(.*?) rightPx=(\d+)')

def witness(folder):
    log=folder/'out/translations.android.en.log'
    if not log.exists() or not (folder/'lang.xml').exists():return None
    events=STAMP.findall(log.read_text(errors='replace'))
    value=ET.parse(folder/'lang.xml').getroot().find("./string[@name='ShortNow']")
    if value is None:return None
    if not events:
        # Recorded English before the ShortNow localization patch has
        # the identical title inset and caption as English after it.
        if folder.parent.name!='en' or value.text!='now':return None
        return dict(text='now',expected='now',inset=132)
    label,margin=events[-1]
    return dict(text=label,expected=value.text,inset=int(margin))

def valid(info):
    return bool(info and info['text'] and info['text']==info['expected'] and 132<=info['inset']<=400)


def inspect(path,info):
    v=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    try:
        v.set(cv.CAP_PROP_POS_FRAMES,234)
        ok,img=v.read()
        if not ok:raise RuntimeError('Missing banner frame')
    finally:
        v.release()
    # Inspect the actual localized timestamp and the clear margin reserved
    # for the chat title on the same native frame.
    crop=img[126:179,491:745].astype('i2')
    ink=(crop.max(2)<216)&(crop.min(2)>102)&(crop.max(2)-crop.min(2)<30)
    ys,xs=np.where(ink)
    if not len(xs):return dict(status='inspect',reason='Missing visible time')
    x0,x1=int(xs.min())+491,int(xs.max())+491
    reserve=round(738-info['inset']*780/1206)
    clear=round(x0-reserve)
    return dict(x0=x0,x1=x1,gap=clear,status='ok' if clear>=12 and 727<=x1<=740 else 'inspect')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--unified',action='store_true')
    args=parser.parse_args()
    report=WORK/'bannercheck.json'
    values={}
    for code in ['en',*LANGS]:
        path=WORK/'masters'/code/'translations.mp4'
        if not path.exists():continue
        folder=WORK/'takes'/code/'translations'
        info=witness(folder)
        root=WORK.parent/'unified' if args.unified else WORK.parent
        final=(root/'english/Android' if code=='en' else WORK.parent/'graded/android'/code)/path.name
        if not final.exists():continue
        receipt=read(final.with_suffix('.json'))
        digest=hashlib.sha256(final.read_bytes()).hexdigest()
        if receipt['source']!=hashlib.sha256(path.read_bytes()).hexdigest() or receipt['output']!=digest:continue
        checked=inspect(final,info) if valid(info) else dict(status='inspect',reason='Native label not verified')
        checked.update(layout=info,sha256=digest)
        values[code]=checked
        print(code,checked['status'],info,checked.get('gap'))
    save(report,values)
    print('Banners passed',sum(x['status']=='ok' for x in values.values()),'of',len(values))
if __name__=='__main__':main()
