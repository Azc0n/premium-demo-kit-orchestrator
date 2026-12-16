# finish_clip.py — finishing tool for the paywall clip remake

One self-contained Python 3 script (`numpy`, `Pillow`, plus `ffmpeg`/`ffprobe` on PATH or in
`/opt/homebrew/bin`; no network, no `drawtext` — all drawing happens in Python on decoded frames).
It takes a constant-60 fps screen recording of a 402 pt-wide screen — a video or a directory of numbered
PNG/JPG frames — keeps one 402×603 pt window of it, composites the tap indicators of the old promo
clips, downsamples to 780×1170 and encodes to the delivery spec:

* 780×1170, exactly 60 fps (constant, every frame a real captured frame), H.264 High 5.1, yuv420p,
  bt709/bt709/bt709 limited range (the tags of the old clips), no audio, `+faststart`;
* optionally a perfect loop: the last frame bit-identical to the first.

```
python3 finish_clip.py finish --in capture.mp4 --out clip.mp4 --region top --taps taps.json --seam force
python3 finish_clip.py verify --in clip.mp4 --loop
python3 finish_clip.py taps   --in capture.mp4 --taps taps.json --frame 139 --out preview.png --region top
```

Run it with the pipeline venv (`.../scratchpad/venv/bin/python3`) or any Python 3.9+ with Pillow ≥ 10 and numpy.

## `finish`

| option | meaning |
|---|---|
| `--in <video or dir>` | constant-60 fps video (decoded with `-fps_mode passthrough`, never resampled) or a directory of numbered PNG/JPG frames (natural sort on the last number in the name) |
| `--out <mp4>` | output clip |
| `--region top\|bottom\|<y0 pt>` | which 402×603 pt window to keep: `top` = y 0…603 pt, `bottom` = the last 603 pt, a number = custom top edge in pt (default `top`) |
| `--screen-width-pt 402` | px/pt = input width / this; the window is `screen_width × 1.5 × screen_width` pt |
| `--start-frame N --frames M` | trim by input frame index (default: everything) |
| `--taps taps.json` | tap indicators to composite (format below) |
| `--seam check\|force\|none` | `check` (default): measure first-vs-last mean abs grey difference of the frames that will be encoded and fail above 0.5/255 unless `--allow-seam`; `force`: the same check, then encode the last frame as a bit-identical copy of the first; `none`: no check, no copy |
| `--allow-seam` | report the seam but do not fail |
| `--allow-fps` | accept an input not tagged `60/1` (frames are still taken 1:1) |
| `--crf 15`, `--preset slow` | x264 quality |
| `--colour-ref <mp4>` | read the colour tags from this clip instead of the built-in bt709 set |

Pipeline, per frame:

1. **decode** with ffmpeg, timestamps passed through (`-fps_mode passthrough`; `-vsync` on old builds);
   YUV→RGB with the input's tagged matrix/range made explicit (untagged input is assumed bt709/tv), using
   the exact scaler path (`accurate_rnd+full_chroma_int`);
2. **crop** to the window in RGB: 1206×1809 px at 3 px/pt (the height is odd, which is fine in RGB — the
   yuv420p encode happens after the downscale, and the crop is 2:3 exactly: 1206·1170 = 780·1809);
3. **composite** the ring overlays (RGBA "normal" blending, analytic antialiasing) — before the downscale,
   so the ring edges are filtered exactly like the UI;
4. **Lanczos downscale** (Pillow) to 780×1170;
5. **encode**: rawvideo RGB piped to
   `scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p`,
   `libx264 -preset slow -crf 15 -profile:v high -level 5.1 -pix_fmt yuv420p -bf 0 -x264-params rc-lookahead=0:colorprim=bt709:transfer=bt709:colormatrix=bt709 -g 60`,
   `-color_primaries/-color_trc/-colorspace bt709 -color_range tv -chroma_sample_location left`,
   `-video_track_timescale 60000 -movflags +faststart`, no audio.

**Seam frame (`--seam force`).** The body is encoded from frames 0…N−2. The final file is then re-muxed
with the concat demuxer (`-c copy`) from two entries of the body file, the second cut after its first
packet (`outpoint`), i.e. the body's own IDR access unit of frame 0 is appended as frame N−1. The copied
IDR decodes to exactly the same picture as frame 0 and shares the body's SPS/PPS (one profile/level per
track), so every decoder — ffmpeg, QuickTime, After Effects — shows a bit-identical seam. (A separate
`-qp 0` stream would have to be High 4:4:4 Predictive, because x264's lossless mode is not allowed in
profile High; mixing profiles inside one track is what breaks in non-ffmpeg players.) After the re-mux the
tool decodes frames 0 and N−1 natively (yuv420p bytes) and refuses to finish unless they are identical.
Trim so that the last captured frame equals the first (the check runs before the encode on the frames
that will actually be written, overlays included).

Tap times refer to the **output** clip (frame 0 = `--start-frame`).

## `verify`

```
python3 finish_clip.py verify --in clip.mp4 [--loop] [--profile] [--sheet x.png]
python3 finish_clip.py verify --in capture.mp4 --region bottom [--screen-width-pt 402]
```

Prints width/height, `r_frame_rate`/`avg_frame_rate`, exact frame count (`-count_frames`), duration,
codec/profile/level, pix_fmt, colour tags, audio/stream counts, then runs the checks and writes a contact
sheet (every 15th frame, 8 per row, frame number burnt in) next to the input as `<name>.contact.png`.
Exit code 1 if anything fails, with a list of what failed.

| check | rule |
|---|---|
| r_frame_rate | must be `60/1` (avg_frame_rate 60 too) |
| frame count | counted frames = duration × 60, ≥ 2; decoded frames = counted |
| size / pix_fmt / codec | 780×1170, yuv420p, h264 (finished clips only) |
| colour tags | bt709 / bt709 / bt709 / tv (finished clips only) |
| no audio, single stream | (finished clips only) |
| holds in motion | per-frame mean abs luma difference ×1000 on a 640-wide grey copy; a frame whose diff is ≤ 10 between two frames ≥ 30, or < 20 between two > 100, fails |
| repeated frames in motion | a diff of exactly 0 between two diffs ≥ 30 fails; a 0 between any two non-zero diffs is reported as info |
| seam | first vs last frame at full resolution: mean abs luma difference, count of luma pixels differing by > 8, and whether the native yuv420p bytes are identical. With `--loop` it fails unless bit-identical; otherwise it is informational (threshold 0.5/255) |

With `--region` the file is treated as a capture: the delivery-format checks are skipped and the motion,
seam and contact sheet are computed on the kept window only (converted to RGB before the crop so the odd
window height survives). `--profile` prints the full per-frame diff list.

For reference, the old clips themselves are not bit-identical loops (ios/business_hours.mp4: first vs
last mean abs luma difference 0.165/255, no pixel off by more than 8) — `--seam force` makes the remakes
strictly better.

## `taps`

```
python3 finish_clip.py taps --in capture.mp4 --taps taps.json --frame N --out preview.png [--region ...] [--start-frame N]
```

Renders output frame N of the kept window at full resolution with the ring exactly as `finish` would draw
it, plus a crosshair and label at every tap (and drag target), and prints the ring state (centre,
radii, alpha) for that frame. Use it to position taps and to pick the touch frame.

## taps.json

```json
{"screen_width_pt": 402,
 "taps": [
   {"t": 0.50, "x": 320.5, "y": 169.0, "kind": "tap"},
   {"t": 2.1,  "x": 200,   "y": 400,   "kind": "press", "hold": 0.6},
   {"t": 4.0,  "x": 100,   "y": 500,   "kind": "drag", "to": [300, 500], "duration": 0.4},
   {"frame": 310, "x": 50, "y": 700,   "kind": "tap"}
 ]}
```

* `t` — clip time in seconds of the **touch-down**: the frame in which the app first reacts
  (`T = round(t × 60)`); `"frame"` gives T directly. Both count output frames (after `--start-frame`).
* `x`, `y` — pt of the **full screen** (not the crop). The tool subtracts the region offset; a tap whose
  touch point (and drag target) lies outside the kept window is dropped with a message. A ring that is
  only partly inside is drawn clipped, like in the old clips.
* `kind` — `tap` (default), `press` (held for `hold` seconds, default 0.5), `drag` (the contracted ring
  moves to `to` over `duration` seconds, default 0.4, with an ease-in-out, then releases there).
* `screen_width_pt` must equal `--screen-width-pt` (it is the basis of the coordinates); otherwise the run
  stops.

Timing of one indicator (T = the frame of `t`):

| phase | frames |
|---|---|
| approach: appears tiny and faint, grows into the big ring, contracts onto the target | T−27 … T−1 (0.45 s; plainly visible from T−25) |
| landed / held (contracted ring) | T−1 and T for `tap`; T−1 … T+round(hold·60)−1 for `press`; moves T … T+round(duration·60) for `drag` |
| release: expands slightly, thins out and fades | 16 frames from T+1 (`tap`), from the end of the hold (`press`) or from arrival (`drag`); 0.27 s |

A ring that starts before frame 0 or ends after the last frame is simply clipped (the tool prints a note).

## The measured ring style (`RingStyle` in the script)

Measured on `premium_promo_videos/ios/business_hours.mp4` (tap on the chevron, centre 651.0, 505.15 px,
ring frames 4–47, UI reacts at frame 31) and cross-checked frame by frame on `ios/business_location.mp4`
(centre 616.85, 615.1 px); `android/business_hours.mp4` carries the identical overlay with the identical
timing, so one style serves both platforms. Method: all frames extracted with `-fps_mode passthrough`;
per frame, the median R/G/B drop against the static reference frame (or, where the UI was already
moving, against pure-white pixels, which keep B = 255 under this tint) in 1 px radial bins around a
least-squares circle fit; edges = half-maximum crossings of the radial profile (sub-pixel); colour and
alpha separated by a joint least-squares fit of `out = (1−a)·bg + a·c` over mixed backgrounds (white,
grey text, the map thumbnail) on 7 frames of both clips.

* **What it is:** a solid annulus (a disc with a hole) with plain antialiased edges, alpha blended
  ("normal"). There is no filled disc at any point — at the touch it is a thick ring with a 23 pt hole.
  Inner and outer radii animate on separate curves (the ring is thin when it appears, 25–29 pt thick
  around the maximum, 20 pt thick when landed, and thins to nothing on release); opacity ramps up during
  the approach, holds through the touch and fades linearly on release.
* **Colour / opacity:** `(0…7, 122…127, 251…255)` at alpha 0.151–0.156 on both clips → `#007AFF`
  (iOS system blue) at **alpha 0.152**. Over white it reads as (216, 235, 255) = `#D8EBFF`. (`#BFDDF7`
  would be the same blue at ~0.25 — the old overlays are lighter than that.)
* **Geometry (pt of the 402 pt screen; old clips 720 px / 390 pt = 1.846 px/pt):** largest ring
  outer Ø 158.8 pt (293 px of 720) / inner Ø 109 pt at T−11; landed ring outer Ø 62.9 pt (116 px) /
  inner Ø 23.3 pt (42.5 px); the release ring grows to outer Ø 84 pt while its hole opens to 82 pt.
* **Edges:** the measured edge transition is ~1.5 px wide in the 720 px clips, i.e. a plain antialiased
  edge after 4:2:0 encoding — no feather. The tool computes coverage analytically from the distance of
  each pixel centre to both circle edges (1 px linear ramp per edge, the limit of supersampling for a
  circle), at the full 1206 px resolution before the Lanczos downscale.

Keyframes (T = the frame in which the app reacts; "old-clip frame" = business_hours.mp4):

| offset from T | | inner r (pt) | outer r (pt) | thickness (pt) | alpha | old-clip frame |
|---:|---:|---:|---:|---:|---:|---:|
| −27 | 0.450 s before | 16.1 | 16.8 | 0.6 | 0.006 | 4 |
| −26 | 0.433 s before | 18.7 | 20.0 | 1.4 | 0.008 | 5 |
| −25 | 0.417 s before | 22.0 | 23.5 | 1.4 | 0.019 | 6 |
| −24 | 0.400 s before | 25.2 | 27.9 | 2.7 | 0.039 | 7 |
| −23 | 0.383 s before | 28.5 | 32.4 | 3.9 | 0.055 | 8 |
| −22 | 0.367 s before | 32.0 | 37.3 | 5.4 | 0.066 | 9 |
| −21 | 0.350 s before | 35.2 | 42.4 | 7.2 | 0.074 | 10 |
| −20 | 0.333 s before | 38.5 | 47.6 | 9.1 | 0.094 | 11 |
| −19 | 0.317 s before | 41.4 | 52.9 | 11.4 | 0.101 | 12 |
| −18 | 0.300 s before | 44.3 | 57.9 | 13.6 | 0.105 | 13 |
| −17 | 0.283 s before | 46.8 | 62.8 | 16.0 | 0.117 | 14 |
| −16 | 0.267 s before | 49.0 | 67.3 | 18.3 | 0.125 | 15 |
| −15 | 0.250 s before | 50.9 | 71.4 | 20.5 | 0.133 | 16 |
| −14 | 0.233 s before | 52.4 | 74.7 | 22.3 | 0.136 | 17 |
| −13 | 0.217 s before | 53.6 | 77.2 | 23.6 | 0.144 | 18 |
| −12 | 0.200 s before | 54.3 | 78.8 | 24.5 | 0.152 | 19 |
| −11 | 0.183 s before | 54.5 | 79.4 | 24.9 | 0.152 | 20 (largest) |
| −10 | 0.167 s before | 53.0 | 78.4 | 25.4 | 0.152 | 21 |
| −9 | 0.150 s before | 48.8 | 75.6 | 26.8 | 0.152 | 22 |
| −8 | 0.133 s before | 43.1 | 71.1 | 28.0 | 0.152 | 23 |
| −7 | 0.117 s before | 36.4 | 65.4 | 29.0 | 0.152 | 24 |
| −6 | 0.100 s before | 29.8 | 58.6 | 28.8 | 0.152 | 25 |
| −5 | 0.083 s before | 23.8 | 51.1 | 27.4 | 0.152 | 26 |
| −4 | 0.067 s before | 18.6 | 43.9 | 25.2 | 0.152 | 27 |
| −3 | 0.050 s before | 14.7 | 37.6 | 22.9 | 0.152 | 28 |
| −2 | 0.033 s before | 12.4 | 33.1 | 20.7 | 0.152 | 29 |
| −1 | 0.017 s before | 11.5 | 31.4 | 19.9 | 0.152 | 30 (landed) |
| 0 (held) | touch, app reacts | 11.6 | 31.5 | 19.8 | 0.152 | 31 |
| release +0 | 0.017 s | 12.0 | 32.0 | 20.0 | 0.144 | 32 |
| release +1 | 0.033 s | 12.9 | 32.6 | 19.7 | 0.136 | 33 |
| release +2 | 0.050 s | 13.9 | 33.5 | 19.6 | 0.133 | 34 |
| release +3 | 0.067 s | 15.1 | 34.5 | 19.4 | 0.125 | 35 |
| release +4 | 0.083 s | 16.6 | 35.5 | 18.9 | 0.117 | 36 |
| release +5 | 0.100 s | 18.4 | 36.7 | 18.3 | 0.105 | 37 |
| release +6 | 0.117 s | 20.3 | 37.7 | 17.4 | 0.101 | 38 |
| release +7 | 0.133 s | 22.3 | 38.7 | 16.4 | 0.086 | 39 |
| release +8 | 0.150 s | 24.7 | 39.5 | 14.8 | 0.074 | 40 |
| release +9 | 0.167 s | 27.1 | 40.4 | 13.3 | 0.066 | 41 |
| release +10 | 0.183 s | 29.5 | 41.1 | 11.6 | 0.055 | 42 |
| release +11 | 0.200 s | 32.0 | 41.6 | 9.6 | 0.043 | 43 |
| release +12 | 0.217 s | 34.6 | 41.8 | 7.1 | 0.035 | 44 |
| release +13 | 0.233 s | 36.8 | 42.2 | 5.4 | 0.019 | 45 |
| release +14 | 0.250 s | 39.3 | 42.0 | 2.7 | 0.016 | 46 |
| release +15 | 0.267 s | 40.9 | 42.0 | 1.1 | 0.004 | 47 |

The alpha column is quantised by the 8-bit source (1/255 of red drop ≈ 0.004); the script stores the raw
pixel measurements and converts to pt on use. In the old clips the UI reacts 1–2 frames after the ring
lands (business_hours: 1, business_location: 2); the table is aligned on business_hours.

## Test (what `pipeline/samples/ring-compare.png` shows)

A stand-in capture was made from `ios/business_hours.mp4` (720×1070 → 1206×1809, padded to 1810 rows for
yuv420p, 60 fps kept) and treated as a top-region capture of a 390 pt screen (`--screen-width-pt 390`,
so the stand-in's geometry matches the old clip exactly). A tap at the chevron (352.6, 273.6 pt) with
`t = 2.5` (the collapse, frame 150, where the original has no ring) was composited with
`finish --region top --seam force`; `verify --loop` passes every check (210 frames, 60/1, seam
bit-identical). `ring-compare.png` shows eight frames of the original indicator (T−25 … T+10) above the
same offsets of the rendered one at the same scale. Measured back with the same radial method, the render
agrees with the original to 0.1–0.3 pt in both radii and to the quantisation step in alpha on every frame.
A directory of PNG frames and the equivalent video trim give byte-identical outputs.

## Notes

* **ffmpeg 9.0.2's default yuv420p→rgb24 conversion is slightly off for widths that are not a multiple
  of 16** (780 and 1206 included): Y = 235 comes out as RGB 253 instead of 255, a −1.8 level bias across
  the range. The files are correct (white is Y 235 like in the old clips); it is only the default decode
  path. The tool always decodes with the explicit chain
  `scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv,format=rgb24`,
  which is exact at every size — use the same chain when extracting frames for measurements.
* Time is never resampled: decoding uses `-fps_mode passthrough`, the encoder gets one raw frame per
  input frame at `-r 60`, and `verify` counts frames with `-count_frames`.
* The encode is deterministic (same input bytes → same output bytes), which is also what makes the seam
  copy safe.

## Dynamic Island (added 2026-11-03 late)

`finish --island auto` (the default) detects the black Dynamic Island pill of the iPhone 18 Pro simulator in the **(Changed 2026-11-13: the default is now `--island none` — the pill stays, user decision; `auto` remains as an option.)**
status-bar band of the first frame (measured: x 461..891 px, y 42..151 px of a 1206×2622 take = 143.7 × 36.7 pt) and
fills it on every frame with a per-row linear interpolation between the pixels just outside the pill, before the tap
overlay and the downscale. The old clips had a plain status bar, and the paywall's phone mock draws its own island over
that spot. `--island none` keeps it; `--island X,Y,W,H` (pt, full screen) forces a rect. Android captures (no pill) and
dark themes where no pill of a plausible size is found are left untouched (the log says what happened).

## `compose`: several takes into one clip (message_privacy)

```bash
finish_clip.py compose --take S=<60 fps take> --take C=<60 fps take> --taps S=<taps.json> --taps C=<taps.json> \
    --timeline "S:0-59,cube:S>C:60-90:left,C:91-179,..." --region top --out composed.mkv --taps-out taps.json
finish_clip.py finish --in composed.mkv --region top ...
```

A timeline item (clip frames, a take's frame i = clip frame i): `NAME:a-b` a take's own frames; `NAME@k:a-b` its frame k held over
a..b (a still stretch); `cube:FROM[@j]>TO[@k]:a-b:left|right` a cube rotation (FROM leaves, TO arrives, both at clip frame i, or
held on frame j / k: a take that ends before the cube does; the loop's last cube lands on `@0`). The output is the window as a
lossless FFV1 RGB intermediate; the taps are merged.
