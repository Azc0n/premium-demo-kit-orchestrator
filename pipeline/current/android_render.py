"""Replay a selected Android capture for Review 6.

Keep ANDROID.json beside this module. Run with the same ffmpeg, x264, OpenCV,
NumPy and Pillow versions for byte-identical output. Pass the prepared project
root, feature key, normalized MOV and a fresh path to the resulting MP4.
"""
import os, sys, json
from pathlib import Path
import numpy as np, cv2 as cv
from functools import lru_cache
cv.setNumThreads(1)

def gifts(e,i,f):
    """Android a6gift 780x1170. Keep the native carousel, particles and tap times."""
    h,w=f.shape[:2]
    def ease(t):
        t=max(0.,min(1.,t))
        return t*t*(3.-2.*t)
    def lead(t):
        return 1.-(1.-t)**3*(1.+3.*t)
    def shift(a,x=0.,y=0.):
        return cv.warpAffine(a,np.float32([[1,0,x],[0,1,y]]),
                             (a.shape[1],a.shape[0]),borderMode=cv.BORDER_REPLICATE)
    def mix(a,b,t):
        return cv.addWeighted(a,1.-t,b,t,0.)
    def paper(a,t):
        return cv.addWeighted(a,t,a,0.,255.*(1.-t))

    if 165<=i<190:
        # Measured top edge in the recording. Move the native sheet as a unit.
        top=(1111,920,734,617,506,433,357,307,272,244,223,208,198,188,
             183,179,175,174,172,171,171,171,170,170,170)[i-165]
        p=lead((i-164)/26.)
        edge=max(top,h-(h-170)*p)
        out=shift(f,y=edge-top)
        y=int(edge)
        out[:y]=cv.convertScaleAbs(e.still(163)[:y],alpha=1-.20*p)
        return out


    def reset_button(out,old,new,t):
        # Sample each real blue button including its pressed state.
        region=np.s_[1054:1147,80:700]
        def clean(img):
            return cv.resize(img[1054:1147, [159,619]], (620,93))
        p=ease((t+1.)/2.)
        out[1054:]=mix(old[1054:],new[1054:],p)
        if i<300:
            out[1048:1054]=mix(old[1048:1054],new[1048:1054],p)
        blank=mix(clean(old),clean(new),p)
        text=mix(blank,old[region] if t<=0 else new[region],ease(abs(t)))
        out[region]=text

    if 201<=i<216:
        # Align both sheets before the dissolve. Only one title and
        # description can be visible at a time, even at half opacity.
        a=e.still(200)
        b=e.still(216)
        p=ease((i-200)/16.)
        y=round(170-136*p)
        old=a.copy()
        new=b.copy()
        # The clock stays fixed while the edge moves underneath it.
        new[35:67,32:145]=new[67:68,32:145]
        new[35:64,658:738]=new[64:65,658:738]
        old[490:1048]=paper(a[490:1048],ease((207-i)/7.))
        old[1048:]=255
        new[387:535]=mix(cv.morphologyEx(new[387:535],cv.MORPH_OPEN,
                             np.ones((11,11),np.uint8)),new[387:535],ease((i-207)/8.))
        new[580:1048]=paper(new[580:1048],ease((i-207)/9.))
        out=a.copy()
        one=shift(old,y=y-170)
        two=shift(new,y=y-34)
        if i>207:
            # Do not let the final line of the moving panel touch the button.
            dy=.2*(y-34)
            two[613:1048]=shift(new,y=dy)[613:1048]
        out[y:1048]=mix(one[y:1048],two[y:1048],p)
        if y<68:
            glyphs=cv.subtract(np.full_like(a[:68],194),a[:68])
            out[y:68]=cv.subtract(out[y:68],glyphs[y:68])
        reset_button(out,a,b,(i-206)/6.)
        return out

    if 238<=i<254:
        # Native moving carousel with separate fades for its two captions.
        out=f.copy()
        a=e.still(237)
        b=e.still(254)
        if i<=244:
            out[585:1048]=paper(a[585:1048],ease((244-i)/7.))
        else:
            body=f if i>=248 else e.still(248)
            out[585:1048]=paper(body[585:1048],ease((i-244)/9.))
        if 241<=i<252:
            r=np.s_[400:556,70:708]
            old=i<244
            title=a[r] if old else b[r]
            kernel=np.ones((13,13),np.uint8)
            clean=cv.morphologyEx(f[r],cv.MORPH_OPEN,kernel)
            bg=cv.morphologyEx(title,cv.MORPH_OPEN,kernel).astype('f')
            matte=((title.astype('f')-bg)/np.maximum(255.-bg,1.)).mean(2)
            matte=np.minimum(1.,np.maximum(0.,(matte-.06)/.94))
            p=ease((244-i)/4.) if old else ease((i-244)/8.)
            text=np.rint(clean+(255.-clean)*matte[...,None]*p).astype('u1')
            out[r]=mix(text,f[r],ease((i-248)/4.))
        reset_button(out,a,b,(i-243)/6.)
        return out

    if 406<=i<=417 or 450<=i<=464:
        # Stage the toast above the action without cutting the final text line.
        incoming=i<420
        p=ease((i-405)/13.) if incoming else ease((465-i)/16.)
        src=(e.still(411) if i<411 else f) if incoming else e.still(450)
        out=f.copy()
        r=np.s_[886:1054,:]
        bg=e.still(408)[r]
        y,x=np.ogrid[886:1054,:w]
        dy=15*(1-p)-2.5*np.sin(np.pi*p)
        rad=30.
        dx=np.maximum(abs(x-389.5)-(347-rad),0.)
        dh=np.maximum(abs(y-971.5-dy)-(66-rad),0.)
        mask=(p*np.clip(rad+1.-np.hypot(dx,dh),0.,1.)).astype(np.float32)[...,None]
        # Delay the white text until the dark toast hides the line underneath.
        box=src[r].copy()
        label=np.s_[29:142,141:703]
        clear=cv.morphologyEx(box[label],cv.MORPH_OPEN,np.ones((15,15),np.uint8))
        box[label]=mix(clear,box[label],ease((p-.43)/.49))
        box=shift(box,y=dy)
        out[r]=np.rint(bg+(box.astype(np.float32)-bg)*mask).astype(np.uint8)
        if incoming and 410<=i<418:
            reset_button(out,e.still(408),e.still(422),(i-414)/4.)
        if not incoming:
            # Preserve the particles that arrive over the dismissing toast.
            m=np.ptp(f[886:968],axis=2)>120
            out[886:968][m]=f[886:968][m]
        return out

    if 468<=i<503:
        # One descending sheet reveals Appearance. The stock transition
        # briefly remounts the old profile while opening the new page.
        p=ease((i-467)/36.)
        old=f if i<480 else e.still(479)
        new=e.still(503)
        top=85
        y=top+(h-top)*p
        out=shift(old,y=y-top)
        j=int(y)
        bg=shift(new,y=19*(1.-p))
        bg[:top]=new[:top]
        light=1.-(1.-p)*.14-.08*np.exp((np.arange(j,dtype=np.float32)-j)/23.)
        out[:j]=np.rint(bg[:j]*light[:,None,None]).astype(np.uint8)
        out[:top]=mix(old[:top],out[:top],ease((i-467)/6.))
        return out

    if 544<=i<561:
        # Color follows the selected gift over 300 ms.
        out=f.copy()
        new=e.still(546) if i<546 else f
        out[:547]=mix(e.still(543)[:547],new[:547],lead((i-543)/18.))
        return out

    if i>632:
        # Fractional-pixel parallax keeps the last few frames moving uniformly.
        if i>=683:
            return e.still(0).copy()
        p=lead((i-632)/51.)
        dx=w*p
        j=int(dx)
        old=e.still(632)
        out=shift(old,x=dx)
        bg=shift(e.still(0),x=-.18*w*(1.-p))
        light=1.-(1.-p)*.16-.10*np.exp((np.arange(j,dtype=np.float32)-dx)/22.)
        out[:,:j]=np.rint(bg[:,:j]*light[None,:,None]).astype(np.uint8)
        # Use the captured header colors under fixed white system glyphs.
        out[0:73,:j]=out[73:74,:j]
        out[0:73,j:]=out[73:74,j:]
        bar=old[:73].astype('f')
        glyphs=np.clip(((bar-old[73:74])/np.maximum(255.-old[73:74],1.)).mean(2),0.,1.)
        out[:73]=np.rint(out[:73]+(255.-out[:73])*glyphs[:,:,None]).astype('u1')
        return out
    return f

def hours(edit,i,frame):
    """V4 timing, keeping the street on one line and masking days under the pin."""
    closed = edit.still(0)
    if i <= 31 or i >= 178:
        return closed.copy()
    opening = (0,42,104,172,233,281,320,348,367,378,386,392,396,399,401,402)
    closing = (402,399,388,370,346,319,288,253,215,178,146,119,96,77,61,48,37,28,20,14,9,5,2,1,0)
    drop = opening[min(len(opening)-1,i-31)] if i<=153 else closing[i-153]
    spread = edit.still(92)
    w = frame.shape[1]
    s = w/402.
    cut = round(299*s)
    y = cut + round(drop*207*s/402.)
    out = spread.copy()
    out[y:] = closed[cut:cut+len(out)-y]
    if drop < 402:
        x0,x1,y0,y1 = [round(v*s) for v in (363,381,269,287)]
        patch = closed[y0:y1,x0:x1]
        m = cv.getRotationMatrix2D(((x1-x0-1)*.5,(y1-y0-1)*.5),180*drop/402.,1.)
        out[y0:y1,x0:x1] = cv.warpAffine(patch,m,(x1-x0,y1-y0),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        band = min(round(4*s), y-cut)
        if band:
            roi = out[y-band:y,round(22*s):round(380*s)]
            fade = np.linspace(0.,1.,band,dtype='f')[:,None,None]
            roi[:] = np.uint8(.5+roi+(255.-roi)*fade)
    return out


class Edit:

    """The input is the original 780 × 1170 crop. Apply edits before touch rings."""

    def __init__(self, key, src, geo, proj):
        self.key = key
        self.src = src
        self.geo = geo
        post = Path(proj) / 'pipeline/review5-android/post'
        sys.path.insert(0, str(post))
        self.fix = lambda e, i, f: f
        if key in ('greeting_message', 'away_message'):
            import reply6
            self.short_time_adjustment = 28
            self.fix = reply6.fix
        if key == 'business_hours':
            self.fix = hours
        if key == 'business_location':
            import bakery6
            self.fix = bakery6.fix
        if key == 'saved_tags':
            import saved6
            self.fix = saved6.fix
        if key == 'peer_colors':
            # Retain the original displacement curves at the new tap frames.
            tool = (post / 'peer6.py').read_text().replace('i-390', 'i-378').replace('i-211', 'i-207').replace('209<=i', '208<=i')
            ns = {}
            exec(tool, ns)
            self.fix = ns['fix']

    @lru_cache(maxsize=16)
    def still(self, i):
        frame = self.src.frame(self.geo.crop, i)
        return self.correct_count(i, frame)

    @lru_cache(maxsize=1)
    def numeral(self):
        sample = self.src.frame(self.geo.crop, 375)[229:251, 335:352].astype('f')
        return np.clip((248.0 - sample.mean(2)) / 124.0, 0.0, 1.0)[:, :, None]

    def correct_count(self, i, f):
        if self.key != 'saved_tags' or not 274 <= i <= 565:
            return f
        strip = f[216:271].astype('int16')
        mask = np.uint8((strip[:, :, 1] - strip[:, :, 0] > 32) & (strip[:, :, 1] - strip[:, :, 2] > 32))
        (_, _, stats, _) = cv.connectedComponentsWithStats(mask)
        hits = [x for x in stats if 32 <= x[2] <= 42 and x[4] > 830]
        if len(hits) != 1:
            return f
        (x, y, w, h, _) = hits[0]
        center = round(x + (19.5 + 45.0) * min(1.0, w / 39.4))
        ycenter = 240 if i >= 279 else 238
        f = f.copy()
        roi = f[ycenter - 11:ycenter + 11, center - 8:center + 9]
        ink = roi[3:5, 5:11].astype('f').mean((0, 1))
        bg = np.linspace(roi[:, :1].mean(1), roi[:, -1:].mean(1), 17, axis=1)
        roi[:] = np.uint8(0.5 + bg + (ink - bg) * self.numeral())
        return f

    def __call__(self, i, f):
        f = self.correct_count(i, f)
        if self.key == 'gifts':
            return gifts(self, i, f)
        if self.key == 'animated_userpics' and 243 <= i <= 446:
            # The camera asset itself alternates nearly identical frames and
            # strong exposures. Average the actual device samples symmetrically
            # over the video area. Do not alter controls or the page transition.
            w = .21 * min(1.,(i-242)/8.,(447-i)/3.)
            area = np.s_[119:641, :]
            if i==243:
                self.video = self.src.frames(self.geo.crop,242,206)
                self.before, self.center = next(self.video), next(self.video)
            after = next(self.video)
            pair = cv.addWeighted(self.before[area],.5,after[area],.5,0.)
            self.before, self.center = self.center, after
            if i==446:
                self.video.close()
            f = f.copy()
            f[area] = cv.addWeighted(f[area],1.-2*w,pair,2*w,0.)
        if self.key == 'animated_userpics' and 152 <= i <= 159:
            f = f.copy()
            roi = np.s_[109:201, 103:198]
            q = (i - 151.0) / 9.0
            w = q * q * (3.0 - 2.0 * q)
            a = f if i < 156 else self.still(155)
            b = self.still(156) if i < 156 else f
            f[roi] = cv.addWeighted(a[roi], 1.0 - w, b[roi], w, 0.0)
        if self.key == 'infinite_reactions' and 113 <= i <= 131:
            from popups6 import _pop, ease
            t = i - 112
            still = self.still(112)
            card = self.still(137)
            out = cv.convertScaleAbs(still, alpha=1.0 - 0.174 * ease(t / 10.0))
            u = min(t / 16.0, 1.0)
            p = 1.0 + (u - 1.0) ** 2 * (2.1 * (u - 1.0) + 1.1)
            _pop(out, card, (58, 188, 259, 476, 13), (171, 192), 0.69 + 0.31 * p, ease(t / 4.5))
            _pop(out, card, (18, 130, 322, 179, 25), (169, 156), 0.55 + 0.45 * p, ease(t / 4.5))
            old = float(still[970:1020, 745:775].mean())
            new = float(f[970:1020, 745:775].mean())
            ratio = old / max(new, 1.0) * (1.0 - 0.174 * ease(t / 10.0))
            w = np.clip((np.arange(961, 1170) - 961) / 46.0, 0.0, 1.0)[:, None, None]
            cut = out[961:]
            under = f[961:].astype('f') * ratio
            cut[:] = np.uint8(0.5 + np.clip(cut + (under - cut) * w, 0.0, 255.0))
            a = ease((t - 10) / 9.0)
            return cv.addWeighted(out, 1.0 - a, f, a, 0.0)
        if self.key == 'voice_to_text':
            if 441 <= i <= 449:
                return self.still(i + 1).copy()
        if self.key == 'emoji_status':

            def smooth(a):
                return a * a * (3 - 2 * a)
            # Neutralize an instantaneous Android dimmer without retiming the picker.
            for a in (53, 220):
                if a < i < a + 14:
                    t = smooth((i - a) / 14.0)
                    return cv.addWeighted(self.still(a), 1.0 - t, f, t, 0.0)
            if 105 < i < 117:
                t = smooth((i - 105) / 12.0)
                return cv.addWeighted(self.still(105), 1.0 - t, self.still(max(108, i)), t, 0.0)
            # The picker paused at this slot while the first emoji started to move.
            if i == 257:
                return cv.addWeighted(self.still(256), 0.5, self.still(258), 0.5, 0.0)
        night = self.key == 'away_message'
        rel = i - (27 if night else 30)
        if self.key in ('greeting_message', 'away_message') and 0 <= rel < 9:
            # Fade the captured hint out first. Reveal clean glyphs at their native times.
            full = self.still(36 if night else 39)
            f = f.copy()
            patch = f[1084:1136, 104:263]
            empty = full[1084:1136, 205:264].mean(1, keepdims=True)
            if rel < 4:
                a = (rel + 1) / 5.0
                patch[:] = np.uint8(0.5 + patch + (empty - patch) * a * a * (3.0 - 2.0 * a))
            else:
                cut = ([134, 154, 154, 175, 175] if night else [134, 134, 154, 175, 175])[rel - 4]
                patch[:] = np.uint8(0.5 + empty)
                f[1084:1136, 104:cut] = full[1084:1136, 104:cut]
        if self.key == 'peer_colors' and 31 <= i <= 44:
            # Keep the moving avatar. Remove only its stationary duplicate beneath it.
            centers = [(53, 892), (54, 890), (54, 888), (55, 884), (56, 880), (57, 872), (58, 866), (60, 855), (61, 845), (63, 836), (65, 822), (67, 809), (70, 794), (72, 785)]
            edge = [122, 122, 122, 122, 122, 122, 122, 122, 122, 82, 52, 31, 15, 8]
            (x, y) = centers[i - 31]
            (yy, xx) = np.ogrid[839:940, :103]
            r = 40.9 + (892 - y) * 0.0245
            still = np.clip((48.0 - np.hypot(xx - 52.3, yy - 891.9)) / 3.5, 0.0, 1.0)
            live = np.clip((np.hypot(xx - x, yy - y) - r + 0.7) / 1.5, 0.0, 1.0)
            keep = np.clip((edge[i - 31] - xx) / 3.0, 0.0, 1.0)
            mask = (still * live * keep)[:, :, None]
            f = f.copy()
            bg = cv.GaussianBlur(f[839:940, :8], (5, 5), 2.0).mean(axis=1, keepdims=True)
            region = f[839:940, :103]
            region[:] = np.uint8(0.5 + region + (bg.astype('f') - region) * mask)
        return self.fix(self, i, f)

def render(root, key, source, target):
    """Recreate one approved Android edit from the exact normalized capture."""
    import hashlib
    import subprocess
    import tempfile
    (root, source, target) = [Path(p).resolve() for p in (root, source, target)]
    android = root / 'pipeline/review5-android'
    config = json.loads(Path(__file__).with_name('ANDROID.json').read_text())
    rows = [r for r in config if r['key'] == key and r['final']]
    if len(rows) != 1:
        raise SystemExit(f'No unique approved take for {key}')
    row = rows[0]

    def digest(path):
        h = hashlib.sha256()
        with path.open('rb') as handle:
            for chunk in iter(lambda : handle.read(1024 * 1024), b''):
                h.update(chunk)
        return h.hexdigest()
    expected = row['render']['sha256']
    if digest(source) != row['sourceSha256']:
        raise SystemExit(f"Expected {row['batch']} normalized capture {row['sourceSha256']}")
    if target.exists():
        if digest(target) == expected:
            return expected
        raise FileExistsError(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PATH=str(root / 'pipeline/bin') + os.pathsep + os.environ['PATH'], R6KEY=key, R6PROJ=str(root), PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        temp = Path(temp)
        txt = (android / 'finish.py').read_text()
        # Patch a temporary copy only. The original postprocessor remains untouched.
        hook = '    def finished(i: int, frame: np.ndarray) -> np.ndarray:\n'
        if hook not in txt:
            raise SystemExit('Unexpected finish.py version')
        txt = txt.replace(hook, '    import android_edit\n    edit=android_edit.Edit(os.environ["R6KEY"],src,geo,os.environ["R6PROJ"])\n' + hook + '        frame = edit(i,frame)\n', 1)
        txt = txt.replace('status_fix = os.path.basename(args.out) == "emoji_status.mp4"', 'status_fix = False')
        engine = temp / 'engine.py'
        engine.write_text(txt)
        (temp / 'android_edit.py').write_text(Path(__file__).read_text())
        taps = temp / 'taps.json'
        taps.write_text(json.dumps(dict(screen_width_pt=402, screen_height_pt=874, density=3, timeScale=row['captureScale'], feature=key, taps=row['taps'])))
        video = temp / (key + '.mp4')
        extra = []
        if key == 'peer_colors':
            extra = ['--dissolve-to-start', '7']
        if key == 'animated_emoji':
            extra = ['--dissolve-to-start', '3']

        def run(*args):
            subprocess.run([sys.executable, engine, *args], env=env, check=True)
        run('finish', '--in', source, '--out', video, '--region', 'top', '--taps', taps, '--frames', str(row['sourceFrames']), '--preset', 'fast', '--crf', '12', '--seam', 'force', '--allow-seam', *extra)
        status = [] if key in ('animated_emoji',) else ['--status-bar', 'android']
        run('verify', '--in', video, '--taps', taps, '--loop', *status)
        observed = digest(video)
        if expected != observed:
            print(f'Output hash differs from {expected}. Check ffmpeg, x264 and OpenCV versions.', file=sys.stderr)
        video.replace(target)
        return observed
if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=render.__doc__)
    parser.add_argument('project', help='Prepared project with pipeline/review5-android')
    parser.add_argument('scene')
    parser.add_argument('source', help='Normalized scene.android.en.cut.mov')
    parser.add_argument('output', help='New MP4 path')
    args = parser.parse_args()
    print(render(args.project, args.scene, args.source, args.output))
