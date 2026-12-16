"""Put the native mic halo and timer on the final 60 Hz clock."""
from pathlib import Path
import cv2 as cv
import numpy as np
from edits import ease


# The VisualClock-controlled header already takes 0.8 s for each arc.
# Resample one complete arc every 48 ticks to remove two-tick holds and
# the activity timeout when the second message is about to arrive.
def header(e,i,f):
    if i == 7:
        source = [v[160:191,208:241].copy() for v in e.src.frames(e.geo.crop,10,49)]
        e.voice_arcs = []
        for k in range(48):
            a,b,c = source[(k-1)%48],source[k],source[k+1]
            e.voice_arcs.append(cv.addWeighted(b,.5,cv.addWeighted(a,.5,c,.5,0.),.5,0.))
    f[160:191,208:241] = e.voice_arcs[(i-10)%48]


def setup(e):
    # RecordStatusDrawable uses wall time. BlobDrawable.update instead
    # advances the recording halo once per *device* draw. Measure both
    # actual contours on the AVD, separating shape from pressure.
    e.record_base = e.still(316)[806:,413:].copy()
    e.clock_digits = []
    d = np.arange(94,286,dtype='f')
    angles = np.linspace(2.64,5.17,301,dtype='f')
    x = 310.+np.cos(angles[:,None])*d
    y = 304.+np.sin(angles[:,None])*d
    tone = np.float32([170.,111.,236.])
    bb = cv.remap(e.record_base,x,y,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE).astype('f')
    denominator = np.maximum(np.sum((tone-bb)**2,axis=2),400.)
    # Ignore the moving chevron and lock in the trace.
    valid = ((angles<2.96)|(angles>3.31)) & ((angles<4.52)|(angles>4.87))
    curves = []
    for i,v in enumerate(e.src.frames(e.geo.crop,316,77),316):
        if i in range(318,376,6):
            e.clock_digits.append(v[1094:1129,164:182].copy())
        if i==377:
            e.seconds_one = v[1083:1148,102:164].copy()
        if i==319:
            e.lock = v[806:971,685:].copy()
        if i<320:
            continue
        aa = cv.remap(v[806:,413:],x,y,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE).astype('f')
        alpha = np.sum((tone-bb)*(aa-bb),axis=2)/denominator
        filt = cv.medianBlur(np.clip(alpha,0.,1.),5)
        lines = []
        for threshold in (.145,.35):
            radius = np.max(np.where(filt>threshold,d[None],94.),axis=1)
            median = np.median(radius[valid])
            visible = valid & (np.abs(radius-median)<26.)
            trace = np.interp(angles,angles[visible],radius[visible])
            lines.append(cv.GaussianBlur(trace.reshape(1,-1),(21,1),3.).ravel())
        curves.append(lines)
    # Keep the measured expansion and reduction of the device's mic.
    # Sample the original animated shape at once per seven capture
    # ticks, with one playback frame per 1/60 second on both platforms.
    contours = np.array(curves)
    envelope = contours.mean(2)
    smooth = cv.GaussianBlur(envelope,(1,13),2.15,borderType=cv.BORDER_REPLICATE)
    waves = []
    for j,amp in enumerate(smooth):
        t = 36.+j/7.
        a = int(t)
        b = t-a
        radii = contours[a]*(1.-b)+contours[a+1]*b
        waves.append((radii*(amp/radii.mean(1))[:,None]).astype('f'))
    e.wave_phase = waves
    y,x = np.mgrid[-304:60,-310:57].astype('f')
    theta = np.arctan2(y,x)%(2.*np.pi)
    e.wave_index = np.clip(np.rint((theta-angles[0])*300./(angles[-1]-angles[0])),0,300).astype('i')
    e.wave_r = np.hypot(y,x)


def halo(e,i,f,hint_shift=None):
    # Restore only the moving translucent rim. The microphone and
    # surrounding chat remain on their native trajectory.
    outer,inner = e.wave_phase[i-320][:,e.wave_index]
    r = e.wave_r
    alpha = (.294*np.clip(outer+.7-r,0.,1.)+.106*np.clip(inner+.7-r,0.,1.))[:,:,None]
    mask = np.clip((r-np.maximum(112.,inner-50.))/10.,0.,1.)*np.clip((outer+40.-r)/8.,0.,1.)
    mask *= ease((i-319.)/6.)*ease((393.-i)/6.)
    base = e.record_base.copy()
    # The lock finishes its entrance three ticks after the clean chat
    # field. Use its settled artwork, with its measured two-pixel drift.
    shift = 1.96*np.sin(np.pi*(i-319.)/82.)
    base[:165,272:] = cv.warpAffine(e.lock,np.float32([[1,0,0],[0,1,shift]]),
                                   (95,165),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # Follow the actual slide hint instead of moving it on the wave clock.
    chevron = np.flatnonzero(f[1097:1119,262:402].mean(-1).min(0)<188.)
    if hint_shift is not None or chevron.size:
        dx = int(chevron[0])+262-310 if hint_shift is None else int(hint_shift)
        base[282:328,:156] = e.record_base[282:328,:156] if dx==0 else cv.warpAffine(
            e.record_base[282:328],np.float32([[1,0,dx],[0,1,0]]),(156,46),
            flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        if dx>0:
            base[282:328,:dx] = e.hint[:, -dx:]
    tint = base+(np.float32([170.,111.,236.])-base)*alpha
    band = f[806:,413:]
    band[:] = np.uint8(.5+band+(tint-band)*mask[:,:,None])


def timer(e,i,f):
    if i==311:
        setup(e)
        e.hint = e.still(316)[1088:1134,390:413].copy()
    if 320<=i<=392:
        halo(e,i,f)
    # The native timer restarted at f316 after permission hand-off.
    # Keep the original tenths glyphs, including the spacing of the
    # decimal comma, on one clock measured from the mic touch at f300.
    ticks = min(15,(i-300)//6)
    if i<=390:
        field = f[1094:1129,102:182]
        if ticks>=10:
            f[1083:1148,102:164] = e.seconds_one
        field[:,62:] = e.clock_digits[ticks%10]
    else:
        dx = (1,6,13,26,40,51,64,71)[i-391]
        field = f[1094:1129,164+dx:182+dx]
        bg = field[:2].astype('f').mean(0)
        gain = np.clip((241.-field[:,:,1].min())/237.,0.,1.)
        field[:] = np.clip(.5+bg+(e.clock_digits[5]-bg)*gain,0.,255.).astype('u1')


# Vertical offset of the UI label measured against the voice bubble.
# Includes the opening, transcription, reaction and exit.
EXIT = (0,-1,-11,-25,-49,-87,-137,-181,-223,-298,-373,-454,-528,-618,-712,-819)


def duration(e,i,f):
    if i==396:
        e.length_label=e.still(538)[918:942,454:532].copy()
        # Both Android recordings use the same native voice-message
        # label paint. Read the 2 from Skye's '00:12' at its actual size.
        source = Path(e.src.path).parent.parent/'animated_userpics/animated_userpics.android.en.cut.mov'
        cap = cv.VideoCapture(str(source),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
        cap.set(cv.CAP_PROP_POS_FRAMES,180)
        ok,im = cap.read()
        cap.release()
        if not ok:
            raise FileNotFoundError(source)
        glyph = im[482:504,192:206,1].astype('f')
        e.second_digit = np.clip((254.-glyph)/94.,0.,1.)[:,:,None]
    # Track with the clock's own pixels. The last few steps of the
    # slide are behind the glass header and disappear at its bottom.
    if i<408:
        low = 972
    elif i<600:
        low = 849
    else:
        low = max(110,871+EXIT[i-600]-24)
    row = f[low:1076,454:532]
    score = cv.matchTemplate(row,e.length_label,cv.TM_CCOEFF_NORMED).ravel()
    y = low+int(np.argmax(score))
    if score.max()<.76:
        return
    if 110<=y<1065:
        h=min(22,1066-y)
        area = f[y:y+h,502:516]
        bg = f[y:y+h,516:519].mean(1,keepdims=True)
        ref = f[y:y+h,458:478].astype('f').reshape(-1,3)
        ink = np.mean(ref[np.argsort(ref[:,1])[:max(1,h)]],axis=0)
        area[:] = np.uint8(.5+bg+(ink-bg)*e.second_digit[:h])
