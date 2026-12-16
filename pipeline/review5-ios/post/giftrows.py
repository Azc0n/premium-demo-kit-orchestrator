"""Trim each reel's trailing edge once its value has settled.

Source pixels come from the neutral inset of the very same cell. The moving
sheet is followed by its Model label. No text or animation is substituted.
"""
import numpy as np
import cv2 as cv

def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)

def fix(self, i, f):
    if self.ios and i==61:
        # The profile bar changes contrast in f61 but its list renderer
        # draws twice at one position. Register the next list halfway back.
        s=f.shape[1]/402.
        # The fixed controls end at 108 pt. Move only the source title
        # under their edge. The next frame still includes the fixed controls.
        y=round(115*s)
        shift=round(6.5*s)
        next_rows = self.still(62)[y-shift:len(f)-shift]
        label=round(108*s)
        end=round(128*s)
        f[label:end]=f[label+shift:end+shift].copy()
        alpha=smooth((np.arange(y,len(f),dtype=np.float32)/s-115.)/7.)[:,None,None]
        f[y:] = np.uint8(f[y:]+(next_rows.astype('f')-f[y:])*alpha+.5)
        return f
    f = clean_reel(self, i, f)
    if self.ios and 472 <= i < 550:
        from gift_reveal import reveal
        return reveal(self, i, f)
    return f

def clean_reel(self, i, f):
    if self.ios and 1121<=i<=1139:
        return close_sheet(self,i,f)
    if not 325<=i<=484 or not self.ios:
        return f
    h,w = f.shape[:2]
    scale = w / 402.
    p = lambda n: round(scale*n)
    if not hasattr(self, '_giftlabel'):
        self._giftlabel = cv.cvtColor(f[p(370):p(390),p(27):p(87)],cv.COLOR_RGB2GRAY)
    dy = 0
    if i >= 467:
        left = cv.cvtColor(f[p(366):,p(27):p(87)],cv.COLOR_RGB2GRAY)
        sim = cv.matchTemplate(left, self._giftlabel, cv.TM_CCOEFF_NORMED)
        _,score,_,(_,y) = cv.minMaxLoc(sim)
        if score < .61:
            return f
        dy = y+p(366)-p(370)
    # The slot aperture is wider than the settled single-line label.
    # During the last spring pass the preceding row retreats by 3–6 pt.
    for top,onset in ((360,418),(400,374),(440,328)):
        if i<onset: continue
        left,right = p(124),p(279)
        y = p(top) + dy
        if y+p(2) >= h: continue
        start,end = y+p(1),min(h,y+p(11))
        row = f[start:end,left:right]
        if not row.size: continue
        u = smooth((i-onset)/9.)
        ycoord = (np.arange(start,end,dtype=np.float32)-y+.5)/scale
        wipe = smooth((10.8-ycoord)/.75) * u
        neutral = np.median(f[start:end,p(288):p(342)],axis=1)
        if neutral.mean()<238:continue
        # Saturated foreground particles belong to the live confetti.
        channels = row.astype(np.float32)
        keep = smooth((np.ptp(channels,axis=2)-71.)/22.)
        # Lilac and amber flakes have less contrast on the light table.
        warm = smooth((channels[:,:,0]-channels[:,:,1]-5.)/11.)
        keep = cv.dilate(np.maximum(keep,warm), np.ones((3,3),np.uint8))
        mask = wipe[:,None]*(1.-keep)
        row[:] = np.clip(row+(neutral[:,None,:]-row)*mask[:,:,None]+.5,0,255).astype(np.uint8)
    return f

def close_sheet(self, i, f):
    # UIKit keeps a corner mask until the covering screen is released.
    # Ease that exposed edge into the actual destination of the pop.
    if not 1121<=i<=1139:
        return f
    h,w = f.shape[:2]
    s = w / 402.
    initial = self.still(0)
    u = float(smooth((i-1121)/17.))
    H = round(294*s)
    # Look up the width of the peripheral strip outside the controller.
    # The account cover is dark at both edges and its parent is white.
    for right in (False,True):
        first = initial[:,::-1] if right else initial
        current = f[:,::-1] if right else f
        probe = current[round(145*s):round(156*s),:round(24*s)].mean(axis=(0,2))
        margin = next((x for x,luma in enumerate(probe) if luma<183.),len(probe))
        old_r = 68*s
        side = int(round(78*s))
        y,x = np.ogrid[:H,:side]
        y=y.astype(np.float32)+.5
        x=x.astype(np.float32)+.5
        # Touch the border only. In particular the clock and the controls
        # remain exactly as captured throughout the slide.
        d0 = np.hypot(np.maximum(0,old_r+margin-x),np.maximum(0,old_r-y))-old_r
        mask = smooth((d0+3*s)/(3*s))
        r = old_r*(1-u)
        d1 = np.hypot(np.maximum(0,r+margin*(1-u)-x),np.maximum(0,r-y))-r
        m = mask*smooth((1.25-d1)/2.5)
        if u>.96:
            m += (mask-m)*smooth((u-.96)/.04)
        dst = current[:H,:side]
        src = first[:H,:side]
        dst[:] = (dst+(src.astype(np.float32)-dst)*m[:,:,None]+.5).astype(np.uint8)
    return f
