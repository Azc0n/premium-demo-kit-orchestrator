export const meta = {
  name: 'stage2-clip-briefs',
  description: 'Stage 2 of the Premium paywall remake: per-clip, per-platform implementation briefs (script, profile, staged code) for clips 03 and 05-16, each adversarially checked',
  phases: [
    { title: 'Design', detail: 'one agent per clip and platform: measure the old clip, plan every approved row, stage scripts and code' },
    { title: 'Critique', detail: 'one skeptic per clip: refute coverage, symbols, hooks and parity; fix the staged files' },
  ],
}

const P = '@PROJECT@'
const BRIEF = P + '/pipeline/review-2026-11-09/STAGE2-AGENT-BRIEF.md'

const CLIPS = [
  { n: '03', f: 'business_location', rows: '26', note: 'Row 26 is the heart: a zoom transition (the map thumbnail opens into the Location screen and closes back into it), done as a demo transition inside the app on both platforms instead of the stock modal / push. Measure the old clip precisely (the card grows from the thumbnail with rounded corners, the profile behind dims; frames ~31-50 open, ~151-168 close).' },
  { n: '05', f: 'greeting_message', rows: '32', note: 'Row 32: the dino shows "Hi" on frame 0 and at the moment of the send (playGreetingSticker frame parameter, phase-exact); Android brought in line with iOS ("Today" pill via profile datePillToday, "last seen recently", no "Good morning!" stamped 10:30 PM).' },
  { n: '06', f: 'profile_badge', rows: '33, 34', note: 'Row 33: the 3D star flies from the chat list into the chat header and back (the star model of the Premium screen; a demo effect over the real transition, both platforms). Row 34: the purple chat theme from the theme set instead of the default green.' },
  { n: '07', f: 'advanced_chat_management', rows: '35, 36', note: 'Row 35: redo as a staged in-app animation — three rows fly into "Archived Chats", the "All" tab moves to the 2nd place, and everything returns by reverse animations; the original was far better on both platforms, movement must not be crumpled, gestures must match the screen. Row 36: length 4.75 s as the original. Android also: ripples.' },
  { n: '08', f: 'business_intro', rows: '37', note: 'Row 37: the chat-to-chat change is a slide as in the original, not a cross-fade with text over text; Android: the card close is not cut off, the status bar does not change colour, the wallpaper is not over-saturated.' },
  { n: '09', f: 'business_links', rows: '38', note: 'Row 38: iOS — the message is typed to its end, no black browser page, the right screen after "Contact Tour Operator", the header animation does not rest on an empty frame; Android — "Today", no empty panel and no 48 still frames at the end.' },
  { n: '10', f: 'business_bots', rows: '39', note: 'Row 39: iOS — the album appears with an animation, no 36 still frames and no skeleton row; Android — no "Chatbot not found", the paperclip is not inside the ⋮ button.' },
  { n: '11', f: 'quick_replies', rows: '40', note: 'Row 40: 👋 waves through the whole clip; the filter collapses without show-through; Android — no jump back before the reset and no red spelling underline. Also global row 11 (the helmet photo is used for Evelyn here) and row 12 (gnocchi caption vs the spaghetti stand-in).' },
  { n: '12', f: 'todo', rows: '41', note: 'Row 41: Android — the broken frame f528; the ending and the dust on the original timing; iOS — a patterned wallpaper, emoji preloaded, pills keep their background.' },
  { n: '13', f: 'voice_to_text', rows: '42', note: 'Row 42: iOS — the bubble does not fly over the others, the duck does not twitch; Android — the "→A" button does not hang over the text, no list jump, no "Slide up to lock" hint; a ring on the microphone hold. iOS additionally: the delivered take is lost, the clip must be re-recorded anyway.' },
  { n: '14', f: 'ai_compose', rows: '43', note: 'Row 43: the text streams word by word and the corrections come one after another, a burst around ✨, holds as in the original.' },
  { n: '15', f: 'animated_emoji', rows: '44, 45', note: 'Row 44: iOS is re-made from scratch (rings were 50-60 frames late, 😱 is not inserted, the keyboard vanishes in one frame, an empty chat during the rewind). Row 45: Android — the rewind in the right order, no pending clocks on the bubbles.' },
  { n: '16', f: 'effects', rows: '46', note: 'Row 46: a final hold before the seam; Android — the effect panel opens smoothly and is not empty; iOS — no dropped frames, 🦄 does not fly off the edge.' },
]

const DESIGN_SCHEMA = {
  type: 'object',
  properties: {
    feature: { type: 'string' },
    platform: { type: 'string' },
    briefPath: { type: 'string' },
    hooksCheck: { type: 'string', description: 'last line printed by stage2_apply.py --check, or "no hooks" if nothing is staged' },
    rows: { type: 'array', items: { type: 'object', properties: { item: { type: 'string' }, covered: { type: 'boolean' }, how: { type: 'string' } }, required: ['item', 'covered', 'how'] } },
    needsAppCode: { type: 'boolean' },
    newFiles: { type: 'array', items: { type: 'string' } },
    editsCount: { type: 'integer' },
    risks: { type: 'array', items: { type: 'string' } },
    notRequested: { type: 'array', items: { type: 'string' } },
    summary: { type: 'string' },
  },
  required: ['feature', 'platform', 'briefPath', 'hooksCheck', 'rows', 'needsAppCode', 'risks', 'summary'],
}

const CRITIC_SCHEMA = {
  type: 'object',
  properties: {
    feature: { type: 'string' },
    verdict: { type: 'string', enum: ['ready', 'ready-with-risks', 'not-ready'] },
    fixed: { type: 'array', items: { type: 'string' } },
    unresolved: { type: 'array', items: { type: 'object', properties: { platform: { type: 'string' }, severity: { type: 'string', enum: ['blocker', 'major', 'minor'] }, issue: { type: 'string' } }, required: ['platform', 'severity', 'issue'] } },
    parity: { type: 'array', items: { type: 'string' } },
    checkIos: { type: 'string' },
    checkAndroid: { type: 'string' },
    summary: { type: 'string' },
  },
  required: ['feature', 'verdict', 'fixed', 'unresolved', 'summary'],
}

function designPrompt(c, platform) {
  const cur = platform === 'ios'
    ? `${P}/review-2026-11-13/${c.n}_${c.f}.ios.mp4`
    : `${P}/review-2026-11-05/${c.n}_${c.f}.android.mp4`
  return `You prepare stage 2 of the Telegram Premium paywall clip remake for ONE clip on ONE platform.

FIRST read the briefing, completely: ${BRIEF}
It defines the sources of truth, the hard rules (you are read-only outside your staging folder; no devices, builds, takes or git), the deliverables and their formats, and the mechanisms that already exist.

Your clip: ${c.n} ${c.f}. Platform: ${platform}.
Approved DECISIONS rows specific to this clip: ${c.rows} (read them in ${P}/pipeline/review-2026-11-09/DECISIONS.md), plus every global row 1-17 that applies.
Coordinator's note: ${c.note}

Material: old clip ${P}/premium_promo_videos/${platform}/${c.f}.mp4 ; current delivery ${cur} ; review ${P}/pipeline/review-2026-11-09/EDITS.md (section "## ${c.f}") and ${P}/pipeline/review-2026-11-09/${c.f}.md ; the clip folder ${P}/pipeline/clips/${c.f}/ (plan.md, NOTES.${platform}.md, scripts, profile, assets).

Do the work in this order:
1. Read the review section, the DECISIONS rows, USER-REMARKS.md, the clip's NOTES.${platform}.md, its script and profile.
2. Extract frames of the old clip and of the current delivery around every beat that a row touches (ffmpeg into your staging folder's frames/), LOOK at them, and measure what matters (onsets, durations, travel, curves) on the old clip.
3. Read the app code you will rely on (the demo engine and the product code of the screens involved). Decide, row by row, the smallest change that gives the old clip's look with the real UI: a script / profile change if the engine can already do it, otherwise new demo code behind the demo flags.
4. Stage everything under ${P}/pipeline/stage2/${c.f}/${platform}/ : BRIEF.md, the complete proposed script.json / profile.json if they change, new source files under src/, hooks.json. Run ${P}/pipeline/.venv/bin/python ${P}/pipeline/tools/stage2_apply.py ${c.f} ${platform} --check and fix what it reports.
5. Re-read your BRIEF.md as the coordinator would: can it be executed without asking you anything? Is every row answered with a concrete change and a concrete check on the take?

Be exact rather than broad: quote file:line for every symbol you call, write complete compilable code (you cannot compile — verify each API by reading its declaration), and keep changes behind the demo flags. Do not add improvements that no DECISIONS row asks for; list them under "Not requested".

Return the structured summary (it goes to the coordinator, not to the owner).`
}

function criticPrompt(c, designs) {
  const ios = designs.find((d) => d && d.platform === 'ios'), android = designs.find((d) => d && d.platform === 'android')
  const skip = (pl) => !(c.platforms || ['ios', 'android']).includes(pl)
  return `You are the skeptic for stage-2 proposals of clip ${c.n} ${c.f} (Telegram Premium paywall remake). Two agents staged one proposal per platform; your job is to REFUTE them before the coordinator spends builds and takes on them, and to repair what you can.

FIRST read the briefing: ${BRIEF}
Then the proposals: ${P}/pipeline/stage2/${c.f}/ios/ and ${P}/pipeline/stage2/${c.f}/android/ (BRIEF.md, hooks.json, src/, proposed script.json / profile.json).
Designers' own summaries (do not trust them):
iOS: ${skip('ios') ? 'NOT PART OF THIS RUN (done earlier by the coordinator) — do not review or change that platform; use it only for the parity check.' : ios ? JSON.stringify(ios) : 'THE iOS DESIGNER RETURNED NOTHING — check whether a folder exists; if not, say so as a blocker.'}
Android: ${skip('android') ? 'NOT PART OF THIS RUN (staged and applied earlier by the coordinator; the delivered state is described in the clip\'s NOTES.android.md "Stage 2" section) — do not review or change that platform; use it only for the parity check.' : android ? JSON.stringify(android) : 'THE ANDROID DESIGNER RETURNED NOTHING — check whether a folder exists; if not, say so as a blocker.'}

Approved rows of this clip: ${c.rows} in ${P}/pipeline/review-2026-11-09/DECISIONS.md, plus the global rows 1-17. Coordinator's note: ${c.note}

Check, with evidence, for EACH platform:
1. Coverage: every DECISIONS row of the clip and every applicable global row has a concrete change AND a concrete check; nothing is "to be decided". Nothing unrequested slipped into the plan (it belongs under "Not requested").
2. Faithfulness to the old clip: extract the old clip's frames yourself around the key beats (${P}/premium_promo_videos/<platform>/${c.f}.mp4) and compare with the brief's choreography table — are the measured onsets, durations and curves right? Would the planned result look like the old clip?
3. Code: run ${P}/pipeline/.venv/bin/python ${P}/pipeline/tools/stage2_apply.py ${c.f} <platform> --check. For every symbol the new code or an edit uses, open its declaration and confirm name, signature, access level, module / import (Swift: is the module a dependency of TelegramUI's BUILD? Java: package, visibility). Look for: wrong coordinate spaces, animations given real instead of clip milliseconds on Android, missing main-thread hops, retained closures, hidden views that are recycled, demo code that runs outside the demo flags, edits inside TelegramCore.
4. Scripts and profiles: valid JSON; every key and command name is actually parsed by the engine (grep the parser) or is added by the staged code; beat times form a consistent timeline; rings only on real touches; the loop returns to frame 0 by the app's own animation.
5. Parity: the two platforms tell the same story with the same timing, differing only where the platforms differ.

Repair what you can directly in the staged files (never in the app trees or the clip's live files), re-run --check, and append a section "## Critic" to each BRIEF.md listing what you changed and what is still open. Default to distrust: an issue you could not disprove is unresolved.

Return the structured verdict.`
}

// args.only = [{n: '06', platforms: ['ios', 'android']}, {n: '09', platforms: ['ios']}] limits the run to those clips and
// platforms (the rest of wave 1 is done or staged); args.note is added to every clip's coordinator note.
const ONLY = (args && args.only) || null
const EXTRA = (args && args.note) ? ' ' + args.note : ''
const WORK = (ONLY
  ? ONLY.map((o) => { const c = CLIPS.find((x) => x.n === o.n); return c ? { ...c, platforms: o.platforms || ['ios', 'android'] } : null }).filter(Boolean)
  : CLIPS.map((c) => ({ ...c, platforms: ['ios', 'android'] }))
).map((c) => ({ ...c, note: c.note + EXTRA }))

const results = await pipeline(
  WORK,
  (c) => parallel(c.platforms.map((platform) => () =>
    agent(designPrompt(c, platform), { label: `design:${c.n}_${c.f}:${platform}`, phase: 'Design', schema: DESIGN_SCHEMA })
      .then((d) => (d ? { ...d, platform } : null)))),
  (designs, c) => agent(criticPrompt(c, designs.filter(Boolean)), { label: `critic:${c.n}_${c.f}`, phase: 'Critique', schema: CRITIC_SCHEMA })
    .then((critic) => ({ clip: `${c.n}_${c.f}`, designs: designs.filter(Boolean), critic })),
)

const CLIPS_RUN = WORK
const done = results.filter(Boolean)
log(`${done.length}/${CLIPS_RUN.length} clips briefed; verdicts: ` + done.map((r) => `${r.clip}=${r.critic ? r.critic.verdict : 'no critic'}`).join(', '))
return done.map((r) => ({
  clip: r.clip,
  verdict: r.critic ? r.critic.verdict : 'no critic',
  unresolved: r.critic ? r.critic.unresolved : [],
  fixed: r.critic ? r.critic.fixed : [],
  parity: r.critic ? r.critic.parity : [],
  criticSummary: r.critic ? r.critic.summary : '',
  designs: (r.designs || []).map((d) => ({ platform: d.platform, summary: d.summary, needsAppCode: d.needsAppCode, risks: d.risks, notRequested: d.notRequested, hooksCheck: d.hooksCheck })),
}))
