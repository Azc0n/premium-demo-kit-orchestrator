"""Use the actual Settings and Chat passes with the Review 9 shot boundaries."""
from pathlib import Path
import cv2 as cv, numpy as np, math, sys, importlib.util
from native import *
from functools import lru_cache
QUADS=np.float32([(0,0),(779,0),(779,1169),(0,1169)])
def module(name):
    spec=importlib.util.spec_from_file_location('local_effect_'+name,BASE/'post/focus'/(name+'.py'))
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    return m
@lru_cache(1)
def backdrop():
    y,x=np.ogrid[:1170,:780]
    v=np.sqrt(((y-560)/705)**2+((x-389)/470)**2)
    return (np.array([242,245,250])-np.minimum(1,v[...,None])*np.array([20,18,14])).round().astype('uint8')
def cube(a,b,p,right=False):
    # Camera transform and pullback from finish_clip._cube_single. Warp only the
    # exposed portions of the cards so 19 pairs can share the same geometry.
    sgn=-1 if right else 1;w=780;h=1170;d=3.1*w
    q=math.sin(math.pi*p);s=math.sin(.5*math.pi*p)*sgn;c=math.cos(.5*math.pi*p)
    result=backdrop().copy()
    def face(image,l,z,r,v,shade):
        xl=l*c+z*s;xr=r*c+v*s
        zl=-l*s+z*c;zr=-r*s+v*c
        lc=d/(zl*390+d+390+.18*w*q);rc=d/(zr*390+d+390+.18*w*q)
        x0=390+390*xl*lc;x1=390+390*xr*rc
        if x1<=x0+.1:return
        lo=max(0,int(x0));hi=min(w,math.ceil(x1)+1)
        pts=np.float32([(x0-lo,585-585*lc),(x1-lo,585-585*rc),(x1-lo,585+585*rc),(x0-lo,585+585*lc)])
        mat=cv.getPerspectiveTransform(QUADS,pts)
        dim=cv.convertScaleAbs(image,alpha=1.-.13*abs(shade))
        card=cv.warpPerspective(dim,mat,(hi-lo,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        mask=np.zeros((h,hi-lo),dtype='uint8')
        cv.fillConvexPoly(mask,np.int32(16*pts),255,cv.LINE_AA,shift=4)
        dest=result[:,lo:hi]
        dest[:]=cv.blendLinear(card,dest,mask.astype('f')/255.,(255-mask).astype('f')/255.)
    face(a,-1,-1,1,-1,s)
    if right:face(b,-1,1,-1,-1,c)
    else:face(b,1,-1,1,1,c)
    return result
def reveal_time(pictures):
    """Keep the profile header while the private subtitle reveals its time."""
    # revealLastSeen briefly removes the entire title stack in its
    # privacy effect (typically 569..596). Use this take's two settled
    # states of that stack. Leave the overlay taps on their own clock.
    from itertools import islice
    source=iter(pictures)
    yield from islice(source,565)
    window=list(islice(source,45))
    roi=np.s_[716:859,32:748]
    visible=lambda f: (f[737:786,290:490,1]<52).sum()>500
    if not visible(window[0]) or not visible(window[-1]):
        raise ValueError('Unregistered native last-seen title')
    old,new=window[0][roi].copy(),window[-1][roi].copy()
    for i,frame in enumerate(window):
        if 3<=i<len(window)-1:
            p=min(1.,max(0.,(i-4.)/12.))
            p=p*p*(3.-2.*p)
            frame[roi]=cv.addWeighted(old,1.-p,new,p,0.)
        yield frame
    yield from source

def scene(lang,name,N,normalized,overlay,clip):
    cube_scene=name=='message_privacy'
    legacy=name=='message_privacy_legacy'
    timing=([('S',0,59,31),('C',91,179,31),('S',211,389,30),('C',420,959,29)] if cube_scene else
            [('A',0,386,51),('B',106,235,51)] if legacy else [('A',0,448,33),('B',482,950,31)])
    if not cube_scene:module_fx=module('legacy' if legacy else 'finish_clip')
    root=I/'raw'/lang/name
    paths={key:root/key for key,_,_,_ in timing}
    nframes={k:round(read(I/'prep'/lang/name/'ios'/k/'script.json')['duration']*60) for k in paths}
    passes={k:enumerate(normalized(v,'top',nframes[k])) for k,v in paths.items()}
    if name=='last_seen':
        passes['B']=enumerate(reveal_time(f for _,f in passes['B']))
    if cube_scene:
        from adjacent import sticker_phases
        passes['C']=enumerate(sticker_phases(f for i,f in passes['C']))
    if legacy:
        from scroller import privacy
        passes['A']=enumerate(privacy((f for i,f in passes['A'])))
        from review import script
        class Projection:effect=module_fx
        script('review9/ios17/settings8.py').settle_flip(Projection())
    taps={k:overlay(v,'top') for k,v in paths.items()}
    count=0
    for idx,(key,begin,end,after) in enumerate(timing):
        for j,f in passes[key]:
            if j<begin:continue
            taps[key].apply(j,f)
            if not count:first=f.copy()
            if idx and j==begin:
                for t in range(1,trans+1):
                    p=t/(trans+1)
                    if cube_scene:g=cube(prev,f,clip.ease_cubic_bezier(.42,0,.58,1,p),idx==2)
                    elif legacy:g=module_fx.flip_frame(prev,f,p,'left')
                    else:g=module_fx.swap_frame(prev,f,p,1.,'up')
                    yield np.ascontiguousarray(g);count+=1
            if name=='last_seen':
                from review import shine
                shine(f,count)
            elif cube_scene:
                from review import payment
                payment(f,count)
            yield f;count+=1
            if j==end:prev=f.copy();trans=after;break
    for t in range(1,trans+1):
        p=t/(trans+1)
        if cube_scene:g=cube(prev,first,clip.ease_cubic_bezier(.42,0,.58,1,p),True)
        elif legacy:g=module_fx.flip_frame(prev,first,p,'right')
        else:g=module_fx.swap_frame(prev,first,p,1.,'down')
        yield np.ascontiguousarray(g);count+=1
    while count<N:yield first;count+=1
    assert count==N
