"""Prepare the screenshot vignette from the Android run with a clear handoff."""
import hashlib,os,sys,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

def prepare(project,folder):
 original=project/'pipeline/review5-android/finish.py'
 assert hashlib.sha256(original.read_bytes()).hexdigest()=='b2b9d0bd25bd53d579433af8ab7edb1e3de784eab39f40a0ebddd8ca7f15576e'
 s=original.read_text()
 # The reduced screen and the viewfinder follow the corners of the phone
 # in the delivery mask. At full scale they coincide with that mask.
 tools=project/'pipeline/tools'
 bezel=project/'pipeline/localize14/bootstrap/bezels/Android Top.png'
 start=s.index('    def card_mask(cw: int, ch: int, radius: float)')
 stop=s.index('    # the label: crossed camera + text',start)
 s=s[:start]+f'''    sys.path.insert(0, {str(tools)!r})
    import device_corners
    corner = device_corners.load({str(bezel)!r}, w)

    def card_mask(cw: int, ch: int, radius: float) -> Image.Image:
        return device_corners.card(corner, cw, ch, w)

    def outline(cw: int, ch: int):
        pad = int(34 * k)
        side = int(0.40 * h * final_s)
        return device_corners.viewfinder(card_mask(cw, ch, 0), pad, k, side, 5., 14., 38.), pad

'''+s[stop:]
 # The status clock is outside the phone for the vignette, inside for the
 # full-screen chat. Fade the caption earlier to clear the returning title.
 src='fade = 1.0 if f < args.zoom else max(0.0, 1.0 - (f - args.zoom) / 10.0)'
 assert s.count(src)==1
 s=s.replace(src,'''dt = float(np.clip((f - args.zoom + 2.) / 6.,0.,1.))
        fade = 1.-dt*dt*(3.-2.*dt)''')
 # The status belongs to the outer display throughout. Never leave a
 # second, scaled clock in the inset on the way back to the live chat.
 s=s.replace('sb = fade if f >= args.zoom else 1.0','sb = 1.0')
 s=s.replace('if y0 > 0 or f < args.zoom:', 'if f < args.end:')
 # The edges of the glass header and the composer now coincide before the
 # contents are brought back into focus. No slide beneath the caption.
 s=s.replace('live_mix = max(0.0, min(1.0, (u - 0.16) / 0.47))','v = np.clip((u-.22)/.48,0.,1.)\n            live_mix = v*v*(3.-2.*v)')
 # Remove the 46px difference between the preview (one clock outside the
 # phone) and the live view (one clock in the app). Blend while both
 # images share a coordinate system, then ease both down by that distance.
 marker='        card = content.resize((cw, ch), Image.LANCZOS)'
 assert s.count(marker)==1
 s=s.replace(marker,'''        if f >= args.zoom:
            amt = np.clip((f-args.zoom)/13.,0.,1.)
            gap = int(round((band_h - 30) * (1.-amt*amt*(3.-2.*amt))))
            moving = np.vstack([live,still[h:]])
            merged = np.uint8(.5 + still*(1.-live_mix) + moving*live_mix)
            ubar = 0.
            top = np.uint8(.5 + merged[band_h:band_h+1]*(1.-ubar) + merged[gap:band_h]*ubar)
            content = Image.fromarray(np.vstack([top,merged[band_h:],np.repeat(merged[-1:],gap,axis=0)]))
        card = content.resize((cw, ch), Image.LANCZOS)''')
 # Couple the keyboard and the top edge to the same damped curve.
 # Derive scale from the measured keyboard row after rounding the top
 # to screen pixels. This prevents opposite rounding errors building up.
 marker='            s = 1.-2.*inset/402.'
 assert s.count(marker)==1
 s=s.replace(marker,'''            y = k*[0, 12, 25, 46, 67, 91, 114, 134, 152, 167, 180, 191, 201, 208, 214, 217, 220, 222, 222, 223, 223, 222, 221, 220, 219, 218, 217, 216, 216, 215, 215, 215, 214, 214, 214, 214, 214, 214, 214][time]
            key = k*[1190.0, 1185.6567, 1179.7015, 1171.8785, 1163.5631, 1154.4464, 1145.754, 1138.3617, 1132.2783, 1127.0035, 1121.989, 1117.1481, 1113.0611, 1110.2133, 1108.1941, 1106.3213, 1104.5999, 1103.4383, 1102.9733, 1102.9988, 1103.2061, 1103.4073, 1103.6229, 1103.9404, 1104.3531, 1104.7643, 1105.0725, 1105.2542, 1105.3898, 1105.5725, 1105.8146, 1106.064, 1106.4129, 1106.4299, 1106.4469, 1106.4639, 1106.4809, 1106.4979, 1106.5149][time]
            s = (key-y)/(1190.*k)''')
 # Each grid is stable for its whole exposure. Dissolve between adjacent
 # grids in the same 30-frame pixel reveal as the original, then show the
 # full vector label without re-thresholding its antialiased edges.
 first=s.index('    def label_at(f: int)')
 last=s.index('    out_path = ',first)
 s=s[:first]+'''    levels = []
    for j, block in enumerate((24, 17, 13, 9, 6, 4, 2)):
        size = max(1, lw_ // block), max(1, lh_ // block)
        lum = np.asarray(label.resize(size, Image.BILINEAR), dtype=np.float32) / 255.
        dots = np.asarray(Image.fromarray(np.uint8(noise*255.)).resize(size, Image.NEAREST), dtype=np.float32) / 255.
        shown = np.clip((lum-.095)*4.6,0.,1.) * np.clip((j*.178+.45-dots)*8.,0.,1.)
        levels.append(np.asarray(Image.fromarray(shown).resize((lw_, lh_), Image.NEAREST)))
    levels.append(label_np)

    def label_at(f):
        u = np.clip((f - args.start - 6.) / 25., 0., 1.)
        if u >= 1.:
            return label_np
        v = u * (len(levels)-1)
        i = int(v)
        blend = v-i
        fade = min(1., u*3.6)
        return fade * ((1.-blend) * levels[i] + blend * levels[i+1])

'''+s[last:]
 # Let the phone's corner and outline clear the screen edge a few frames
 # before the content reaches its full scale.
 s=s.replace('cr = 44.0 * k * s / final_s','''edge = np.clip(min((f-args.start)/5.,(args.zoom+15.-f)/5.), 0., 1.)
        edge = edge * edge * (3.-2.*edge)
        cr = 44.0 * k * s * edge / final_s''')
 s=s.replace('white = Image.new("L", oimg.size, 255)','''if edge < 1.0:
            oimg = oimg.point(lambda p: int(round(edge*p)))
        white = Image.new("L", oimg.size, 255)''')
 s=s.replace('.85,.955,.997,1.', '.85,.958,1.,1.')
 # The blocked screenshot clears the Android IME surface. Restore
 # the actual QWERTY keys from the same emulator's effects recording.
 # The keyboard template is read before the card is scaled or blurred.
 with TemporaryDirectory() as tmp:
  kb=folder/'keyboard.android.en.cut.mov'
  keys=Path(tmp)/'keys.rgb'
  subprocess.run(['ffmpeg','-v','error','-threads','2','-filter_threads','1','-i',str(kb),'-vf','select=eq(n\\,617),crop=780:264:0:906:exact=1','-frames:v','1','-an','-f','rawvideo','-pix_fmt','rgb24',str(keys)],check=True)
  needle='    still = src.frame((x, y, w, screen_h), best_still_idx).copy()'
  assert s.count(needle)==1
  s=s.replace(needle,needle+f"""
    keyboard = np.fromfile({str(keys)!r},np.uint8).reshape(264,780,3)
    ky = 1182
    ny = min(len(keyboard),len(still)-ky)
    mask = np.maximum(0.,np.minimum(1.,(np.arange(ny)-2.)/8.))[:,None,None]
    still[ky:ky+ny]=np.uint8(still[ky:ky+ny]*(1.-mask)+keyboard[:ny]*mask+.5)
""")
  code=Path(tmp)/'scene.py';code.write_text(s)
  subprocess.run([sys.executable,str(code),'scene','--in',str(folder/'pm_noforwards.android.en.cut.mov'),'--out',str(folder/'scene8.mkv'),'--region','top','--label','Screenshot Blocked','--still','632','--status-frame','198','--status-height','39','--frames','780'],check=True)
if __name__=='__main__':prepare(*map(Path,sys.argv[1:]))
