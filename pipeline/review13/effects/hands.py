"""Equal optical size for both animated thumb cells in the send preview."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from overlay import publish,cv,np,soft,blit

class Hands:
    def __init__(self,platform):
        self.ios=platform=='iOS'

    def track(self,i):
        # Track the picker, not the centroid of the moving thumb. Keep
        # each TGS's original rotation, overshoot and hand-drawn spacing.
        if self.ios and 67<=i<=390:
            y=np.interp(i,[269,*range(270,291),296,383,384,385,386,387,388,389,390],
                         [716,714,684,658,622,580,531,485,445,415,391,379,368,360,354,349,
                          344,341,338,336,334,332,328,328,324,316,302,280,254,224,192])
            return 104.,y,85.,soft((i-66)/6.),180 if i>382 else 0
        if not self.ios:
            if 65<=i<=391:
                x=np.interp(i,[65,*range(66,78),266,*range(267,286),290],
                         [192,169,154,143,137,133,131,131,132,135,137,139,139,139,
                          143,149,156,161,167,172,176,180,183,186,189,191,192,194,195,196,197,198,198,198])
                y=np.interp(i,[65,*range(66,78),266,*range(267,286),290],
                         [375,337,308,288,275,267,265,265,267,271,275,279,279,279,
                          275,265,257,250,242,236,230,226,220,216,212,210,208,206,204,202,201,200,199,199])
                return x,y,77.-7.*np.clip((i-266)/15.,0.,1.),soft((i-64)/3.),0
            if 555<=i<=602:
                x=np.interp(i,[*range(555,566),568,600,601,602],[169,166,161,157,153,149,147,145,143,143,141,139,139,166,217])
                y=np.interp(i,[*range(555,566),568,600,601,602],[249,252,258,262,266,269,272,274,275,277,278,279,279,317,386])
                return x,y,min(77.,77.-max(0.,i-600)*6),soft((i-554.)/3.),0

    def __call__(self,src,geo,i,f):
        state=self.track(i)
        if not state:return f
        left,y,gap,weight,top=state
        f=f.copy()
        for j in range(2):
            if not self.ios and j and 555<=i<=596:
                # The native football and teddy bear cover this slot.
                # Do not magnify their edges with the occluded thumb.
                if i<580:continue
            x=left+j*gap
            l,r=round(x-gap*.5),round(x+gap*.5)
            a,b=max(top,round(y-44)),round(y+44)
            region=f[a:b,l:r]
            yy,xx=np.ogrid[a:b,l:r]
            # Native light material, sparkle and emoji arrive in the same
            # exposure. Restrict the transform to gold art and its outline.
            dx,dy=xx+.5-x,yy+.5-y
            zoom=(1.31 if self.ios else (1.31-.07*soft((i-266.)/15.)*soft((555.-i)/7.)))+.016*j
            mat=np.float32([[zoom,0.,(1.-zoom)*(x-l-.5)],[0.,zoom,(1.-zoom)*(y-a-.5)]])
            enlarged=cv.warpAffine(region,mat,(r-l,b-a),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            def ink(img):
                p=img.astype('f')
                amount=soft((p[:,:,0]-p[:,:,2]-41.)/60.)*soft((p[:,:,1]-p[:,:,2]+6.)/52.)
                return cv.GaussianBlur(cv.dilate(amount,np.ones((5,5),'u1')),(5,5),.86)
            matte=ink(enlarged)
            # Preserve confetti, hearts and the blue interactive ring in front.
            raw=region.astype('f')
            mask=(raw[:,:,0]<154)&((raw[:,:,2]-raw[:,:,0])>39)
            matte*=1.-soft((156.-raw[:,:,0])/36.)*mask
            matte*=soft((gap*.5-abs(dx))*.43)*soft((44.-abs(dy))/4.)
            blit(region,enlarged,weight*matte)
        return f
if __name__=='__main__':publish('effects',Hands)
