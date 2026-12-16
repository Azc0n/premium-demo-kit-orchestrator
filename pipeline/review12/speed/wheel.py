"""Tabular byte counters from the glyphs in the two device takes."""
import numpy as np
import cv2 as cv

def ease(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3.-2.*t)

def phase(frame, start, end):
    return ease((frame-start)/(end-start))

def align(image, x, y, w, h, scale=1.):
    tf = np.float32([[scale, 0, x+(scale-1)*.5], [0, scale, y+(scale-1)*.5]])
    return cv.warpAffine(image, tf, (w,h), flags=cv.INTER_CUBIC)

class Wheel:
    """Fixed tab stops for digits, narrow point and unit suffix. No font substitutions."""
    def __init__(self, ios, video, get):
        self.ios, self.video = ios, video
        self.cells = {}
        if ios and not video:
            self.cap, self.slot, self.point = 28., 24., 10.
            self.gap, self.slash = 12, 26
            self.tex = dict(GB=56., MB=60.)
            def zipink(c, f, l, r, cy=54):
                self.take(c,get('zip',f),l,r,cy)
            zipink('0',40,23,48)
            zipink('1',176,23,48)
            zipink('2',224,23,48)
            zipink('3',26,23,48,55)
            self.take('4',get('pdf',160),50,75,63)
            zipink('5',224,58,82)
            zipink('6',176,58,82)
            self.take('7',get('pdf',160),75,100,63)
            zipink('8',134,47,72)
            zipink('9',26,58,82,55)
            zipink('.',26,48,58,55)
            zipink('GB',26,92,148,55)
            self.take('MB',get('pdf',160),145,205,63)
            zipink('/',40,87,113)
        elif ios:
            self.cap, self.slot, self.point = 26.5, 22.75, 10.5
            self.gap, self.slash = 11, 26.
            self.tex = dict(GB=55., MB=57.)
            def ink(c, f, l, r, cy=149):
                self.take(c,get('vid',f),l,r,cy)
            for digit, frame in enumerate([319,380,319,328,331,337,343,349,355,361]):
                ink(str(digit),frame,195 if not digit else 171,217 if not digit else 194)
            ink('.',319,241,252)
            ink('GB',380,238,293)
            ink('MB',319,287,344)
            ink('/',380,295,321)
            ink('prefix',326,172,227,106)
            ink('mute',326,265,317,106)
            for digit, frame in [(4,326),(3,400),(2,456)]:
                ink('t'+str(digit),frame,228,252,106)
            self.cells['t1'] = self.cells['1']
        elif video:
            self.cap, self.slot, self.point = 17.75, 13.9, 6.7
            self.gap, self.slash = 7., 15.
            self.tex = dict(GB=33., MB=37.)
            def ink(c,f,l,r,cy=70.5):
                self.take(c,get('vid',f),l,r,cy)
            for digit, frame in enumerate([357,380,324,327,333,339,342,354,357,363]):
                ink(str(digit),frame,127 if not digit else 100,142 if not digit else 114)
            ink('.',327,141,148)
            ink('GB',380,154,187)
            ink('MB',327,168,205)
            ink('/',327,208,223)
            ink('prefix',326,100,132,41)
            for digit, frame in [(4,326),(3,400),(2,456)]:
                ink('t'+str(digit),frame,133,149,41)
            self.cells['t1'] = self.cells['1']
            self.take('mute',get('vid',480),149,180,42)
        else:
            self.cap, self.slot, self.point = 17.,13.1,6.4
            self.gap, self.slash = 6., 14.
            self.tex = dict(GB=32., MB=36.)
            def zipink(c, f, l, r):
                self.take(c,get('zip',f),l,r,46)
            zipink('0',26,64,77)
            zipink('1',134,31,45)
            zipink('2',159,31,45)
            zipink('3',26,31,45)
            self.take('4',get('pdf',150),44,58,59)
            zipink('5',134,51,64)
            zipink('6',144,51,64)
            self.take('7',get('pdf',150),58,71,59)
            zipink('8',139,64,77)
            zipink('9',26,51,64)
            zipink('.',26,45,51)
            zipink('GB',26,82,114)
            zipink('MB',38,82,118)
            zipink('/',38,120,134)
            zipink('ZIP',26,118,155)
            self.take('PDF',get('pdf',150),135,180,59)
            self.tex.update(ZIP=37., PDF=45.)

    def take(self, key, img, l, r, cy):
        hh = round(self.cap*.89)
        y = int(cy)-hh
        if key == 'prefix' or key == 'mute' or key.startswith('t'):
            hh = round(self.cap*.72)
            y = int(cy)-hh
        vals = img[y:y+2*hh,l:r,1].astype('f')
        if self.video:
            lo = 31.5 if self.ios else 4.
            a = (vals-lo)/(252.-lo)
        else:
            bg = 252. if self.ios else 255.
            a = (bg-vals)/(102. if self.ios else 96.)
        a = np.clip(a,0.,1.)
        a *= ease((a-.024)/.06)
        self.cells[key] = (a, cy-y)

    def place(self, layer, glyph, cx, cy, scale, strength=1., clip=None):
        if strength < .0001: return
        mask, mid = self.cells[glyph]
        h,w = layer.shape
        x, y = cx - .5*mask.shape[1]*scale, cy - mid*scale
        l = max(0,int(x)-3)
        r = min(w,int(x+mask.shape[1]*scale)+4)
        t = max(0,int(y)-3)
        b = min(h,int(y+mask.shape[0]*scale)+4)
        if b<=t or r<=l:return
        a = align(mask, x-l, y-t, r-l, b-t, scale)*strength
        if clip is not None:a*=clip[t:b,None]
        np.maximum(layer[t:b,l:r], a, out=layer[t:b,l:r])

    def label(self, amount, unit, total='', ext=''):
        # Each digit keeps its own slot. The point and unit are keyed
        # independently so a carry cannot make the whole line pulse.
        result={}
        x=0
        def put(name,g,advance):
            nonlocal x
            result[name]=(g, x+advance*.5)
            x+=advance
        def size(s, u, prefix):
            nonlocal x
            for j, c in enumerate(s):
                put(prefix+str(j),c,self.point if c=='.' else self.slot)
            x+=self.gap
            put(prefix+'unit',u,self.tex[u])
        size(amount,unit,'v')
        if total:
            x+=self.gap*.42
            put('slash','/',self.slash)
            x+=self.gap*.42
            size(*total.split(),'s')
        if ext:
            x+=self.gap
            put('ext',ext,self.tex[ext])
        return result,x

    def paint(self, layer, x, cy, scale, before, after, t, opacity=1.):
        a,wa=before
        b,wb=after
        # Both old and new numeric rows roll behind a feathered aperture.
        # An outgoing digit never crosses the next row of text.
        cap=scale*self.cap
        dist=np.abs(np.arange(layer.shape[0],dtype='f')+.5-cy)
        gate=ease((.87*cap-dist)/(.32*cap))
        entrance='slash' not in a and 'slash' in b
        exit='slash' in a and 'slash' not in b
        reflow=abs(wa-wb)>.03 and not (entrance or exit)
        shift=phase(t,0.,1.)
        if reflow:
            # The fixed total makes room for an extra digit, or waits
            # until an outgoing digit has cleared before sliding left.
            shift=phase(t,0.,.64) if wa<wb else phase(t,.36,1.)
        for cell in sorted(a.keys()|b.keys()):
            old, new=a.get(cell),b.get(cell)
            body=cell.startswith('v') and cell!='vunit'
            # A brief trail across changing digits keeps a carry readable.
            delay=(.052*int(cell[1:])) if body and not reflow else 0.
            p=phase(t,delay,.83+delay) if delay<=.17 else phase(t,delay,1.)
            if reflow or entrance or exit:
                p=phase(t,0.,1.)
            if exit and cell not in b and 'ext' not in b and 'v3' in b:
                p=phase(t,0.,.83)
            aligned=old and new and abs(old[1]-new[1])<.01
            can_slide=(reflow and not body) or exit
            if old and new and old[0]==new[0] and (aligned or can_slide):
                centre=old[1]+(new[1]-old[1])*shift
                self.place(layer,old[0],x+scale*centre,cy,scale,opacity)
                continue
            for key,u in [(old,p),(new,p-1)]:
                if key is None:continue
                g,cx=key
                strength=1.-abs(u)**2.04
                travel=1.16
                self.place(layer,g,x+scale*cx,cy-u*travel*cap,scale,opacity*strength,gate)
        return scale*(wa+(wb-wa)*phase(t,0.,1.))
