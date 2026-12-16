# promo-demo

Compositor and helpers for promo clips made from the real app in the offline demo mode. The full
guide is [`docs/promo-demos.md`](../../docs/promo-demos.md); `wallet-demo-video/` is a complete example.

```
npm i                                   # puppeteer-core (uses the installed Google Chrome) + ffmpeg-static
./setup_simulator.sh "iPhone 18 Pro"    # once; prints the UDID → export DEMO_UDID=…
./relaunch.sh install [--profile p.json] [--strings ru.strings]
./record.sh start take.mp4 … ./record.sh stop
python3 changes.py take.mp4             # moments the screen changes → tap times for config.js
node render.js <clip dir> --preview 2,5 # layout check → preview_*.png
node render.js <clip dir>               # 1200 frames + <clip dir>/<CONFIG.output>
```

A clip directory holds `config.js`, the bezel PNG the preset names (`bezel.png`), and `recframes/`
(the take at 60 fps: `ffmpeg -i take.mp4 -vf fps=60 recframes/f%05d.png`).

`CONFIG.screenOnly: true` renders just the phone screen (the preset's hole size, e.g. 1206×2622) with no
mesh background and no bezel; tap markers and the loop seam still apply. Used for the QR generator clip
(`qr-studio/clip/config.js`).
