"""One presentation clock for the Pixel wallpaper sequence.

Native touch timing is preserved in the take. Rebuild the three sheets
and both colour changes from the recorded endpoints, giving the viewer
time to see each state. The interactive heart plays frame for frame.
"""
from functools import lru_cache
import os
import json

import cv2 as cv
import numpy as np

from wall_clock import CLOCK, OUTPUT_FRAMES, RAW_FRAMES

T = CLOCK['Android']
VERSION = 'Pixel wallpaper clock 4.'


def position(j):
    """Frame from the unmodified Pixel stream. No blending of text."""
    if j < T[42]:
        return min(j, 42)
    if j < T[94]:
        # The overflow menu opens and closes at its native speed.
        return min(42+j-T[42], max(75,94+j-T[94]))
    if j < T[140]:
        return min(94+j-T[94], 139)
    if j < T[178]:
        return min(140+j-T[140], 177)
    if j < T[216]:
        return min(178+j-T[178], 215)
    if j < T[281]:
        return min(216+j-T[216], 280)
    if j < T[341]:
        return min(281+max(0,j-T[281]-12), 340)
    if j < T[601]:
        return min(341+j-T[341], max(570,601+j-T[601]))
    if j < T[604]:
        return min(601+j-T[601], 603)
    if j < T[681]:
        return 681+j-T[681]
    if j < T[691]:
        return max(681,691+j-T[691])
    return 691+j-T[691]


class TimedSource:
    """Stream through the source once. Stills still use camera frame numbers."""
    def __init__(self, native):
        self.native = native
        if native.count < RAW_FRAMES:
            raise ValueError(('Pixel wallpaper capture length', native.count))
        self.count = OUTPUT_FRAMES

    def __getattr__(self, name):
        return getattr(self.native, name)

    def frame(self, crop, index):
        return self.native.frame(crop, position(index))

    def frames(self, crop, start, count):
        first, last = position(start), position(start+count-1)
        raw = self.native.frames(crop, first, last-first+1)
        current = first-1
        for j in range(start, start+count):
            target = position(j)
            while current < target:
                frame = next(raw)
                current += 1
            yield frame.copy()


def current(meta):
    return meta.get('frames')==OUTPUT_FRAMES and VERSION in meta.get('notes','')


def publish_master(edit, process, publish):
    # Reuse only a master produced with the same clock. Old 870-frame
    # masters can be regenerated directly from the original Pixel stream.
    info = edit.out/'master.json'
    meta = json.loads(info.read_bytes()) if info.exists() else {}
    if not current(meta):
        process.render(edit.code, edit.key)
        meta = json.loads(info.read_bytes())
    if not current(meta):
        raise ValueError('Missing Pixel wallpaper clock')
    path = edit.out/'graded.mp4'
    stage = path.with_suffix('.'+str(os.getpid())+'.tmp')
    if not path.exists() or not path.samefile(edit.srcpath):
        os.link(edit.srcpath, stage)
        stage.replace(path)
    publish(edit.code,'Android',edit.key,path,meta['notes'],expected=meta['sha256'])
    print('APPROVED',edit.code,edit.key,meta['notes'],flush=True)


def encode(film, args, edit):
    # The SDK recording keeps its original 870 frames, including the
    # interactive sticker. The shared encoder sees the presentation length.
    source = film.open_source
    frames = TimedSource(source(args.inp))
    args.edit_frame = Presentation(edit)
    edit.note += ' '+VERSION
    film.open_source = lambda path: frames if path==args.inp else source(path)
    try:
        film.cmd_finish(args)
    finally:
        film.open_source = source


def ease(u):
    t = min(1., max(0., u))
    return t*t*(3.-2.*t)


def glide(u):
    t = min(1., max(0., u))
    return 1.-(1.-t)**4*(1.+4.*t)


class Presentation:
    def __init__(self, edit):
        import r8walls as native
        import gallery14 as gallery
        from layers import wallpaper
        from rlottie_python import LottieAnimation
        self.native = native
        self.gallery = gallery
        self.edit = edit
        self.paper = wallpaper('wallpapers','Default',238)
        self.sticker = LottieAnimation.from_tgs(str(edit.path/'assets/laugh-original.tgs'))
        self.origin = edit.start.get('drivenFrame',143)
        self.rate = next(b['params']['rate'] for b in
                         json.loads((edit.path/'script.android.json').read_bytes())['beats']
                         if b.get('name')=='playSticker')
        self.prepared = False

    def pose(self, j, background):
        # The sticker is driven by its original file at 60 Hz even when
        # the chat or the confirmation panel is stationary. Match the
        # exact 201 dp size and alignment measured on the Pixel.
        tick = (self.origin+round(j*self.rate))%180
        art = np.asarray(self.sticker.render_pillow_frame(tick,width=390,height=390))
        return art[:,:,:3] + background*(1.-art[:,:,3:4].astype('f')/255.)

    def initial(self, j, f):
        from android_ink import protect
        # The native overflow dims the entire conversation slightly.
        # Measure this live on the strip to the left of the sticker.
        area=np.s_[640:700,275:327]
        shade = np.clip(float(f[area].mean())/self.paper[area].mean(), .87, 1.)
        pos = np.s_[638:1028,357:747]
        f[pos] = np.uint8(np.clip(self.pose(j,self.paper[pos])*shade+.5,0,255))
        return protect(f,light=False)

    @lru_cache(1)
    def palettes(self):
        a,b = self.edit.still(213),self.edit.still(175)
        tile = np.s_[807:1028]
        # Match an interior card, excluding its moving selection ring.
        template = a[826:1005,600:721]
        score = cv.matchTemplate(b[826:1005],template,cv.TM_CCOEFF_NORMED)
        shift = 600-int(score.argmax())
        if not 145 <= shift <= 180 or score.max()<.80:
            raise ValueError(('Native wallpaper carousel',shift,float(score.max())))
        left = np.hstack([a[tile],b[tile][:,-shift:]])
        right = np.hstack([a[tile][:,:shift],b[tile]])
        return a,b,tile,left,right,shift

    def theme(self, j):
        a,b,tile,left,right,shift = self.palettes()
        k = j-T[140] if j<T[178] else j-T[178]
        t = glide(k/27.)
        if j>=T[178]:
            t=1.-t
        if t<=0.:return a.copy()
        if t>=1.:return b.copy()
        # Both sampled strips use the same coordinates after alignment.
        # Animate the outline in that space before moving the row.
        p = ease(t)
        frame = cv.addWeighted(a,1.-p,b,p,0)
        row = cv.addWeighted(left,1.-p,right,p,0)
        # Never draw two translated buttons or two glyphs over each
        # other. Let the material persist while each caption fades.
        for roi in (np.s_[1063:1125,55:725],np.s_[739:798,19:80]):
            v,w=a[roi],b[roi]
            blank=lambda m: np.median(m[1:4,2:9],axis=(0,1)).astype('f')
            bv,bw=blank(v),blank(w)
            base=bv+(bw-bv)*p
            text=(v-bv)*max(0.,1.-2*p)+(w-bw)*max(0.,2*p-1.)
            frame[roi]=np.uint8(np.clip(base+text+.5,0,255))
        frame[tile] = cv.warpAffine(row,np.float32([[1,0,-shift*t],[0,1,0]]),
                                     (780,row.shape[0]),flags=cv.INTER_CUBIC,
                                     borderMode=cv.BORDER_REPLICATE)
        return frame

    def picker(self, j, f):
        from wallpaper_presets import TOP
        if j>=T[94]+12:
            f = self.edit.still(0).copy()
        elif j>=T[94]+4:
            # Never show the SDK's temporary loading tiles.
            f[TOP:] = self.edit.still(0)[TOP:]
        f = self.initial(j,f)
        p = glide((j-T[94]-4)/35.)
        y = round(1170-(1170-TOP)*p)
        if y<1170:
            sheet = self.edit.still(213)[TOP:TOP+1170-y]
            h = min(48,len(sheet))
            yy,xx = np.ogrid[:h,:780]
            alpha = np.clip(48.-np.hypot(np.maximum(0.,47.-yy),
                                        np.maximum(0.,np.abs(xx-389.5)-342.)),0.,1.)
            self.native.composite(f[y:y+h],sheet[:h],alpha)
            f[y+h:] = sheet[h:]
        return f

    def lift(self, j):
        from android_ink import protect
        sheet = self.native.gallery(self.edit)
        t = glide((j-T[216])/35.)
        y = round(1170*(1.-t))
        frame = protect(self.edit.still(213).copy(),light=False)
        out = cv.convertScaleAbs(frame, alpha=1.-.11*t)
        status = cv.addWeighted(out[:84],1.-t,sheet[:84],t,0.)
        out[y:] = sheet[:1170-y]
        out[y:min(y+84,1170)] = sheet[84:85]
        out[:84] = status
        return out

    @lru_cache(1)
    def slider(self):
        # The SDK drag advances several percent on a single display tick
        # and then lingers at the end. Index its localized labels by the
        # actual white fill position. Keep all digits on their own baseline.
        e=self.edit
        index={}
        def edge(image):
            x=np.flatnonzero(image[250:258,223:453].min(2).mean(0)<220.)
            if not x.size:raise ValueError('Unregistered native dimmer')
            return int(x[0])+223
        start,stop=376,421
        for i,frame in enumerate(e.src.frames(e.geo.crop, start, 100),start):
            index[edge(frame)]=frame[253:314,457:558].copy()
        a,b=e.still(start),e.still(stop)
        left,right=edge(a),edge(b)
        if not 95<right-left<165:raise ValueError(('Native dimmer',left,right))
        return a,b,left,right,index

    def dimmer(self,i):
        a,b,left,right,labels=self.slider()
        t=ease((i-376.)/43.) if i<=431 else 1.-ease((i-431.)/39.)
        edge=left+(right-left)*t
        out=cv.addWeighted(a,1.-t,b,t,0)
        # Rebuild the moving edge from the native light and dark halves.
        # Outside the clip, the photograph dims continuously.
        slot=np.s_[240:326,left:right+1]
        pos=np.clip(edge+.5-np.arange(left,right+1,dtype='f'),0.,1.)
        dark=a[slot].astype('f')
        dark[:,0]=dark[:,1]
        dark*=1.-.39*t
        white=b[slot].astype('f')
        white[:,-2:]=white[:,[-3]]
        out[slot]=np.uint8(.5+dark+(white-dark)*pos[None,:,None])
        out[253:314,457:558]=labels[min(labels,key=lambda x:abs(x-edge))]
        return self.gallery.preview(self.edit,i,out)

    def night(self,j):
        # Hide the helper label before revealing the night-mode dimmer.
        e=self.edit
        if j<T[341]:
            return cv.addWeighted(e.still(339),1.-ease((j-T[341]+9)/9.),
                                  e.still(298),ease((j-T[341]+9)/9.),0)
        t=ease((j-T[341])/29.)
        src=e.still(298).copy()
        dst=self.gallery.preview(e,376,e.still(376).copy())
        distance=self.native.distance()
        mask=np.clip((t*1310.-distance+8.)/16.,0.,1.).astype('f')
        self.native.composite(src,dst,mask)
        return src

    def confirmation(self, j, i, f):
        g, e = self.gallery,self.edit
        # The first eight captures are hidden by the foreground page.
        # Reveal the scrolling conversation behind a slower native slide.
        if i<616:f=e.still(616).copy()
        g.live_header(e,i,f)
        g.card(e,i,f)
        if i>=616:
            y = e.post_top-423
            if i<624:
                y += (105,84,57,39,24,15,9,3)[i-616]
            box = np.s_[y:y+390,357:747]
            mix = g.glass.amount(i)
            paper = self.paper[box]
            if mix:paper = paper + mix*(g.glass.photo()[box]-paper)
            tick = j-(T[691]-691)
            f[box]=np.uint8(np.clip(self.pose(tick,paper)+.5,0,255))
        if j<T[604]+24:
            return self.native.leave(e,603+15*(j-T[604])/24.,f)
        return f

    def __call__(self, src, geo, j, f):
        i = position(j)
        g, e, native = self.gallery,self.edit,self.native
        if not self.prepared:
            e.src,e.geo,e.crop = src.native,geo,geo.crop
            e.prefetch([0,98,175,213,276,298,316,319,339,376,421,600,616,632,643,681,716])
            native.preview=g.preview
            self.prepared=True
        if j<T[94]:return self.initial(j,f)
        if j<T[140]:return self.picker(j,f)
        if j<T[216]:return self.theme(j)
        if j<T[216]+35:return self.lift(j)
        if j<=T[281]:return native.gallery(e).copy()
        if j<T[281]+26:return native.present(e,281+14*(j-T[281])/26.)
        if j<T[281]+29:return e.still(298).copy()
        if T[341]-9<=j<T[341]+29:return self.night(j)
        if 376<=i<=470:return self.dimmer(i)
        if j<T[604]:return g.preview(e,i,f)
        if j<T[691]:return self.confirmation(j,i,f)
        return g.finish(e,i,f)
