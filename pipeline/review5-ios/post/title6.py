"""iOS editor heading reflow. Use the text and UIKit glass from the same take."""
import cv2 as cv
import numpy as np

def ease(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)

def focus(ink,phase):
    blurred=cv.GaussianBlur(ink,(0,0),3.75)
    w=ease((1.-phase)*1.65)
    return phase*(ink+(blurred-ink)*w)

def glass(i,source,before,after):
    # Leading contour and light transmission of the dismissing Heading menu.
    # Sample the real glass residual and only move the text showing through it.
    y,x=np.ogrid[565:1020,:1206]
    x,y=np.minimum(x,1205-x).astype('f'),y.astype('f')
    top,left,r,through={
        265:(744,271.5,124,.029),266:(731,277.,126,.117),
        267:(739,293.,159,.217),268:(790,316.,183,.282),
        269:(865,346.,196,.276),270:(958,395.,189,.20)
    }.get(i,(745 if i<=261 else 743,271.5,124,.0))
    shape=2.59
    d=(np.maximum(left+r-x,0.)**shape+np.maximum(top+r-y,0.)**shape)**(1./shape)-r
    m=ease((d+.8)/3.4)
    t=through+(1.-through)*m
    # Reconstruct the fractional coverage at the edge from the measured ink,
    # without flattening the shadow or the light-catching rim.
    a=before.mean(2)
    b=source.mean(2)
    weight=ease((230.-a)/58.)*ease((19.-np.abs(d))/7.)
    t=t+weight*(np.clip((249.-b)/np.maximum(249.-a,1.),through,1.)-t)
    # Smooth the residual under the measured rounded rim without disturbing
    # the menu's own chevrons or lettering.
    lift=source+(252.-before)*t[...,None]
    u=ease((lift.mean(2)-182.)/53.)*ease((14.-d)/4.)*ease((235.-a)/34.)
    washed=cv.GaussianBlur(lift,(0,0),4.1)
    lift+=np.clip(washed-lift,-23,23)*u[...,None]*.75
    return lift+(after-252.)*t[...,None]

def fix(self,i,f):
    if not 261<=i<=278 or f.shape[1]!=1206:return f
    # Before formatting the lower half is visible unobstructed at f188.
    # f280 is the settled italic text. All four line breaks agree exactly.
    old=self.still(188)
    new=self.still(280)
    title=self.still(260)
    q=f[430:1020]
    paper=252.
    out=np.full(q.shape,paper,dtype='f')
    def stamp(a,x,y,dx,dy,zx,zy,weight,sigma=0.):
        if np.max(weight)<.0001:return
        inc=paper-a.astype('f')
        if sigma>.3:inc=cv.GaussianBlur(inc,(0,0),sigma)
        if isinstance(weight,np.ndarray):
            inc=focus(inc,weight)
        else:inc*=weight
        mat=np.float32([[zx,0.,x+dx],[0.,zy,y+dy-430.]])
        out[:]-=cv.warpAffine(inc,mat,(1206,len(out)),flags=cv.INTER_CUBIC)
    # A soft left-to-right type transition follows the manual's two baselines.
    x=np.arange(1206,dtype='f')[None,:,None]
    u=ease((i-260.)/10.)
    a=ease((i-260.-x[:,:963]*.0102)/5.2)
    a[:,850:]=ease((i-265.5)/5.)
    stamp(title[432:543,:963],0.,432.,u*4.,-16.*u,1.-u*.065,1.-u*.10,1.-a)
    for ya,yb,xe,delay in [(432,537,715,0.),(537,662,498,1.45)]:
        p=ease((i-260.-delay-x[:,:xe]*.0128)/6.5)
        lag=1.-ease((i-260.-delay)/12.)
        stamp(new[ya:yb,:xe],0.,ya,-lag*4.,lag*6.,1.+lag*.050,1.-lag*.055,p)
    if i>=270:
        # The native flag takes the final few ticks to settle after the wrap.
        v=ease((i-270.)/7.)
        s=.20+.80*v+.065*np.sin(np.pi*v)
        stamp(new[537:656,499:577],499.,537.,41.*(1.-s),45.*(1.-s),s,s,ease(v*3.))
        stamp(f[537:656,577:615],577.,537.,0.,0.,1.,1.,ease((i-274.)/4.))
    offset=[4.,18.,43.,74.,103.,124.,136.,141.5,144.][min(i-261,8)]
    a=old[565:875].astype('f')
    b=new[709:1019].astype('f')
    p=ease((i-261.-x*.0086)/7.6)
    body=paper-focus(paper-a,1.-p)-focus(paper-b,p)
    mat=np.float32([[1.,0.,0.],[0.,1.,offset]])
    body=cv.warpAffine(body,mat,(1206,455),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    if i<=270:
        clean=(old if i<265 else new)[565:1020].astype('f')
        if i>=265:clean[:105]=paper
        body=glass(i,f[565:1020].astype('f') if i<265 else np.vstack((np.full((105,1206,3),paper,'f'),f[670:1020].astype('f'))),clean,body)
    out[135:]+=body-paper
    q[:]=np.clip(out+.5,0.,255.).astype('uint8')
    return f
