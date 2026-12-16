"""Use the AVD menu above the toolbar scrim. Sweep only across the service bubble."""
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
D=ROOT/'.local/create13'

def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def shimmer(f,i,ios=False):
    # Keep the white lettering readable: lift the material behind each
    # glyph and illuminate the outline as the band crosses it.
    t=(i-319.)/56.
    if not 0<t<1:return f
    cx,cy,w,h=(388.,1030.,407.,43.) if ios else (390.,1024.,426.,44.)
    y,x=np.ogrid[990:1059,158:622]
    d=np.hypot(np.maximum(0.,abs(x-cx)-.5*(w-h)),y-cy)-.5*h
    q=(x-cx+(y-cy)*.41+(.5-t)*(w+349.))
    beam=.19*np.exp(-.5*(q/61.)**2)+.26*np.exp(-.5*(q/21.)**2)
    light=beam*(.76+.52*np.exp(-((d+1.5)/2.2)**2))*smooth((1.-d)/2.5)
    raw=f[990:1059,158:622]
    raw[:]=np.rint(raw+(255.-raw)*light[:,:,None])
    return f

def android():
    sys.path.insert(0,str(ROOT/'pipeline/review11/android'))
    import build
    render=build.render
    def install():
        build.install()
        import r8pm
        grade=render.replay.grade
        old=grade.adjust
        engine=render.replay.engine
        schedule=engine.tap_schedule
        def approach(tap,*args,**kwargs):
            states=schedule(tap,*args,**kwargs)
            if tap.frame==29:
                # Keep the approach ring inside the usable status-bar area.
                for tick,(x,y,a,b,alpha) in list(states.items()):
                    ratio=min(1.,(np.hypot(x-390.,y-40.)-27.)/max(b,.01))
                    states[tick]=(x,y,a*ratio,b*ratio,alpha)
            return states
        engine.tap_schedule=approach
        clear=r8pm.status
        def status(e,f,stamp,*args):
            if 412<=e.menu_frame<=604:
                # The upper chat mask used to punch two rounded holes
                # through Reply between Back and the title. Composite the
                # entire moving native panel on top including its shadow.
                native=f[103:200,:440].copy()
                clear(e,f,stamp,*args)
                y,x=np.ogrid[103:200,:440]
                opacity=smooth((y-103.)/18.)*smooth((440.-x)/17.)*smooth((x-4.)/15.)
                area=f[103:200,:440]
                area[:]=np.rint(area+(native.astype('f')-area)*opacity[:,:,None])
                return f
            return clear(e,f,stamp,*args)
        r8pm.status=status
        def adjust(e,i,f):
            e.menu_frame=i
            image=shimmer(old(e,i,f),i)
            if i in (632,633,634,635,636,756,757,758,759,760):
                # The speaker of the illustrated phone may enter only
                # after clearing the physical camera. Restore its own
                # backing from the clean flanks as it enters and leaves.
                gain=smooth((636.-i)/2.) if i<700 else smooth((i-756.)/1.5)
                x=np.arange(324,456,dtype='f')[None,:,None]
                a=image[:110,308:324].mean(1,keepdims=True)
                b=image[:110,456:472].mean(1,keepdims=True)
                plate=a+(b-a)*(x-316.)/148.
                image[:110,324:456]=np.rint(image[:110,324:456]*(1-gain)+plate*gain)
            return image
        grade.adjust=adjust
    render.install_passes=install
    render.CLIPS=('pm_noforwards',)
    render.SCRATCH=D/'sharing'
    render.OUT=D/'edits/Android'
    sys.argv=sys.argv[:1]
    render.main()

if __name__=='__main__':
    if 'Android' in sys.argv:android()
    else:
        sys.path.insert(0,str(ROOT/'pipeline/review13'))
        from overlay import publish
        sys.argv=sys.argv[:1]+['iOS']
        publish('pm_noforwards',lambda platform:lambda src,geo,i,f:shimmer(f,i,True))
