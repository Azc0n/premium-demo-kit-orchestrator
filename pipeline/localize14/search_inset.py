"""Check the native subscriber search lens at a constant distance from both edges."""
import numpy as np
import cv2 as cv
from scene_spec import GEOMETRY as G

W,H=G['width'],G['height']
PX=W/G['ios_width_pt']
EDGE=G['ios_bottom_inset_pt']*PX
R=G['ios_button_diameter_pt']*PX/2
CX,CY=round(W-EDGE-R),round(H-EDGE-R)
RADIUS=R+.5

def locate(luma):
    # Only the lens ink is dark inside this band. The rightmost component
    # excludes the occasional timestamp and thumbnail near the button.
    # The 35 px glyph sits on live glass, so its antialiased edge can measure
    # a pixel narrower or taller on single frames. Position is checked below.
    x0,y0=CX-30,CY-27
    m=np.uint8(luma[y0:CY+27,x0:W-16]<86)
    components=cv.connectedComponentsWithStats(m)[2][1:]
    for x,y,w,h,n in sorted(components.tolist(),reverse=True):
        if 33<=w<=42 and 33<=h<=42 and 200<=n<=680:
            return x0+x+(w-1)/2,y0+y+(h-1)/2
    raise ValueError('missing search glyph')

def check(luma):
    x,y=locate(luma)
    if max(abs(x-CX),abs(y-CY))>1:
        raise ValueError(f'iOS search inset changed: glyph at {x}, {y}')
    return x,y
