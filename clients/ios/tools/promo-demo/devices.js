// Device bezel presets for composite.html.
//
// Every preset describes one PNG from "PNG Device Bezels" (project folder, see docs/promo-demos.md):
//   bezel   — the PNG, relative to the project directory of the clip (copy it there) or absolute
//   canvas  — size of the PNG
//   hole    — the transparent screen area inside the PNG (where the recording goes)
//   radius  — corner radius of the screen, in PNG pixels
//   ptScale — recording pixels per UI point (taps in a config are given in points)
// The hole was measured from the PNG alpha channel (tools/promo-demo/measure_bezel.py).
const DEVICES = {
  // iOS. Recording: `xcrun simctl io <udid> recordVideo` → 1206×2622 (iPhone 17 Pro / 18 Pro), 402×874 pt.
  iphone18pro: { bezel: 'bezel.png', canvas: [1350, 2760], hole: [72, 69, 1206, 2622], radius: 186, ptScale: 3 },
  iphone17pro: { bezel: 'bezel.png', canvas: [1350, 2760], hole: [72, 69, 1206, 2622], radius: 186, ptScale: 3 },
  // iPhone Air: 1260×2736 px recording.
  iphoneair:   { bezel: 'bezel.png', canvas: [1380, 2880], hole: [60, 72, 1260, 2736], radius: 188, ptScale: 3 },
  // Android. Recording: `adb exec-out screenrecord` / scrcpy at native resolution.
  // Pixel 10 Pro: 1206×2688 px, 402×896 dp. The PNG has transparent padding (3000×3000 canvas).
  pixel10pro:  { bezel: 'bezel.png', canvas: [3000, 3000], hole: [897, 156, 1206, 2688], radius: 170, ptScale: 3 },
  // Galaxy S25: the PNG is sized for a 1068×2306 recording (scale the 1080×2340 screen capture to it).
  galaxys25:   { bezel: 'bezel.png', canvas: [3000, 3000], hole: [966, 347, 1068, 2306], radius: 109, ptScale: 2.967 },
};
if (typeof module !== 'undefined') module.exports = DEVICES;
