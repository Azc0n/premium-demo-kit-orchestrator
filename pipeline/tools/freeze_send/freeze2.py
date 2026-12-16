# lldb: command script import freeze2.py ; freeze_toggle <autopilot.log> <outdir> <freeze_after_s>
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


def freeze_toggle(debugger, command, result, internal_dict):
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
    # 1: the overlay portal hidden -> what is left is the list copy (at 0.01) and the composer
    ev(process, '(void)[(UIView *)%s setHidden:YES]' % clip, log)
    commit_and_shot(debugger, process, out, 'b_no_overlay')
    # 2: the list copy at full opacity, overlay still hidden -> where the flying bubble really is (under the composer)
    ev(process, '(void)[(CALayer *)[(UIView *)%s layer] removeAllAnimations]' % source, log)
    ev(process, '(void)[(CALayer *)[(UIView *)%s layer] setOpacity:1.0f]' % source, log)
    commit_and_shot(debugger, process, out, 'c_list_copy_full')
    # 3: overlay back, list copy back to ~0 -> the overlay portal alone
    ev(process, '(void)[(CALayer *)[(UIView *)%s layer] setOpacity:0.0f]' % source, log)
    ev(process, '(void)[(UIView *)%s setHidden:NO]' % clip, log)
    commit_and_shot(debugger, process, out, 'd_overlay_only')
    # 4: overlay alone with the bubble's backdrop (its fill, a nested portal of the wallpaper's bubble gradient) hidden
    if backdrop:
        ev(process, '(void)[(UIView *)%s setHidden:YES]' % backdrop, log)
        commit_and_shot(debugger, process, out, 'e_overlay_no_backdrop')
        ev(process, '(void)[(UIView *)%s setHidden:NO]' % backdrop, log)
    # 5: overlay portal un-clipped
    ev(process, '(void)[(UIView *)%s setClipsToBounds:NO]' % clip, log)
    commit_and_shot(debugger, process, out, 'f_overlay_unclipped')
    log.close()
    go(debugger, process)
    print('done')


def __lldb_init_module(debugger, internal_dict):
    debugger.HandleCommand('command script add -f freeze2.freeze_toggle freeze_toggle')
