"""Identify paired XML delimiters on the captured Persian Android placeholder.

The native field moves with the IME, the chat and the sheet. Use one exposed
frame of the same localized movie to follow its hinted text. Preserve the
original glyphs, field colour, alpha transitions and the video clock.
"""
import cv2 as cv
import numpy as np

# Zero-based native hold, first quotation mark x and y.
HOLDS = {
    'ai_compose': (990,113,1095), 'animated_emoji': (15,113,528),
    'business_bots': (255,113,1095), 'business_intro': (405,113,1095),
    'business_links': (435,113,1095), 'effects': (615,113,826),
    'emoji_status': (795,113,1095), 'greeting_message': (195,113,1095),
    'more_upload': (285,113,1048), 'peer_colors': (405,79,1095),
    'pm_noforwards': (600,113,1095), 'quick_replies': (480,113,1095),
    'todo': (270,113,1095), 'translations': (255,512,1095),
    'voice_to_text': (600,113,1095), 'wallpapers': (75,113,1095)
}


PRECISION_SCENES = frozenset(('pm_noforwards', 'effects', 'emoji_status', 'business_links'))


def needed(lang,platform,key):
    return lang=='fa' and platform=='Android' and key in HOLDS


# The slide can carry the word off screen one or two frames before the
# field. Search only the visible fragment and require a matching mark.
SLIDES = {
    'translations': {248:(767,1146),249:(745,1130),250:(725,1116),520:(732,1095),521:(773,1095)},
    'business_links': {508:(702,1095),509:(731,1095),510:(755,1095),511:(776,1095)},
    'business_bots': {108:(730,1095),431:(707,1095),432:(758,1095)},
    'emoji_status': {770:(747,1095),771:(712,1095)},
    'peer_colors': {393:(-70,1095),394:(-63,1095),395:(-51,1095),
                    396:(-36,1095),397:(-17,1095),398:(1,1095)}
}


class Placeholder:
    def __init__(self,src,key):
        i,x,y=HOLDS[key]
        video=cv.VideoCapture(str(src),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        try:
            video.set(cv.CAP_PROP_POS_FRAMES,i)
            ok,frame=video.read()
            if not ok:
                raise ValueError(('Missing Android placeholder sample',src,i))
        finally:
            video.release()
        self.prepare(cv.cvtColor(frame,cv.COLOR_BGR2GRAY),x,y)
        self.scene=key

    def prepare(self,image,x,y):
        self.mark=image[y-2:y+10,x-2:x+9].copy()
        # Particles can occlude the trailing edge of a hint. Track the
        # leading marker and the word, then verify the other mark separately.
        self.template=image[y-4:y+41,x-5:x+58].copy()
        self.small=cv.resize(self.template,(21,15),interpolation=cv.INTER_AREA)
        self.last=(x,y)
        self.scene=None
        self.count=0

    def locate(self,im):
        x,y=self.last
        if 10<x<690 and 10<y<1120:
            match=cv.matchTemplate(im[y-9:y+46,x-10:x+63],self.template,cv.TM_CCOEFF_NORMED)
            _,r,_,(u,v)=cv.minMaxLoc(match)
            if r>.6:
                return x+u-5,y+v-5
        # Search the whole scene when the field moves or a new chat enters.
        small=cv.resize(im,(260,390),interpolation=cv.INTER_AREA)
        match=cv.matchTemplate(small,self.small,cv.TM_CCOEFF_NORMED)
        _,r,_,(u,v)=cv.minMaxLoc(match)
        if r<.45:
            return None
        x,y=3*u,3*v
        a,b=max(0,x-3),max(0,y-3)
        match=cv.matchTemplate(im[b:y+48,a:x+66],self.template,cv.TM_CCOEFF_NORMED)
        _,r,_,(u,v)=cv.minMaxLoc(match)
        if r>.48:
            return a+u+5,b+v+4
        return None

    def apply(self,data,index):
        yplane=np.frombuffer(data,dtype=np.uint8,count=780*1170).reshape(1170,780)
        # In the scaled chat preview the marks move with the zoom. Use
        # the native reference at the smaller scale and require both marks.
        if self.scene=='pm_noforwards' and 636<=index<=756 and self.preview(yplane):
            self.count+=1
            return
        if self.scene=='effects' and index in (607,608):
            # The other mark is behind the message. Preserve its artwork.
            self.edge_mark(yplane,111 if index==607 else 112,752 if index==607 else 771)
            return
        if self.scene=='emoji_status' and index==887:
            for x in (113,183):
                self.edge_mark(yplane,x,1098)
            return
        if self.scene=='business_links' and index==428:
            self.panel_edge(yplane)
            return
        edge=SLIDES.get(self.scene,{}).get(index)
        if edge is not None:
            for x in (edge[0],edge[0]+70):
                self.edge_mark(yplane,x,edge[1])
            return
        # At rest the composer has a fixed baseline. Stickers moving
        # in front of it can conceal the word or just one of the marks.
        if (self.scene=='effects' and 655<=index<=1060) or (
                self.scene=='wallpapers' and 726<=index<=1030):
            y=831 if self.scene=='effects' else 1095
            if self.occluded(yplane,y):
                self.last=(113,y)
                self.count+=1
                return
        hit=self.locate(yplane)
        if hit is None:
            # When the animation crosses the word, the first few pixels
            # still follow the keyboard and the two marks stay aligned.
            x,y=self.last
            l,t=max(0,x-16),max(0,y-78)
            crop=yplane[t:y+90,l:x+35]
            r=cv.matchTemplate(crop,self.template[:16,:21],cv.TM_CCOEFF_NORMED)
            _,score,_,(u,v)=cv.minMaxLoc(r)
            if score>=.6:
                hit=l+u+5,t+v+4
            else:
                # While the keyboard is moving a marker can straddle the
                # top of the field. Check the unoccluded middle of the word.
                crop=yplane[t:y+110,l:x+86]
                r=cv.matchTemplate(crop,self.template[10:43,16:54],cv.TM_CCOEFF_NORMED)
                _,score,_,(u,v)=cv.minMaxLoc(r)
                if score<.75:
                    return
                hit=l+u-11,t+v-6
        x,y=hit
        # Both markers must share a baseline, width and contrast. Never
        # erase a word, an unrelated number or the edge of a moving panel.
        boxes=[]
        for d in (0,70):
            x0,y0=x+d-(9 if d else 5),y-5
            if y0<0 or x0<0 or y+16>1170 or x+d+14>780:
                return
            # During dismissal a scaled field can shift either quote by up
            # to three pixels relative to the baseline of the word.
            area=yplane[y0:y+13,x0:x+d+(16 if d else 12)]
            match=cv.matchTemplate(area,self.mark,cv.TM_CCOEFF_NORMED)
            _,confidence,_,(u,v)=cv.minMaxLoc(match)
            if confidence<.54:
                return
            left,top=x0+u+2,y0+v+2
            box=yplane[top-4:top+14,left-3:left+10]
            if box.shape!=(18,13):
                return
            edge=box[5:11,[0,1,-2,-1]].mean()
            low=box[5:11,3:10].mean(axis=0)
            if min(edge-low[:3].min(),edge-low[4:].min())<3.5:
                return
            boxes.append(box)
        self.last=hit
        self.count+=1
        # The delimiters are neutral grey. Only their luma is affected.
        ramp=np.arange(1,12,dtype=np.float32)[None,:]/12.
        for box in boxes:
            box[2:-2,1:-1]=np.rint(box[2:-2,:1]*(1.-ramp)+box[2:-2,-1:]*ramp)

    def preview(self,plane):
        # The export is 780x1170. Preview zoom is 75–86%, so the 70px
        # separation contracts to 52–60px. Keep the two marks on one row.
        region=plane[973:1063,134:261]
        hits=[]
        for dims in ((8,9),(9,10)):
            ref=cv.resize(self.mark,dims,interpolation=cv.INTER_AREA)
            score=cv.matchTemplate(region,ref,cv.TM_CCOEFF_NORMED)
            _,first,_,(x,y)=cv.minMaxLoc(score)
            if first<.75:
                continue
            score[:,max(0,x-47):x+48]=0
            _,second,_,(u,v)=cv.minMaxLoc(score)
            if second>.67 and abs(y-v)<=1 and 48<=abs(x-u)<=63:
                hits.append((first+second,((x,y),(u,v))))
        if not hits:
            return False
        boxes=[]
        for x,y in max(hits)[1]:
            box=region[y-1:y+11,x-1:x+10]
            if box.shape!=(12,11):
                return False
            # Reject a digit, divider, or a partial unrelated stroke.
            profile=box[3:8].mean(axis=0)
            edge=profile[[0,-1]].mean()
            if edge-max(profile[2:5].min(),profile[6:9].min())<6:
                return False
            boxes.append(box)
        for box in boxes:
            box[1:-1,1:-1]=np.uint8(np.median(box[[0,-1],:]))
        return True

    @staticmethod
    def panel_edge(plane):
        # The sheet reveals just the bottom of the two strokes. Recover
        # each scanline from its own background to preserve the shadow.
        for x,top in ((113,1072),(183,1073)):
            cut=plane[top:1076,x-2:x+9]
            profile=cut.astype('f')
            low=profile[:,[3,7]]
            edges=profile[:,[0,-1]]
            if np.min(np.max(edges-low,axis=0))<8:
                continue
            ramp=np.arange(1,10,dtype='f')[None,:]/10.
            cut[:,1:-1]=np.rint(edges[:,:1]*(1-ramp)+edges[:,-1:]*ramp)

    def edge_mark(self,plane,x,y):
        if x< -6 or x>=780:
            return
        candidates=[]
        for u in range(x-2,x+3):
            a,b=max(0,u-2),min(780,u+9)
            if b-a<5:
                continue
            ref=self.mark[:,a-u+2:b-u+2]
            r=cv.matchTemplate(plane[y-4:y+12,a:b],ref,cv.TM_CCOEFF_NORMED)
            _,score,_,(_,v)=cv.minMaxLoc(r)
            candidates.append((score,u,y-2+v))
        if not candidates:
            return
        score,u,v=max(candidates)
        if score<.67:
            return
        left,right=max(0,u-2),min(780,u+9)
        patch=plane[v-2:v+10,left:right]
        if u-2<0:
            patch[:]=patch[:, -1:]
        elif u+9>780:
            patch[:]=patch[:, :1]
        else:
            ramp=np.arange(1,10,dtype='f')[None,:]/10.
            patch[:,1:-1]=np.rint(patch[:,:1]*(1.-ramp)+patch[:,-1:]*ramp)

    def occluded(self,plane,y):
        boxes=[plane[y-2:y+10,x-2:x+9] for x in (113,183)]
        marks=[]
        for box in boxes:
            # Measure each vertical stroke separately. Only the strokes
            # sharing the native glyph's light/dark profile may be lifted.
            for band in (slice(0,6),slice(5,11)):
                part=box[:,band]
                score=cv.matchTemplate(part,self.mark[:,band],cv.TM_CCOEFF_NORMED)[0,0]
                edge=part[2:10,[0,-1]].max(axis=1).astype('f')
                ink=part[2:10,1:5].min(axis=1).astype('f')
                if score>.72 and np.median(edge-ink)>14:
                    marks.append(score)
        if not marks or max(marks)<.88:
            return False
        for box in boxes:
            # The middle gap of the two strokes contains a bright compression
            # halo. Use the surrounding field, without the gap, for flat fills.
            context=box[[0,-1],:]
            if np.ptp(context)<17 and np.ptp(box[:,[0,-1]])<17:
                box[1:-1,1:-1]=np.uint8(np.median(context))
                continue
            # Interpolate across the two short, narrow strokes separately.
            # Keep the moving artwork between the strokes and both margins.
            for start in (0,5):
                part=box[:,start:start+6]
                a,b=part[:,:1].astype('f'),part[:,-1:].astype('f')
                ramp=np.arange(1,5,dtype='f')[None,:]/5.
                dest=np.rint(a*(1.-ramp)+b*ramp)
                original=part[:,1:5]
                corr=cv.matchTemplate(part,self.mark[:,start:start+6],cv.TM_CCOEFF_NORMED)[0,0]
                if corr>.88:
                    ink=dest>original
                else:
                    ink=(original>107)&(np.maximum(a,b)>192)&(dest>original)
                np.copyto(original,dest.astype('u1'),where=ink)
        return True
