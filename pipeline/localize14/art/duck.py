"""Original Review 13 jaw and fold, with a localized sponsored card."""
from pathlib import Path
import sys,cv2 as cv,numpy as np
R=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(R/'pipeline/review12/duck'))
from bite import Bite,soft,blit,LOWER,paper

def broad(f,lo,hi,limit=.71):
    rows=(f[lo:hi,50:490].min(2)>188).mean(1)
    idx=np.flatnonzero(rows>limit)+lo
    return [a for a in np.split(idx,1+np.flatnonzero(np.diff(idx)>2)) if len(a)>5]
def lower(f,ios):
    rows=broad(f,0,508 if ios else 374)
    if not rows:raise ValueError('missing post')
    return int(rows[-1][-1])+1
def frame(v,i):
    if int(v.get(1))!=i:v.set(1,i)
    ok,f=v.read()
    if not ok:raise ValueError(i)
    return cv.cvtColor(f,cv.COLOR_BGR2RGB)
def stretch(dst,src,y,dy):
    if y<2:return
    mat=np.float32([[1,0,0],[0,1,dy]])
    dst[:y]=cv.warpAffine(src,mat,(780,y),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)

class LocalDuck(Bite):
    def __init__(self,platform,lang,src):
        super().__init__(platform)
        ios=self.ios
        from gameplay import Movie
        self.language=lang
        self.game=Movie(ios)
        self.game.register(src,platform)
        self.movies={}
        base=src.frame(None,122)
        after=src.frame(None,216)
        self.pre=lower(base,ios)
        self.post=int(broad(after,0,804)[-1][-1])+1
        rows=broad(after,0,self.post,limit=.59)
        y=self.post
        for r in reversed(rows):
            if y-int(r[-1])>37:break
            y=int(r[0])
        self.cap=after[y:self.post,:(669 if ios else 670)].copy()
        if len(self.cap)<118 or len(self.cap)>330:raise ValueError(('caption',y,self.post))
        self.excess=len(self.cap)-(180 if ios else 172)
        # The height of the translated post and of the localized CTA vary
        # independently. Use each card's actual border and real baseline.
        card_y=next(int(a[0]) for a in broad(base,self.pre+354,1040) if len(a)>20)
        # Measure the outer white edge before separating the sponsored
        # message from its two actions. Both the label and the copy can
        # change the width. Do not cut the right edge at the English width.
        mask=np.uint8(base[card_y:card_y+170].min(2)>188)
        shapes=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
        x,_,w,_=cv.boundingRect(max(shapes,key=cv.contourArea))
        right=x+w
        if not 490<=right<=670:raise ValueError(('sponsor width',right))
        width=right+8
        # Sample the clean close control before the recorded tap. Align
        # the top of this moving card to the resting exposure using the
        # actual localized text. The final pass draws a single moving ring.
        clean=src.frame(None,93)
        template=base[card_y:card_y+116,49:429,1]
        score=cv.matchTemplate(clean[card_y-12:1008,49:429,1],template,cv.TM_CCOEFF_NORMED)
        top=card_y-12+int(score.argmax())
        if score.max()<.82:raise ValueError(('sponsor offset',lang,platform,score.max()))
        cx=right+(46 if ios else 51)
        start=right-62
        base[card_y-4:card_y+143,start:cx+42]=clean[top-4:top+143,start:cx+42]
        self.actions=slice(width-1,cx+42)
        bottom=card_y+ (268 if ios else 282)
        scan=base[card_y:1080,50:510].min(2)
        bright=((scan>188).mean(1)>.4)
        ends=np.flatnonzero(~bright & (np.arange(len(scan))>185))
        if len(ends):bottom=min(bottom+64,int(ends[0])+card_y)
        bottom=min(bottom,1038 if ios else 1019)
        self.card_y=card_y
        x0=4
        y0=card_y-4
        h=bottom-y0+3
        data=base[y0:y0+h,x0:width].copy()
        contours=cv.findContours(np.uint8(data.min(2)>188),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
        matte=np.zeros(data.shape[:2],np.uint8)
        cv.drawContours(matte,[max(contours,key=cv.contourArea)],-1,255,cv.FILLED)
        a=cv.GaussianBlur(matte,(5,5),.7).astype('f')[:,:,None]/255.
        if a.mean()<.70 or not 180<h<375:raise ValueError((lang,platform,'card',x0,y0,h,a.mean()))
        self.ad=np.dstack((data*a,a))
        self.rect=x0,y0,width-x0,h
        self.shift=min(0,(995 if ios else 1000)-bottom)
        # Use the original supplied backdrop, sampled against this take's
        # colour encoding. No English text or UI survives in this plate.
        if ios:self.wall=paper(platform,base,after)
        else:
            from poll_loop import layers
            self.wall=layers(src.frame(None,0))[0]
        self.dy=min(0,(268 if ios else 282)-(bottom-card_y))
        from common import engine
        import tempfile,json
        with tempfile.TemporaryDirectory() as t:
            taps=Path(t)/'taps.json'
            pos=(cx,755 if ios else 753)
            taps.write_text(json.dumps(dict(screen_width_pt=402,taps=[dict(kind='tap',t=2.05,x=pos[0]*402/780,y=(pos[1]+self.dy)*402/780)])))
            self.ring=engine.Overlay(engine.load_taps(str(taps),402),engine.RING,780/402,0,780,1170)
        self.plate=base
        self.stop=after
        self.card_gap=(409 if ios else 432)
        self.rect=x0,(317 if ios else 284)+self.card_gap-4+self.dy,width-x0,h
        # Retain the actual subscriber controls, including the localized
        # title, and mask the wallpaper *under* their separate silhouettes.
        yy,xx=np.ogrid[983:1170,:780]
        if ios:
            # The native iOS control grows for longer strings. Preserve
            # its actual footprint during scrolling and during the bite.
            # At this exposure the poll starts on the left, outside
            # the glass. Only the right half of the centered label
            # is clear of the post in all languages, including RTL.
            _,cols=np.where(base[1057:1098,390:663].max(2)<96)
            if not cols.size:raise ValueError('missing mute label')
            self.stem=max(121.5,float(cols.max())-18.)
            x=np.maximum(abs(xx-390.)-self.stem,0.)
            self.bar=soft((39.6-np.minimum(np.hypot(x,yy-1076.6),np.hypot(xx-725.,yy-1076.6)))/1.8)
        else:
            x=np.maximum(abs(xx-442.)-280.,0.)
            self.bar=soft((43.-np.minimum(np.hypot(x,yy-1062.),np.hypot(xx-57.,yy-1062.)))/2.)
            handle=np.hypot(np.maximum(0.,abs(xx-389.5)-100.5),yy-1146.)
            self.bar=np.maximum(self.bar,soft((5.-handle)/1.5))
        self.barplate=base[983:].copy()
        self.data={'gameplay':'registered-60-v1','card':list(self.rect),'post':[self.pre,self.post],'extra':self.excess,'shift':self.dy}
        print('localized bite',platform,lang,self.data,flush=True)
    @staticmethod
    def edge(f):
        m=np.uint8(f[:939].min(2)>190)
        cs=cv.findContours(m,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
        ys=[y+h for x,y,w,h in [cv.boundingRect(c) for c in cs] if 609<=w<=681 and x<37 and y<327 and h>54]
        return max(ys) if ys else None
    def __call__(self,i,f):
        ios=self.ios
        first,end=min(self.game.edges),max(self.game.edges)
        if i<first or i>end:return self.game.apply(i,f)
        re=self.game.edges[i]
        actual=self.edge(f)
        # Sample every locale at the same 60 Hz position. Language-specific
        # wrapping changes the top of the movie, never the clock or jaw.
        transfer=soft((i-first)/17.)*soft((end-i)/(19. if ios else 11.))
        # With short captions the next poll may already be at the top.
        # It is as wide as the video post, but the outgoing caption can
        # only move up. Do not register the incoming poll as the movie.
        if i>226 and (actual is None or actual>re+180):return f
        if 122<=i<=190:
            re=round(self.glide[i-119])+1
        fit=self.dy*(1.-soft((i-123.)/15.))
        y=round(re+fit)
        out=self.wall.copy()
        size=len(self.cap)
        # Cap the video at its native width. No English text, date or
        # reaction labels can pass the first scanline of its caption.
        cap_start=y-size
        self.game.draw(out,i,cap_start)
        start=max(cap_start,0)
        if y>start:
            out[start:y,:self.cap.shape[1]]=self.cap[start-cap_start:]
            # Use the original forward button on the actual video post.
            out[max(0,y-96):y,670:]=self.stop[self.post-min(96,y):self.post,670:]
        point,cover=self.actor(out,i,y-1.)
        if i<124:
            # Restore only the localized sponsor; the TGS above is clear.
            top=y+self.card_gap-4
            x,_,w,h=self.rect
            height=min(h,1014-top)
            if height>0:
                shot=self.plate
                offset=self.card_y-4
                a=self.ad[:height,:,3:4]
                patch=out[top:top+height,x:x+w]
                patch[:]=np.uint8(.5+patch*(1.-a)+shot[offset:offset+height,x:x+w]*a)
        if i<=129:
            cy=y+self.card_gap-4 if i<124 else self.rect[1]
            limit=min(152,1014-cy)
            if limit>0:
                base=self.card_y-4
                shot=self.plate
                area=out[cy:cy+limit,self.actions]
                a=soft((130.-i)/6.)
                blit(area,shot[base:base+limit,self.actions],a)
        if 124<=i<158:self.eat(out,i,point,cover)
        if 95<=i<=139:
            self.ring.apply(i,out)
        # Keep the bottom of the channel visible through the floating
        # subscriber controls. The following poll enters only on return.
        blit(out[983:],self.barplate,self.bar)
        if transfer<1.:
            # Register the two native scrolls before switching to the
            # middle plate. Never dissolve two moving lines of text.
            if actual is None:return f
            at=round((1.-transfer)*actual+transfer*y)
            adjusted=self.wall.copy()
            stretch(adjusted,f,1013,at-actual)
            smooth=self.wall.copy()
            stretch(smooth,out,1013,at-y)
            line=at-size
            if i<116 and at>0:
                # Remove the share action adjacent to the sticker only.
                a=max(0,at+274)
                if ios and a<1014:adjusted[a:min(a+127,1014),394:509]=self.wall[a:min(a+127,1014),394:509]
            blended=cv.addWeighted(adjusted,1.-transfer,smooth,transfer,0)
            if at>0 and transfer>.22:
                blended[max(0,line):at,:self.cap.shape[1]]=self.cap[max(0,-line):]
            blended[1013:]=cv.addWeighted(f[1013:],1.-transfer,out[1013:],transfer,0)
            # Select one live source for the top video. Use the common
            # moving caption baseline to conceal the switch of recordings.
            roof=max(0,min(1013,line))
            # Project into the final viewport. Filling a positive offset
            # by replicating the top scanline smears the game on entry.
            self.game.draw(smooth,i,roof)
            blended[:roof]=smooth[:roof]
            self.movies[i]=roof
            # A moving poll can be translucent only under the toolbar.
            if i>225 and actual>0:
                start=min(1012,at+(406 if ios else 425))
                end=min(1013,start+29)
                a=soft((np.arange(start,1013,dtype='f')-start)/(end-start))
                blit(blended[start:1013],adjusted[start:1013],a[:,None])
            return blended
        self.movies[i]=cap_start
        return out
