"""Validate source identity and continuous coverage of the status views."""
from hashlib import sha256
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
HOME=ROOT/'.local/create12/gifts'
KING='634511fabd1d2daafd40f4572cc701c31475ef87474a6a30c2c073b28d9ed41e'


def verify(dest,name,area,t0,t1,t2):
    home=HOME/('ios' if name=='iOS' else 'Android/gifts')
    spec=home/('qr/qr-studio.json' if name=='iOS' else 'assets/gifts.android.json')
    data=json.loads(spec.read_text())
    assert data['gifts'][0]==data['upgradeResult']
    assert data['statusGift']==data['upgradeResult']['slug']=='Papakha-2893'
    path=home/data['upgradeResult']['model']['file']
    assert sha256(path.read_bytes()).hexdigest()==KING
    v=cv.VideoCapture(str(dest/name/'gifts.mp4'))
    assert (v.get(3),v.get(4),v.get(5),v.get(7))==(780,1170,60,1140)
    x,y,r,b=area
    for i in range(1140):
        ok,f=v.read()
        assert ok,(name,i)
        if i==0:first=f.copy()
        if i==1139:assert np.array_equal(first,f)
        if name=='Android' and (i<=31 or 62<=i<=161 or i>=1128):
            tile=f[380:437,470:526] if i<=31 or i>=1128 else f[114:161,462:509]
            assert np.count_nonzero(tile[:,:,2].astype('f')-tile[:,:,1]>65)>440,('ruby',i)
        if name=='Android' and 557<=i<=615:
            tiles=cv.cvtColor(f[620:],cv.COLOR_BGR2GRAY)
            if i in (559,560,562,563,614,615):
                assert cv.absdiff(previous,tiles).mean()>1.,('grid refresh',i)
            previous=tiles
        if not t0<=i<=t2+53:continue
        roi=f[y:b,x:r].astype('f')
        blue,green,red=cv.split(roi)
        gold=np.count_nonzero((red>149)&(green>75)&(red-blue>67))
        white=np.count_nonzero(roi.min(2)>183)
        dark=np.count_nonzero(roi.max(2)<112)
        distance=np.linalg.norm(roi-np.median(roi[:3],axis=(0,1)),axis=2)
        assert np.count_nonzero(distance>69)>430,('missing',name,i)
        if i<=t1:assert gold>340 and white>490,('king',name,i)
        elif t1+14<=i<=t2-2:assert white>180 and 150<dark<430,('cap',name,i)
        elif i>=t2+18:assert dark>530 and white>150,('pepe',name,i)
    v.release()
    print(name,'1140 frames, seamless, original #2893, status visible from',t0,'to',t2+53)


if __name__=='__main__':
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else HOME.parent/'final'
    verify(dest,'iOS',(505,550,574,633),512,565,628)
    verify(dest,'Android',(489,410,554,479),484,543,603)
