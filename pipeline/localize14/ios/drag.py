"""Track localized All/Family labels through Review 13's original glass and true page motion."""
from review import script,read,R
import numpy as np,cv2 as cv
from locale_polish import sm

def glyphs(f):
    y=372
    im=f[y-24:y+24,:590]
    gray=cv.cvtColor(im,cv.COLOR_RGB2GRAY).astype('f')
    indices=np.flatnonzero(np.sum(gray<144,0)>2)
    runs=[p for p in np.split(indices,np.flatnonzero(np.diff(indices)>20)+1) if len(p)>3]
    if len(runs)<3:raise ValueError('Cannot locate localized tab labels')
    def text(run):
        left=max(0,int(run[0])-3);right=min(590,int(run[-1])+4)
        patch=gray[:,left:right]
        bg=float(np.median(patch[:3]))
        alpha=np.clip((bg-3.-patch)/(bg-5.),0.,1.)
        alpha[alpha<.065]=0.
        return (left+right)*.5,alpha
    return [text(r) for r in runs[:3]]

class FolderDrag:
    def __init__(self,a,b):
        self.lens=script('review12/glass/reorder.py')
        start,end=glyphs(a),glyphs(b)
        self.all_x,self.all_text=start[0]
        self.fam_x,self.fam_text=start[1]
        self.dest_fam,_=end[0];self.dest_all,_=end[1]
        self.wa=2.*(self.all_x-36.)
        self.wf=2.*(self.dest_fam-36.)
        assert self.wa>45. and self.wf>45.,(self.wa,self.wf)
        self.w=round(min(start[2][0]-start[2][1].shape[1]/2.,end[2][0]-end[2][1].shape[1]/2.))-4
        self.y=303;self.bottom=428
        self.zone=np.s_[self.y:self.bottom,:self.w]
        self.ios=True
        self.xx=np.arange(self.w,dtype='f')[None,:]+.5
        self.yy=np.arange(self.y,self.bottom,dtype='f')[:,None]+.5
        self.a=a[self.zone].astype('f');self.b=b[self.zone].astype('f')
        # Sample the genuine strip next to Work while preserving the
        # curved outside edge and search material at both resting poses.
        def clean(f):
            x=self.xx;y=self.yy
            w=max(self.wa,self.wf)+8.
            sdf=self.lens.sdf(x,y,36.+w*.5,372.5,w,67.)
            mask=np.maximum(sm((3.-sdf)/2.),sm((x-90.)/10.)*sm((39.-abs(y-372.5))/5.))
            color=np.median(f[:,-12:-1],axis=1,keepdims=True)
            return self.lens.cover(f,color,mask)
        self.ground0=clean(self.a);self.ground1=clean(self.b)
        self.edge=sm((self.w-self.xx)/12.)*sm((self.yy-self.y)/6.)*sm((self.bottom-self.yy)/7.)

    def render(self,i,f):
        lib=self.lens
        back=i>195
        if not back:
            contact=sm((i-99.)/10.)*sm((148.-i)/13.)
            travel=sm((i-104.)/30.)+.031*np.exp(-((i-134.)/5.5)**2)
            family=sm((i-110.)/21.)
            lift=sm((i-100.)/11.)*sm((143.-i)/14.)
        else:
            contact=sm((i-218.)/10.)*sm((266.-i)/13.)
            travel=1.-sm((i-224.)/27.)-.033*np.exp(-((i-251.)/4.4)**2)
            family=1.-sm((i-229.)/20.)
            lift=sm((i-219.)/11.)*sm((260.-i)/13.)
        mix=lib.mix
        x=mix(self.all_x,self.dest_all,travel)
        y=372.-lift*(6.5 if back else 8.4)
        fx=mix(self.fam_x,self.dest_fam,family)
        ground=mix(self.ground0,self.ground1,sm((i-101.)/10.)*sm((234.-i)/12.))
        wide=mix(self.wa,self.wf,family)
        dist=lib.sdf(self.xx,self.yy,36.+wide/2.,372.,wide,66.)
        ground=lib.cover(ground,np.float32([228.,228.,229.])+family*4.,sm((.8-dist)/1.6))
        family_ink=lib.coverage(self.fam_text,fx,372.-self.y,1.,self.w,self.bottom-self.y)
        ground=lib.cover(ground,np.float32([5,5,6]),family_ink)
        width=mix(mix(self.wa,self.wa*.8,family),self.wa*1.07,lift)
        # The original lens estimates displacement in the 3× viewport.
        # Convert solely its optical coordinates, never the native labels.
        factor=1206./780.
        temp=cv.resize(ground,None,fx=factor,fy=factor,interpolation=cv.INTER_LINEAR)
        viewport=object.__new__(lib.Lift)
        viewport.ios=True; viewport.y=0
        viewport.xx=np.arange(temp.shape[1],dtype='f')[None,:]+.5
        viewport.yy=np.arange(temp.shape[0],dtype='f')[:,None]+.5
        lens=viewport.lens(temp,x*factor,(y-self.y)*factor,width*factor,mix(104.,135.,lift),contact)
        glass=cv.resize(lens,(self.w,self.bottom-self.y),interpolation=cv.INTER_AREA)
        text=lib.coverage(self.all_text,x,y-self.y,1.+.30*lift,self.w,self.bottom-self.y)
        glass=lib.cover(glass,np.float32([5,5,6]),text)
        tile=mix(mix(self.a,self.b,family),glass,min(1.,contact*3.+lift))
        region=f[self.zone]
        region[:]=np.rint(lib.cover(region.astype('f'),tile,self.edge)).clip(0,255).astype('u1')

def drag(stream):
    seq=list(stream)
    lift=FolderDrag(seq[92],seq[180])
    pos={int(k):v for k,v in read(R/'pipeline/review7/ios/page.json').items()}
    for i,f in enumerate(seq):
        if 99<i<149 or 218<i<267:lift.render(i,f)
        if i in pos:
            a,b,_=pos[i]
            dx=round(sum(w*pos.get(j,(a,b,0 if j<i else 1206))[2] for w,j in zip((1,4,6,4,1),range(i-2,i+3)))*780/1206./16.)
            old=f[412:429].copy()
            f[412:,:780-dx]=seq[a][412:,dx:]
            f[412:,780-dx:]=seq[b][412:,:dx]
            ramp=np.linspace(0.,1.,17,dtype='f')[:,None,None]
            f[412:429]=np.rint(old*(1.-ramp)+f[412:429]*ramp).astype('u1')
        yield f
