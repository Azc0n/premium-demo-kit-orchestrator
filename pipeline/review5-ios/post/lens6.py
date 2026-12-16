"""Lift the captured table out of the native toolbar and settle into its own rows."""
import numpy as np, cv2 as cv

def ease(t):
    t=max(0.,min(t,1.))
    return t*t*(3.-2.*t)

# Top edge of the native header in the 1206 px master. Keep its late motion
# exactly in phase with the natural scroll including the sub-frame cadence.
edge=[1790,1771,1750,1725,1704,1681,1659,1637,1613,1591,1568,1545,1522,1498,1474,1450,1426,1402,1377,1353,1328,1303,1278,1253,1228,1203,1193,1167,1127,1100,1076,1050,1039,1015,988,963,937,911,883]
def fix(self,i,f):
    if not 361<=i<405 or f.shape[1]!=1206:return f
    h,w=f.shape[:2]
    page=self.still(410)
    base=f.copy()
    y0=edge[i-371] if i>=371 else h
    if y0<h:
        # Remove the header entering from below. The toolbar resting on a
        # blank composer is available in the same take before the attachment.
        blank=self.still(170)
        n=y0-3
        base[n:]=blank[n:]
    k=[360,362,365,368,370,372,374,376,378,380,382,384,386,388,390,392,395,398,401,403]
    def sample(p):return np.interp(i,k,p)*1206/390
    lx=sample([26,39,64,99,127,160,191,221,252,277,295,311,322,331,336,340,347,354,358,358.95])
    ly=sample([24,37,62,96,114,132,139,146,151,155,158,159,160,161,162,163,165,180,208,222.5])
    tx=sample([194,194,194,194,194,194,194,194,194,194,194,194,194,194,195,195,195,195,195,195])
    ty=sample([558,546,530,515,503,491,478,468,461,456,453,449,444,437,428,417,398,375,353,336])
    radius=sample([12,18,31,48,57,66,69,73,72,66,56,46,37,29,23,18,12,9,8,8])
    # The new table is taller. Unfold the lower lines as it rejoins the page.
    # The reference never reverses direction at the top. Track that
    # edge separately as the lower rows continue unfolding behind the bar.
    upper=(1150,1144,1139,1134,1130,1126,1123,1120,1118,1116,1114,1112,1109,1105,
           1100,1093,1083,1071,1055,1035,1013,988)
    cy=ty if i<383 else upper[i-383]+ly*.5
    cx=tx
    if i>=403:lx,ly=1110.,688.
    x1=max(0,int(cx-lx*.5)-115);x2=min(w,int(cx+lx*.5)+115)
    y1=max(0,int(cy-ly*.5)-115);y2=min(h,int(cy+ly*.5)+115)
    yy,xx=np.ogrid[y1:y2,x1:x2]
    dx=xx.astype('f')+.5-cx
    dy=yy.astype('f')+.5-cy
    ex=np.maximum(np.abs(dx)+radius-lx*.5,0.)
    ey=np.maximum(np.abs(dy)+radius-ly*.5,0.)
    dist=np.sqrt(ex*ex+ey*ey)-radius
    # Preserve the measured line widths in the middle as the rim refracts
    # at the edges, then bring every rule back to the source pixel grid.
    power=1.-ease((i-376.)/25.)
    u,v=(dx/(lx*.5))**2,(dy/(ly*.5))**2
    mx=603.+(172.*(1.-ease((i-376.)/22.)))+dx*(1.-power*(.19+.14*u*u-.12*v))
    my=1186.-62.*power+dy*(1.-power*(.075+.14*v*v-.136*u))
    align=ease((i-379.)/18.)
    my+=(dy*(688./ly-1.))*align
    mx+=(dx*(1110./lx-1.))*align
    # Let the top of the real table enter the lens earlier so the heading
    # has clear space above it when it crosses the last line of the paragraph.
    top_y=1186.-62.*power-ly*.5*(1.-power*.215)-(.5*(688.-ly))*align
    pull=ease((i-372.)/12.)*max(0.,top_y-849.)
    my-=pull*np.maximum(0.,-dy/(ly*.5))**1.3*(1.-.58*np.minimum(1.,u))
    src=cv.remap(page,(mx-.5).astype('f'),(my-.5).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # The leading serif of the heading otherwise protrudes on the left
    # for eleven frames while the rest of its letters sit behind glass.
    if 376 < i < 399:
        height=y0-152
        part=base[height:y0-9,:186]
        lead=ease((i-376.)/7.)*(1.-ease((i-393.)/6.))
        aa=np.clip((np.arange(186,dtype='f')[None,:]-176.)/(-43.),0.,1.)*lead
        part[:]=np.uint8(part+(255.-part)*aa[...,None]+.5)
    field=base[y1:y2,x1:x2]
    shade=.117*ease((i-362.)/12.)*(1.-ease((i-388.)/14.))
    # The curved rim defocuses the approaching text on both sides. This
    # keeps the paragraph from joining the ink inside the floating header.
    power=ease((i-363.)/9.)*(1.-ease((i-397.)/5.))
    if power>.001:
        fringe=np.clip(1.-abs(dist)/20.,0.,1.)[...,None]
        blur=cv.GaussianBlur(src,(15,15),3.0)
        src=np.uint8(src+(blur.astype('f')-src)*fringe*(power*.76)+.5)
        backing=cv.GaussianBlur(field,(27,27),7.)
        tone=np.maximum(backing,225)
        field[:]=np.uint8(field+(tone.astype('f')-field)*fringe*(power*.93)+.5)
    a=field.astype('f')*(1.-shade*np.exp(-(np.maximum(dist,0.)/44.)**2))[...,None]
    mask=np.clip(.5-dist,0.,1.)*ease((i-360.)/5.)
    field[:]=np.uint8(.5+a+(src-a)*mask[...,None])
    # The table passes behind the button strip. Reduce transmission first,
    # then let the real glass take over as the rolling surface flattens.
    if i>=371:
        strip=self.still(170)
        alpha=ease((i-372.)/5.)
        yy,xx=np.ogrid[1655:h,0:w]
        sx=np.minimum(np.minimum(np.abs(xx-102),np.abs(xx-1104)),np.maximum(np.abs(xx-603)-358,0.)).astype('f')
        sy=(yy-1725.).astype('f')
        mask=np.clip(67.5-np.sqrt(sx*sx+sy*sy),0.,1.)[...,None]*alpha
        region=base[1655:]
        region[:]=np.uint8(.5+region+(strip[1655:].astype('f')-region)*mask)
    if i>398:
        a=ease((i-401.)/4.)
        # At final alignment the lower edge and toolbar are again native.
        mask=np.clip((np.arange(h,dtype='f')[:,None,None]-1658.)/22.,0.,1.)*a
        base[1630:]=np.uint8(.5+base[1630:]+(f[1630:].astype('f')-base[1630:])*mask[1630:])
    return base
