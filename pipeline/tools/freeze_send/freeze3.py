# lldb: command script import freeze3.py ; freeze_text <autopilot.log> <outdir> <freeze_after_s>
# Slows the windows to 0.02 at clip ~1.25 s (as freeze.py), freezes them (speed 0) <freeze_after_s> wall seconds after
# the flight starts, then screenshots the frozen frame with single layers toggled: which copy draws what, and where.
import lldb, time, os, subprocess, re, json
import freeze
from freeze import ev, stop, go, find_line, SLOW, UDID

FREEZE = r'''
NSArray *ws = (NSArray *)[(id)[UIApplication sharedApplication] windows];
double now = (double)CACurrentMediaTime();
for (id w in ws) {
  CALayer *l = (CALayer *)[w layer];
  double lt = (double)[l convertTime:now fromLayer:nil];
  [l setTimeOffset:lt]; [l setBeginTime:now]; [l setSpeed:0.0f];
}
(float)[(CALayer *)[(id)[ws firstObject] layer] speed];
'''


def shot(out, name):
    subprocess.run(['xcrun', 'simctl', 'io', UDID, 'screenshot', os.path.join(out, name + '.png')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def commit_and_shot(debugger, process, out, name):
    go(debugger, process)
    time.sleep(0.4)
    shot(out, name)
    stop(debugger, process)


def freeze_text(debugger, command, result, internal_dict):
    logpath, out, after = command.split()[:3]
    after = float(after)
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, 'lldb.txt'), 'w')
    process = debugger.GetSelectedTarget().GetProcess()
    go(debugger, process)
    t0 = time.time()
    while not find_line(logpath, lambda l: l.startswith('positioned')):
        if time.time() - t0 > 240:
            print('no positioned'); return
        time.sleep(0.05)
    subprocess.run(['xcrun', 'simctl', 'spawn', UDID, 'notifyutil', '-p', 'ph.telegra.demo.scriptGo'])
    is_type = lambda l: l.startswith('beat ') and '"action":"type"' in l
    while not find_line(logpath, is_type):
        if time.time() - t0 > 300:
            print('no type beat'); return
        time.sleep(0.002)
    time.sleep(0.8)
    stop(debugger, process)
    r = ev(process, SLOW % freeze.SPEED, log)
    if abs(float(r or 'nan') - freeze.SPEED) > 1e-4:
        print('slow-down failed', r); go(debugger, process); return
    go(debugger, process)
    is_flight = lambda l: l.startswith('sendTransition')
    while not find_line(logpath, is_flight):
        if time.time() - t0 > 320:
            print('no flight'); return
        time.sleep(0.002)
    tf = time.time()
    while time.time() - tf < after:
        time.sleep(0.005)
    stop(debugger, process)
    print('freeze', ev(process, FREEZE, log), 'at ft', (time.time() - tf) * freeze.SPEED)
    commit_and_shot(debugger, process, out, 'a_frozen')
    desc = ev(process, '(id)[[(id)[[UIApplication sharedApplication] windows] firstObject] recursiveDescription]', open(os.devnull, 'w'))
    open(os.path.join(out, 'tree.txt'), 'w').write(desc)
    lines = desc.splitlines()
    clip = portal = source = backdrop = None
    for i, l in enumerate(lines):
        if '<UIView:' in l and 'frame = (0 114; 402 874); clipsToBounds = YES' in l and i + 1 < len(lines) and '_UIPortalView' in lines[i + 1]:
            clip = re.search(r'0x[0-9a-f]+', l).group(0)
            portal = re.search(r'0x[0-9a-f]+', lines[i + 1]).group(0)
        if 'Display.PortalSourceView' in l and 'frame = (0 0; 0 0)' in l and source is None:
            source = re.search(r'0x[0-9a-f]+', l).group(0)
        if 'ChatMessageBubbleBackdrop-View' in l and source is not None and backdrop is None:
            backdrop = re.search(r'0x[0-9a-f]+', l).group(0)
    print('clip', clip, 'portal', portal, 'source', source, 'backdrop', backdrop)
    log.write('clip %s portal %s source %s backdrop %s\n' % (clip, portal, source, backdrop))
    if not (clip and source):
        go(debugger, process); return
    rep = txt = None
    for l in lines:
        if '_UIReplicantView' in l and rep is None:
            rep = re.search(r'0x[0-9a-f]+', l).group(0)
        if 'InteractiveTextComponent.InteractiveTextNode-View' in l and txt is None:
            txt = re.search(r'0x[0-9a-f]+', l).group(0)
    print('replicant', rep, 'text', txt)
    for name, a in (('replicant', rep), ('text', txt)):
        if not a:
            continue
        log.write('--- %s %s\n' % (name, a))
        ev(process, 'NSStringFromCGRect((CGRect)[(UIView *)%s convertRect:(CGRect)[(UIView *)%s bounds] toView:nil])' % (a, a), log)
        ev(process, '(float)[(CALayer *)[(CALayer *)[(UIView *)%s layer] presentationLayer] opacity]' % a, log)
        ev(process, '(BOOL)[(UIView *)%s isHidden]' % a, log)
        ev(process, '(id)[(CALayer *)[(UIView *)%s layer] debugDescription]' % a, log)
        ev(process, '(id)[(id)[(CALayer *)[(UIView *)%s layer] sublayers] description]' % a, log)
    # b: overlay hidden, list copy at full opacity (as before)
    ev(process, '(void)[(UIView *)%s setHidden:YES]' % clip, log)
    ev(process, '(void)[(CALayer *)[(UIView *)%s layer] removeAllAnimations]' % source, log)
    ev(process, '(void)[(CALayer *)[(UIView *)%s layer] setOpacity:1.0f]' % source, log)
    commit_and_shot(debugger, process, out, 'b_list_copy_full')
    # c: + the input field's snapshot at full opacity
    if rep:
        ev(process, '(void)[(CALayer *)[(UIView *)%s layer] removeAllAnimations]' % rep, log)
        ev(process, '(void)[(CALayer *)[(UIView *)%s layer] setOpacity:1.0f]' % rep, log)
        commit_and_shot(debugger, process, out, 'c_plus_snapshot')
        ev(process, '(void)[(CALayer *)[(UIView *)%s layer] setOpacity:0.0f]' % rep, log)
    # d: snapshot off, the bubble's own text at full opacity
    if txt:
        ev(process, '(void)[(CALayer *)[(UIView *)%s layer] removeAllAnimations]' % txt, log)
        ev(process, '(void)[(CALayer *)[(UIView *)%s layer] setOpacity:1.0f]' % txt, log)
        commit_and_shot(debugger, process, out, 'd_plus_text')
    # e: overlay back on top (list copy stays full): the overlay's picture of the same
    ev(process, '(void)[(UIView *)%s setHidden:NO]' % clip, log)
    if rep:
        ev(process, '(void)[(CALayer *)[(UIView *)%s layer] setOpacity:1.0f]' % rep, log)
    commit_and_shot(debugger, process, out, 'e_overlay_too')
    log.close()
    go(debugger, process)
    print('done')


def __lldb_init_module(debugger, internal_dict):
    debugger.HandleCommand('command script add -f freeze3.freeze_text freeze_text')
