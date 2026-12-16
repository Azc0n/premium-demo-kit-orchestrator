"""Keep system chrome on the appropriate recorded surface throughout navigation."""
from common import *

class Avatar:
    icons=((180,305),(820,905),(907,989),(990,1090))
    # Measured profile edge at y=348. The end of the sheet is nearly at rest.
    edges=[8,164,338,474,608,730,832,908,968,1012,1048,1082,1112,1130,1144,1156]
    def __init__(self,path):
        self.path=path
        self.exit=None
        self.glyphs=[]
    def prepare(self,still):
        # Use the same opaque status glyphs from the fully visible list.
        flat=still(0)
        for lo,hi in self.icons:
            patch=flat[69:126,lo:hi].astype('f')
            tint=np.maximum(patch[:5].mean(0),patch[-5:].mean(0))
            matte=np.clip((.975-(patch/np.maximum(1.,tint)).mean(2))/.975,0.,1.)
            assert np.count_nonzero(matte>.97)>16
            self.glyphs.append((lo,hi,matte))
    def color(self,f,i):
        for lo,hi,alpha in self.glyphs:
            patch=f[69:126,lo:hi]
            val=np.median(patch[alpha>.97])
            # Follow the warm photograph, not the navigation controller,
            # which switches its Wi-Fi glyph several ticks before the rest.
            if i<300:
                mid=(lo+hi)/2.
                bright=soft((i-(252.25 if mid<500 else 248.25))/2.5)
            else:
                # The photo crosses the tower, Wi-Fi and battery in order.
                # Keep each white until its own part of the photo clears.
                switch = 449 if lo<500 else 453 if lo<900 else 455 if lo<990 else 457
                bright=1.-soft((i-switch+1.7)/2.4)
            target=254.*bright
            patch[:]=np.clip(patch+((target-val)*alpha)[:,:,None]+.5,0.,255.)
    def prepare_exit(self,still,geometry):
        # A second, uninterrupted pass of the same profile with the pop
        # delayed supplies the real back button and Edit item on their live
        # video background. Keep each button with its original parent view.
        root=self.path/'passes/ap9'
        film=root/'tail.mp4'
        if not film.is_file():
            from sample8 import encode
            encode(root,read(root/'slots.json')[445:469],film)
        crop=(0,0,1206,421)
        self.exit=list(engine.VideoSource(str(film)).frames(crop,0,24))
        self.list=still(478)[:421].copy()
    def __call__(self,still,geometry,i,f):
        if i in (185, 186):
            # The list settled one source pixel later in the second pass.
            # Re-register the conversation only. The header is already still.
            f[363:, :-1] = f[363:, 1:].copy()
        if 185 <= i <= 228:
            # While joining takes, the embedded sticker repeated one refresh
            # even though its header video kept playing. Consume the very
            # next native sticker frame through its deceleration to rest.
            if i == 185:
                shot = engine.VideoSource(str(self.path / 'sample.mp4'))
                self.scroll = list(shot.frames((600, 1008, 556, 552), 186, 44))
            still_frame = self.scroll[i - 185]
            dx = 1 if i == 185 else 0
            f[1008:1560, 600:1155] = still_frame[:, dx:dx + 555]
        if 237<=i<=268 or 447<=i<=478:
            if not self.glyphs:self.prepare(still)
            if 447<=i<=465:
                if self.exit is None:self.prepare_exit(still,geometry)
                k=i-447
                d=self.edges[k] if k<len(self.edges) else [1167,1176,1183][k-len(self.edges)]
                dx=round((1206-d)*.3*soft((463-i)/9.))
                patch=self.list.copy()
                patch[:,:d]=self.list[:,dx:dx+d]
                copy=self.exit[k+2]
                yy,xx=np.ogrid[:421,:1206]
                # Preserve the actual curved top bevel of the dismissed profile.
                contour=d+np.maximum(0.,193.-np.sqrt(np.maximum(0.,193.**2-np.maximum(0.,193.-yy)**2)))
                mask=soft((xx-contour+1.3)/2.6)
                patch[:,d:]=mix_rows(patch[:,d:],copy[:,:1206-d],mask[:,d:])
                vertical=soft((yy-153.)/17.)*soft((385.-yy)/45.)
                # Match the native list title in the centre. Only the
                # far controls complete their slide before the title does.
                center=soft((xx-292.)/120.)*soft((850.-xx)/90.)
                opacity=1.-soft((i-462)/4.)-center*soft((i-450)/5.)*(1.-soft((i-462)/4.))
                blit(f[:421],patch,vertical*opacity)
            self.color(f,i)
        return f

def mix_rows(left,right,alpha):
    result=left.copy()
    blit(result,right,alpha)
    return result

def corners(still,key,i,f):
    """Finish the system corner animation at the exact full-screen pose.
    Only use the revealed wallpaper from the same shot, leaving glyphs and
    glass controls alone. During the second portrait take the list behind
    the already full-screen chat can briefly reappear in the four corners.
    """
    first,last,clean={
        'animated_userpics':(146,157,171),
        'profile_badge':(190,201,205),
        'saved_tags':(82,94,103),
        'emoji_status':(788,802,822),
    }[key]
    wipe=first<=i<last
    seam=key=='animated_userpics' and (185<=i<=191 or 237<=i<=243)
    if not wipe and not seam:return f
    back=still(clean)[:227]
    yy,xx=np.ogrid[:227,:1206]
    x=np.minimum(xx,1205-xx)
    r=234.*(1.-soft((i-first)/(last-first))) if wipe else 0.
    radial=np.hypot(np.maximum(0.,r-x),np.maximum(0.,r-yy))
    mat=soft((r-radial+1.)*.5) if r>=1. else 1.
    mat=mat*soft((220.-x-yy)/12.)*soft((186.-x)/14.)
    if seam and i>=237:
        # As the profile enters its own white background is intentionally
        # visible. Protect it. Only fill in the outgoing chat's left corner.
        if i==237:
            white=soft((f[:227].min(2).astype('f')-225.)/11.)
            mat=mat*np.maximum((xx<185).astype('f'),white)
        else:
            mat=mat*(xx<185)
    tile=f[:227]
    # The estimated corner should only restore the bare background. Any
    # visible type is outside this region and remains in its native frame.
    blit(tile,back,mat)
    return f


def call_edges(top, index):
    """Ease out the call sheet bevel before its presenting view changes."""
    if index < 902:
        return
    # The captured system sheet snaps from a tall radius to a shallower
    # one at 914. The previous controller switches at 1088. Neither change
    # should show through the opaque full-screen background.
    h = min(232, len(top))
    yy, xx = np.ogrid[:h, :1206]
    x = np.minimum(xx, 1205-xx)
    r = 211. * (1. - soft((index-902.) / 12.))
    y = yy - 9. * (1. - soft((index-902.) / 9.))
    d = np.hypot(np.maximum(0., r-x), np.maximum(0., r-y))
    visible = soft((r-d+1.)*.5) if r > .5 else 1.
    # Keep the actual clock and reception glyphs. The call is solid black
    # in the two margins even while the group icons update in the middle.
    mat = visible * soft((238.-x-yy)/15.)
    if index < 914:
        mat *= soft((index-902.)/4.)
    blit(top[:h], np.zeros_like(top[:h]), mat)


def status_lead(still, index, frame):
    # A star switched to the target before the native status burst started,
    # exposing the full-size emoji twice. Contract the existing star once,
    # ending at the position and scale of the first native burst sample.
    for start, x, y in [(664, 606, 994), (696, 414, 1222), (724, 585, 1450)]:
        if start <= index < start+7:
            bounds = np.s_[y-36:y+36, x-37:x+37]
            tile = still(start-1)[bounds]
            p = soft((index-start+1)/8.)
            transform = cv.getRotationMatrix2D((37., 36.), -21*p, 1. - .81*p)
            pose = cv.warpAffine(tile, transform, (74, 72), flags=cv.INTER_CUBIC,
                                 borderMode=cv.BORDER_REPLICATE)
            frame[bounds] = pose
            break


def timer_close(still, index, frame):
    # Stay inside the moving duck's clear space. The settings labels and
    # the five timer rows occupy the same lines. Defocus the selected timer
    # before resolving the settings again. Both layers come from the take.
    if not 505 <= index <= 516:
        return
    y0 = 871
    old = still(504)[y0:].copy()
    # The bottom of the writing pad is part of the moving sticker. Replace
    # its last scan lines in the background plate with the bare diffuse row.
    old[:39] = old[39:40]
    new = still(518)[y0:]
    h, w = old.shape[:2]
    t = soft((index-505.)/11.)
    turn = soft((index-505.)/7.)
    focus = soft((index-509.)/8.)
    pivot = (w * .5, 1290.-y0)
    transform = cv.getRotationMatrix2D(pivot, 0., 1. - .078*t)
    old = cv.warpAffine(old, transform, (w, h), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
    def blur(layer, radius):
        if radius < .25:
            return layer
        factor = 4 if radius >= 8 else 1
        small = layer if factor == 1 else cv.resize(layer, (w//4, h//4), interpolation=cv.INTER_AREA)
        plate = cv.GaussianBlur(small, (0, 0), radius/factor)
        return plate if factor == 1 else cv.resize(plate, (w, h), interpolation=cv.INTER_LINEAR)
    moving = mix(blur(old, turn*24.), blur(new, (1.-focus)**1.55*36.), t)
    upper = soft(np.arange(h, dtype='f')[:,None] / 67.)
    taper = soft((index-504.)/2.)
    blit(frame[y0:], moving, upper*taper)


def launch(index, frame):
    # Locate the cubic takeoff from the book's corners, before the native
    # curve catches up. The very first emitted pose skipped 57 source pixels.
    if not 504 <= index <= 507:
        return
    x, y, size, cx, cy, corrected = (
        (619.1, 623.7, 1.1085, 607., 669., 1.023),
        (622.4, 611.8, 1.1309, 614., 642., 1.078),
        (633.7, 579.1, 1.2043, 624., 607., 1.150),
        (640.6, 561.0, 1.2453, 637., 569., 1.232),
    )[index - 504]
    scale = corrected / size
    transform = np.float32([[scale, 0., cx - x * scale],
                            [0., scale, cy - y * scale]])
    layer = cv.warpAffine(frame, transform, (frame.shape[1], 940),
                          flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
    yy, xx = np.ogrid[:940, :frame.shape[1]]
    sides = soft((310. - abs(xx - cx)) / 72.)
    lower = max(219., cy + (186. - y) * scale)
    vertical = soft((yy - lower) / 76.) * soft((929. - yy) / 37.)
    blit(frame[:940], layer, (sides * vertical).astype('f'))
