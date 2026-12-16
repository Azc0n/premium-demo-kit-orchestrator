from folders import *
import spot
orig=json.load(open(Q/'pills.json'))
names=['Orders','Delivery','VIP','Feedback']
# Unit response at 60 fps. The spring passes the intended size once,
# relaxes and is released without a stationary hold. A shorter return
# stroke settles through 1.0. Every slot is continuous with both rest poses.
spring=np.array([0,.009,.049,.138,.277,.462,.654,.814,.929,.989,1.,.975,.933,.891,.856,.834,.821,.805,.77,.694,.578,.432,.276,.144,.046,-.01,-.025,-.019,-.009,-.002,0,0])
# Keep colour separate from scale. The tint remains vivid at peak
# and fades evenly rather than fluctuating with the spring.
def tint(t):
 if not t:return 0.
 q=min(1,max(0,min((t+.25)/10,(26-t)/10)))
 return q*q*(3-2*q)
def state(name,t):
 if name not in names:return 0
 u=t-31-30*names.index(name)
 return u if 0<u<31 else 0
def response(name,t):
 v=state(name,t);k=int(v)
 return spring[k]*(k+1-v)+spring[k+1]*(v-k)
def recolor(h):return np.array([int(h[k:k+2],16)for k in [1,3,5]],dtype='f')
def pixels(p):return map(int,p['px'])
def shift_layer(M,x,y,z,tx=0,ty=0):
 rows,cols=M.shape[:2]
 return cv.warpAffine(M,np.array([[z,0,(1-z)*(x-.5)+tx],[0,z,(1-z)*(y-.5)+ty]],dtype=np.float32),(cols,rows),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT,borderValue=0)
def to8(m):return np.clip(m+.5,0,255).astype('u1')
def alpha_luma(a):return cv.cvtColor(a,cv.COLOR_RGB2GRAY).astype('f')
def compose(ix):
 g=json.load(open('geo%d.json'%ix))
 raw=np.memmap('clean%d.rgb'%ix,mode='r',dtype='u1').reshape(210,1808,1206,3)
 neutral=raw[0].copy()
 lev=spot.Timeline(orig)
 bg=np.full_like(neutral,255)
 labels=[];tag_rows={}
 dim_retain=.3
 avatar=neutral[525:606,70:151]
 gray_ref=float(avatar.mean());ks=(255-raw[:,525:606,70:151].mean(axis=(1,2,3)))/(255-gray_ref)
 # Capture actual glyphs, preserving antialiasing and the application's
 # font. The tab layers are sampled once from the initial native frame.
 if ix==0: bx,by,BX,BY=180,366,1080,458
 else:bx,by,BX,BY=170,357,1012,444
 strip=neutral[by:BY,bx:BX].copy()
 for p in g['tabs'][1:5]:
    x,y,w,h=pixels(p)
    title=p['title']
    sx,sy=x-bx,y-by
    ink=alpha_luma(neutral[y:y+h,x:x+w])
    px=neutral[y:y+h,x:x+w].astype('f')
    color=np.percentile(px.reshape(-1,3),.5,axis=0).astype('f')
    matte=np.clip((253-ink)/(253-np.percentile(ink,.5)),0,1).astype('f')
    matte[matte<.044]=0
    mask=np.zeros(strip.shape[:2],dtype='f')
    mask[sy:sy+h,sx:sx+w]=matte
    # Only the captured letterforms are removed. The strip keeps its
    # native material and selected-tab glass.
    strip[mask>0]=np.percentile(px.reshape(-1,3),90,axis=0).astype('u1')
    highlight=recolor(orig['colours'][title] if ix==0 else p['colour'])
    labels.append((title,sx+w/2,sy+h/2,color,highlight,mask))
 for p in g['pills']:
    x,y,w,h=pixels(p)
    if y>1770 or x>1120:continue
    tag_rows.setdefault(y,[]).append(p)
 groups=[]
 for y,row in tag_rows.items():
    row.sort(key=lambda p:p['px'][0])
    left=y0=0
    left=row[0]['px'][0];right=row[-1]['px'][0]+row[-1]['px'][2]
    h=row[0]['px'][3]
    high=y-18;low=y+h+18
    # The live Android recording already carries the app's smaller pulse.
    # Replace exactly that line with the same pixels at rest, including
    # sufficient padding to cover the outermost highlight position.
    L=left-28;R=right+115
    slab=neutral[high:low,L:R].copy()
    cells=[]
    for p in row:
        x,y1,w,h=pixels(p)
        name=p['title']
        sx,sy=x-L,y1-high
        # A tiny native white margin preserves the real corner antialiasing.
        pad=3
        color=np.zeros_like(slab)
        yi=slice(sy-pad,sy+h+pad);xi=slice(sx-pad,sx+w+pad)
        color[yi,xi]=255-slab[yi,xi]
        slab[yi,xi]=255
        cells.append((name,sx,sy+h/2,w,color))
    groups.append((high,low,L,R,slab,cells))
 def make(t):
    d=lev.dim(t)
    if d<=0:return raw[t]
    k=1-(1-dim_retain)*d
    if ix==0:
        frame=cv.addWeighted(raw[t],k,bg,1-k,0); frame[:162]=raw[t,:162]
    else:
        frame=raw[t].copy()
        k=min(1.,max(.29,ks[t]))
    stage=255-(255-strip.astype('f'))*k
    for title,x,y,color,highlight,mask in labels:
        p=response(title,t);s=1+(.287 if ix==0 else .32)*p
        dx=4.5*p if title=='Orders'else 0
        active=tint(state(title,t)) if p else 0
        base=255-(255-color)*(1-.49*d if ix==0 else 1)
        tone=base+(highlight-base)*active
        alpha=mask if p==0 else np.clip(shift_layer(mask,x,y,s,dx),0,1)
        stage+=(tone-stage)*alpha[...,None]
    frame[by:BY,bx:BX]=to8(stage)
    if ix:
        # The light navigation surface picks up the highlighted native tab colour.
        # Keep the clock outside the tint and feather into the tab-strip shadow.
        for title,_,_,_,hl,_ in labels:
            weight=.123*tint(state(title,t))*max(0,response(title,t))
            if weight<.0001:continue
            header=frame[156:461]
            yy=np.arange(len(header),dtype='f')
            fade=np.minimum(1.,np.minimum((yy+1)/26.,(len(header)-yy)/12.))
            header[:]=to8(header*(1.-(1.-hl/255.)[None,None,:]*(fade*weight)[:,None,None]))
    for high,low,L,R,slab,cells in groups:
        stage=cv.convertScaleAbs(slab,alpha=k,beta=255*(1-k))
        offs=0.
        for name,x,y,w,cell in cells:
            p=response(name,t-1.35)
            s=1+(.315 if ix==0 else .36)*p
            rendered=shift_layer(cell,x,y,s,offs)if abs(offs)>.0001 or s!=1 else cell
            cv.subtract(stage,rendered,stage)
            offs+=(w+5)*(s-1)
        frame[high:low,L:R]=stage
    return frame
 return make
def write(ix):
 target=W/ps[ix];target.mkdir(exist_ok=True);file=target/'pulse.mov'
 make=compose(ix)
 # Canonical intermediate. Finish from RGB without another lossy encode.
 args=['ffmpeg','-y','-v','error','-f','rawvideo','-s','1206x1808','-pix_fmt','rgb24','-r','60','-i','-','-an','-filter_threads','1','-vf','scale=780:1170:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24','-threads','3','-c:v','libx264rgb','-preset','ultrafast','-crf','0','-g','30','-video_track_timescale','60000','-color_primaries','bt709'if ix else'smpte432','-color_trc','bt709'if ix else'iec61966-2-1',str(file)]
 proc=subprocess.Popen(args,stdin=subprocess.PIPE)
 try:
    for t in range(210):
        f=make(t);proc.stdin.write(f.tobytes())
 finally:
    proc.stdin.close()
    assert proc.wait()==0
if __name__=='__main__':
 for z in sys.argv[1:]:
    i=int(z);write(i)
