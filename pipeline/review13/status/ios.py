"""Register live timer rows from the simulator over the original long press."""
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
STAGE=ROOT/'.local/create13/status'
sys.path.insert(0,str(ROOT/'pipeline/review9/studio'))
import grade,sample8
from common import np,cv,read,mix,soft,blit,render

def read_card(name):
    image=cv.imread(str(STAGE/name))
    assert image.shape==(2622,1206,3)
    return cv.cvtColor(image[:1809],cv.COLOR_BGR2RGB)

class Timer(grade.Grade):
    def sync(self):
        super().sync()
        self.taps['taps'][4].update(y=470.)
        self.card=read_card('sim.png')
        self.down=read_card('pressed.png')
        assert cv.absdiff(self.card[1344:1476,333:873],self.down[1344:1476,333:873]).mean()>20
        self.picker=read_card('TimerProbe.app/Backdrop.png')

    def still(self,i):
        f=super().still(i)
        if i==504:
            f=f.copy()
            f[924:]=self.down[924:]
        return f

    def emoji_status(self,i,f):
        if 466<=i<476:
            # Follow the bottom of the notebook as it lifts away. Keep
            # the live sticker and defocus the picker underneath the menu.
            y=(1100,1052,996,958,935,924)[min(i-466,5)]
            p=soft((i-465.)/11.)
            k=soft((i-465.)/9.)
            base=mix(self.still(463)[y:],self.picker[y:],p)
            width=.67+.33*k+.038*np.sin(np.pi*p)
            top=max(y,948.+70.*(1.-p))
            m=np.float32([[width,0.,603.-603.*width],[0.,width,top-y-948.*width]])
            next_frame=cv.warpAffine(self.card,m,(1206,1809-y),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            xx=np.arange(1206,dtype='f')
            yy=np.arange(1809-y,dtype='f')[:,None]
            weight=soft((296.*width-np.abs(xx-603.))/20.)*soft((yy-top+y+11.)/11.)
            weight*=soft((top-y+679.*width-yy)/17.)*k
            blit(base,next_frame,weight)
            blit(f[y:],base,soft(np.arange(1809-y,dtype='f')[:,None]/8.))
        elif 476<=i<=505:
            f[924:]=(self.down if i>=503 else self.card)[924:]
        return super().emoji_status(i,f)

if __name__=='__main__':
    path=ROOT/'.local/review9/studio/iOS/emoji_status'
    source=STAGE/'sample.mp4'
    if not source.exists():sample8.encode(path,read(path/'slots.json'),source)
    shot=Timer(path,Path(sys.argv[1]).resolve())
    render(source,shot.output,shot.n,shot.taps,shot,shot.region)
