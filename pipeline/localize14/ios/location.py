"""Continuous thumbnail-to-map transform using the actual full-height MKMapView."""
import cv2 as cv,numpy as np
from locale_polish import sm
from returns import status_alpha,strip_status,status as draw_status

# Projected pin x on the original animation in 780 px coordinates.
OPEN=(665,660,641,616,590,558,523,495,473,455,441,430,420,413,406,402,398,396,393,392,391,390)
CLOSE=(390,394,405,424,454,493,529,558,580,597,611,622,631,639,646,652,657,660,663,664,665)

def maplayer(profile,original,status):
    # Replace the fixed status glyphs with adjacent map tiles. The map
    # tap target and zooming contour never contain a second device status.
    glyphs=status_alpha(status)
    mat=strip_status(original,glyphs)
    # Crop away only the sync stripe and device edge outside the visible shot.
    mat[1662:]=mat[1661:1662]
    bare=strip_status(profile,glyphs)
    # Find the pin inside the press target even where the About paragraph
    # occupies an additional line in the localized profile.
    original=profile[482:852,603:744]
    red=np.int16(original[...,0])-original[...,1]>75
    rows=np.where(red.sum(1)>14)[0]
    midpoint=np.mean(rows)+482. if len(rows)>10 else 649.
    print('MKMapView pin',round(midpoint,2),flush=True)
    def transform(c):
        q=np.clip((c-390.)/275.,0.,1.)
        if q<.0001:return full.copy()
        if q>.9999:return profile.copy()
        s=1.-.82*q
        x0=c-390.*s
        y0=midpoint*q+477.*(1.-q)-477.*s
        shade=1.-.13*sm((1.-q)/.5)
        result=cv.convertScaleAbs(bare,alpha=shade)
        left=max(0,int(x0-2))
        top=max(0,int(y0-2))
        right=min(780,int(x0+s*780+3))
        bottom=min(1170,int(y0+s*1696+3))
        tile=result[top:bottom,left:right]
        y,x=np.ogrid[top:bottom,left:right]
        w=np.minimum(x-x0,x0+s*780.-x)
        h=np.minimum(y-y0,y0+s*1696.-y)
        r=84.*s*sm((.998-s)/.158)+8.*sm((1.-s)/.06)
        boundary=np.hypot(np.maximum(0.,r-w),np.maximum(0.,r-h))
        boundary+=np.minimum(0.,np.maximum(r-w,r-h))
        alpha=np.float32(sm((r+.8-boundary)/1.8))
        matrix=np.float32([[s,0,x0-left],[0,s,y0-top]])
        pane=cv.warpAffine(mat,matrix,tile.shape[1::-1],flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        tile[:]=cv.blendLinear(pane,tile,alpha,1.-alpha)
        draw_status(result,glyphs)
        if q>.88:result=cv.addWeighted(result,1.-sm((q-.88)/.12),profile,sm((q-.88)/.12),0.)

        return result
    full=mat[:1170].copy()
    draw_status(full,glyphs)
    return transform

def atlas(stream):
    frames=list(stream)
    base=frames[17][:1170]
    tap=frames[29][:1170]
    flight=maplayer(tap,frames[85],base)
    for n,f in enumerate(frames):
        if 23<=n<32:
            q=sm((n-23.)/7.)
            yield cv.addWeighted(base,1.-q,tap,q,0.)
        elif 32<=n<52:yield flight(OPEN[n-31])
        elif 151<=n<170:yield flight(CLOSE[n-150])
        elif 170<=n<=176:
            q=sm((n-170.)/6.)
            yield cv.addWeighted(tap,1.-q,base,q,0.)
        else:yield f[:1170].copy()
