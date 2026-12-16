"""Register the two actual bot messages on a continuous 26-frame arrival."""
from native import *
import numpy as np,cv2 as cv
from locale_polish import sm
from channel import matte

# Last bright pixel of the previous bubble measured in the full-resolution
# reference. Travel varies with the number of localized caption lines.
PATH=np.float32([1048,1046,1027,987,932,871,813,760,708,657,615,584,
                 563,548,537,528,521,515,511,508,505,503,501,501,500,499,499])

def wall(f):
    path=R/'pipeline/clips/wallpapers/assets/bg4/Default.png'
    src=cv.imread(str(path))
    raw=cv.resize(src,(1210,2622))[:1809,2:1208,::-1]
    base=cv.resize(raw,(780,1170),interpolation=cv.INTER_AREA)
    x=base[349:713:3,::4].reshape(-1,3).astype('f')
    x=np.c_[x,np.ones(len(x))]
    y=f[349:713:3,::4].reshape(-1,3).astype('f')
    use=np.abs(x[:,:3]-y).max(1)<23.
    for threshold in (12.,8.,6.,4.):
        if use.sum()<300:raise ValueError('Default paper not visible')
        model=np.linalg.lstsq(x[use],y[use],rcond=None)[0]
        use=np.abs(np.einsum('ik,kj->ij',x,model)-y).max(1)<threshold
    return cv.transform(base,model.T.astype('f'))

def layer(frame,bg,start,stop):
    fg=frame[start:stop].copy()
    cover=matte(fg,bg[start:stop])
    return fg,cover

def over(frame,art,y,alpha):
    fg,m=art
    lo=max(0,int(y)-2); hi=min(len(frame),int(y)+len(fg)+3)
    if hi<=lo:return
    mat=np.float32([[1,0,0],[0,1,y-lo]])
    area=frame[lo:hi]
    crop=(780,len(area))
    rgb=cv.warpAffine(fg,mat,crop,flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    weight=cv.warpAffine(m,mat,crop,flags=cv.INTER_LINEAR)*np.float32(alpha)
    area[:]=cv.blendLinear(rgb,area,weight,1.-weight)

def glass(before,paper):
    # The simulator delivers the complete album in one tick. Move the
    # two real bubbles behind the native controls during the registered
    # slide. The empty portions of the first frame supply both pieces of
    # stationary glass, including every locale’s actual labels and icons.
    # EdgeEffectView.generateEdgeGradient, sampled at 1/16 intervals.
    def fade(u):
        return np.interp(u,np.linspace(0.,1.,17),
            [1.,.9902,.9755,.9463,.901,.8302,.7378,.6141,.4826,.3581,
             .24,.1513,.0888,.0498,.0332,.0166,0.])
    def layer(lo,hi):
        y,x=np.ogrid[lo:hi,:780]
        def capsule(left,right,top,bottom):
            radius=(bottom-top)*.5
            dx=np.maximum(0.,abs(x-(left+right)*.5)-(right-left)*.5+radius)
            return sm((radius+1.-np.hypot(dx,y-(top+bottom)*.5))/2.)
        original=before[lo:hi].astype('f')
        if lo==0:
            # The upper material extends past the bot banner. Use the
            # app’s own settled state at either end of this movement.
            falloff=sm((y-79.)/174.)*(.30+.70*sm((y-211.)/150.))
            # The title expands for wider localized contact names.
            diff=original[162:173]-paper[162:173]
            title=np.flatnonzero(diff[:,125:317].max(2).mean(0)>30.)
            if not len(title):raise ValueError('Unregistered contact title')
            left=124+int(title[0])
            controls=np.maximum.reduce([capsule(*rect) for rect in (
                (31,118,124,211),(left,779-left,124,211),(662,749,124,211),(30,750,229,323))])
        else:
            # Fade the wallpaper over 60 pt beginning 20 pt ahead of
            # the input, as in ChatControllerNode. The controls still
            # transmit the passing photograph inside their silhouettes.
            falloff=1.-.70*fade((1154.-y)/116.)
            controls=np.maximum.reduce([capsule(left,right,1077,1155)
                                        for left,right in ((15,93),(104,676),(687,765))])
        # Keep the native control shadows without copying the previous
        # message tail at the top of the lower band.
        native=sm((y-1050.)/19.) if lo else sm((361.-y)/24.)
        baseline=paper[lo:hi]+np.float32(native[...,None])*(original-paper[lo:hi])
        weight=np.float32(falloff)
        transmissive=np.float32(controls)
        # Keep dark text and opaque artwork out of the glass transmission.
        clear=sm((original.min(2)-128.)/58.)
        clear*=sm((115.-np.ptp(original,axis=2))/38.)
        return lo,hi,baseline,paper[lo:hi].astype('f'),weight[...,None],transmissive[...,None],clear[...,None]
    bands=[layer(0,361),layer(1038,1170)]
    def composite(art):
        for lo,hi,back,wall,w,glass,clear in bands:
            area=art[lo:hi]
            # Soften only the material inside each control. Keep the
            # adjacent message sharp right up to its optical boundary.
            delta=area.astype('f')-wall
            behind=cv.GaussianBlur(delta,(13,13),2.)*.34*clear
            through=(1.-glass)*delta+glass*behind
            area[:]=np.clip(back+w*through+.5,0,255).astype('u1')
    return composite

def sequence(before,after):
    paper=wall(before)
    high=(after[345:698,205:735].mean(2)<145.).mean(1)>.47
    chunks=np.flatnonzero(np.convolve(high.astype('i'),np.ones(18,dtype='i'),mode='valid')>=16)
    if not len(chunks):raise ValueError('Missing bouquet after delivery')
    album=345+int(chunks[0])+2
    movement=1048.-album+16.
    print('Bouquet',album,'travel',movement,flush=True)
    previous=layer(before,paper,570,1066)
    # Exclude the preceding bubble just above the native album.
    incoming=layer(after,paper,album-6,1066)
    composite=glass(before,paper)
    for j,d in enumerate(PATH):
        if not j:yield before.copy();continue
        if j==len(PATH)-1:yield after.copy();continue
        p=(1048.-d)/549.
        a=sm((j-1.)/8.)
        art=paper.copy()
        over(art,previous,570.-movement*p,1.)
        over(art,incoming,album-6.+movement*(1.-p),a)
        composite(art)
        base=art
        # Registration may differ by one point near the compressed tail.
        q=sm((j-18.)/7.)
        if q>0:base=cv.addWeighted(base,1.-q,after,q,0.)
        yield base

def bloom(seq):
    it=iter(seq)
    for _ in range(127):yield next(it)
    frames=[next(it) for _ in range(27)]
    yield from sequence(frames[0],frames[-1])
    yield from it
