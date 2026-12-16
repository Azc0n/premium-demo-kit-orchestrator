// Tiny deterministic timeline engine. window.seek(t) renders the frame at time t (seconds).
const E = {
  linear: x => x,
  outCubic: x => 1 - Math.pow(1 - x, 3),
  inOutCubic: x => x < .5 ? 4*x*x*x : 1 - Math.pow(-2*x + 2, 3) / 2,
  outQuint: x => 1 - Math.pow(1 - x, 5),
  inCubic: x => x*x*x,
  // iOS-like spring with slight overshoot
  spring: x => 1 - Math.exp(-6.5*x) * Math.cos(9*x) * (1 - x*0.0),
  outBack: x => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3*Math.pow(x-1,3) + c1*Math.pow(x-1,2); },
};
const clamp01 = x => Math.max(0, Math.min(1, x));
// progress of a segment [a,b] at time t, eased
function seg(t, a, b, ease = E.inOutCubic) { return ease(clamp01((t - a) / (b - a))); }
// multi-keyframe interpolation: kf(t, [[t0,v0],[t1,v1],...])
function kf(t, pts, ease = E.inOutCubic) {
  if (t <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) {
    if (t <= pts[i][0]) { const p = seg(t, pts[i-1][0], pts[i][0], ease); return pts[i-1][1] + (pts[i][1] - pts[i-1][1]) * p; }
  }
  return pts[pts.length-1][1];
}
const lerp = (a, b, p) => a + (b - a) * p;
const fmt = (n, d = 2) => n.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
