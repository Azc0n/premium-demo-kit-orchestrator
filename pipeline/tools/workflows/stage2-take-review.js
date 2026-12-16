export const meta = {
  name: 'stage2-take-review',
  description: 'Independent frame-by-frame review of delivered stage-2 clips: three lenses per file, every finding adversarially verified',
  phases: [
    { title: 'Review', detail: 'three reviewers per file: approved rows, motion vs the old clip, visual defects' },
    { title: 'Verify', detail: 'one skeptic per finding tries to refute it on the frames' },
  ],
}

const P = '@PROJECT@'
const BRIEF = P + '/pipeline/review-2026-11-09/STAGE2-AGENT-BRIEF.md'
const items = (args && args.items) || []

const FINDINGS = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          frames: { type: 'string', description: 'e.g. "f44-f52" (0-based frame numbers of the delivered file)' },
          severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
          row: { type: 'string', description: 'DECISIONS row number it violates, or "" if none' },
          what: { type: 'string' },
          evidence: { type: 'string', description: 'what you measured or saw, with the path of the frame image you looked at' },
          fix: { type: 'string' },
        },
        required: ['frames', 'severity', 'what', 'evidence'],
      },
    },
    rowsChecked: { type: 'array', items: { type: 'object', properties: { row: { type: 'string' }, ok: { type: 'boolean' }, note: { type: 'string' } }, required: ['row', 'ok'] } },
    summary: { type: 'string' },
  },
  required: ['findings', 'summary'],
}

const VERDICT = {
  type: 'object',
  properties: {
    real: { type: 'boolean' },
    severity: { type: 'string', enum: ['blocker', 'major', 'minor', 'none'] },
    reason: { type: 'string' },
  },
  required: ['real', 'severity', 'reason'],
}

const LENSES = [
  { key: 'rows', prompt: 'LENS = the approved rows. For every DECISIONS row of this clip and every global row 1-17 that applies to it, decide on the frames whether the delivered file fulfils it. Report each row in rowsChecked, and every violation as a finding. Also check that nothing listed in the stage-2 notes as done is in fact missing.' },
  { key: 'motion', prompt: 'LENS = motion and timing against the OLD clip. Extract every frame around each beat of both files, measure onsets, durations and the shape of the motion (ease, overshoot, stops), look for holds (a repeated picture inside a motion), jumps, one-frame flashes, anything that pops instead of animating, and check the loop: the last frames flow into the first without a visible step (phase of any looping sticker or emoji included). Report what a careful viewer would notice at 1x and at frame-by-frame scrubbing.' },
  { key: 'visual', prompt: 'LENS = visual defects. Go through the WHOLE file (every 5th frame, and every frame around changes) at full resolution in crops: status bar (iOS: time, 4 cellular bars, Wi-Fi, battery, Dynamic Island; Android: 10:30, Wi-Fi, battery, no camera cutout, no rounded corner masks), clipped or overlapping text, content under bars or cut by the window edge, empty or placeholder UI, wrong or contradictory content (times, names, captions, avatars), tap rings (present on every real touch, centred, timed with the reaction; absent otherwise), compression or compositing artefacts.' },
]

function reviewPrompt(it, lens) {
  return `You are an independent reviewer of ONE delivered video of the Telegram Premium paywall remake (stage 2). You did not make it; assume it has defects and find them. Be concrete: frame numbers, measurements, the image you looked at.

Read first: ${BRIEF} (project map and the global rows; you only analyse — no devices, builds or edits outside your review folder).
File under review: ${it.file} (780x1170, 60 fps). Clip ${it.n} ${it.feature}, platform ${it.platform}.
Old clip (reference): ${P}/premium_promo_videos/${it.platform}/${it.feature}.mp4 (720x1070, 60 fps).
Approved rows of this clip: ${it.rows} in ${P}/pipeline/review-2026-11-09/DECISIONS.md; the owner's own remarks: ${P}/pipeline/review-2026-11-09/USER-REMARKS.md; what the first version was criticised for: ${P}/pipeline/review-2026-11-09/EDITS.md (section "## ${it.feature}"); what stage 2 claims to have done: the "Stage 2" section of ${P}/pipeline/clips/${it.feature}/NOTES.${it.platform}.md.
${it.note ? 'Coordinator note: ' + it.note : ''}

${lens.prompt}

Work with ffmpeg / ffprobe and ${P}/pipeline/.venv/bin/python (numpy, Pillow); write frames and crops under ${P}/pipeline/stage2/${it.feature}/review-${it.platform}/${lens.key}/ and LOOK at them with the Read tool before claiming anything. Stand-in content that the notes list as waiting for the owner's files (global row 17) is not a defect; everything else is. Do not report taste; report what contradicts a row, the old clip's choreography, or plain correctness. An empty findings list is a valid answer only if you really looked at every part.`
}

function verifyPrompt(it, f) {
  return `A reviewer claims a defect in a delivered video. Try to REFUTE the claim by looking at the frames yourself; default to real=false unless you can see it.

File: ${it.file} (clip ${it.n} ${it.feature}, ${it.platform}; 780x1170, 60 fps). Old clip for reference: ${P}/premium_promo_videos/${it.platform}/${it.feature}.mp4. Rows: ${P}/pipeline/review-2026-11-09/DECISIONS.md (clip rows ${it.rows} and global rows 1-17). Stand-ins waiting for the owner's files are not defects (row 17); see the "Stage 2" section of ${P}/pipeline/clips/${it.feature}/NOTES.${it.platform}.md.

Claim (${f.severity}, frames ${f.frames}${f.row ? ', row ' + f.row : ''}): ${f.what}
Reviewer's evidence: ${f.evidence}

Extract the frames in question (ffmpeg; write under ${P}/pipeline/stage2/${it.feature}/review-${it.platform}/verify/), look at them at full resolution, measure if the claim is about timing. Answer: is it real, how severe for a viewer of a looping promo clip, and why.`
}

const out = await pipeline(
  items,
  (it) => parallel(LENSES.map((lens) => () =>
    agent(reviewPrompt(it, lens), { label: `review:${it.n}_${it.feature}:${it.platform}:${lens.key}`, phase: 'Review', schema: FINDINGS })
      .then((r) => (r ? { lens: lens.key, ...r } : null)))),
  async (reviews, it) => {
    const ok = reviews.filter(Boolean)
    const all = ok.flatMap((r) => (r.findings || []).map((f) => ({ ...f, lens: r.lens })))
    const order = { blocker: 0, major: 1, minor: 2 }
    all.sort((a, b) => order[a.severity] - order[b.severity])
    const CAP = 16
    if (all.length > CAP) log(`${it.n}_${it.feature} ${it.platform}: ${all.length} findings, verifying the ${CAP} most severe; the rest are returned unverified`)
    const checked = await parallel(all.slice(0, CAP).map((f) => () =>
      agent(verifyPrompt(it, f), { label: `verify:${it.n}:${it.platform}:${f.frames}`, phase: 'Verify', schema: VERDICT })
        .then((v) => ({ ...f, verdict: v }))))
    return {
      file: it.file,
      clip: `${it.n}_${it.feature}`,
      platform: it.platform,
      lensesRun: ok.map((r) => r.lens),
      rowsChecked: ok.flatMap((r) => r.rowsChecked || []),
      confirmed: checked.filter(Boolean).filter((f) => f.verdict && f.verdict.real).map((f) => ({ frames: f.frames, severity: f.verdict.severity, row: f.row || '', what: f.what, fix: f.fix || '', lens: f.lens, why: f.verdict.reason })),
      refuted: checked.filter(Boolean).filter((f) => f.verdict && !f.verdict.real).map((f) => ({ frames: f.frames, what: f.what, why: f.verdict.reason })),
      unverified: all.slice(CAP).map((f) => ({ frames: f.frames, severity: f.severity, what: f.what })),
      summaries: ok.map((r) => `${r.lens}: ${r.summary}`),
    }
  },
)
return out.filter(Boolean)
