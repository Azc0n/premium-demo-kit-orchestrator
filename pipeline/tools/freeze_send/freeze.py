# lldb: command script import freeze.py ; then: freeze_send <autopilot.log> <outdir>
# Slows the app's windows to speed 0.02 (time-continuous) right at the recorded pass's "tap composer.send" beat,
# screenshots the slowed flight, dumps the portal views mid-flight.
import lldb, time, os, subprocess, re, json

UDID = '49119614-B083-47F3-A2D2-D0091AE51978'
SPEED = 0.02


def opts():
    o = lldb.SBExpressionOptions()
    o.SetLanguage(lldb.eLanguageTypeObjC)
    o.SetTimeoutInMicroSeconds(15 * 1000 * 1000)
    o.SetTryAllThreads(True)
    o.SetUnwindOnError(True)
    o.SetIgnoreBreakpoints(True)
    return o


def frame0(process):
    t = process.GetThreadAtIndex(0)
    process.SetSelectedThread(t)
    return t.GetFrameAtIndex(0)


def ev(process, expr, log):
    v = frame0(process).EvaluateExpression(expr, opts())
    err = v.GetError()
    s = v.GetObjectDescription() or v.GetValue() or v.GetSummary() or ''
    if err and err.Fail():
        s = 'ERROR ' + str(err)
    log.write('>>> %s\n%s\n' % (expr.strip()[:300], s))
    log.flush()
    return s


def find_line(path, pred):
    try:
        with open(path, 'rb') as f:
            for line in f.read().decode('utf-8', 'replace').splitlines():
                if pred(line):
                    return line
    except FileNotFoundError:
        pass
    return None


def stop(debugger, process):
    debugger.SetAsync(False)
    process.Stop()
    for _ in range(500):
        if process.GetState() == lldb.eStateStopped:
            return True
        time.sleep(0.002)
    return process.GetState() == lldb.eStateStopped


def go(debugger, process):
    debugger.SetAsync(True)
    process.Continue()


SLOW = r'''
NSArray *ws = (NSArray *)[(id)[UIApplication sharedApplication] windows];
double now = (double)CACurrentMediaTime();
for (id w in ws) {
  CALayer *l = (CALayer *)[w layer];
  double lt = (double)[l convertTime:now fromLayer:nil];
  [l setTimeOffset:lt]; [l setBeginTime:now]; [l setSpeed:%sf];
}
(float)[(CALayer *)[(id)[ws firstObject] layer] speed];
'''


def freeze_send(debugger, command, result, internal_dict):
    logpath, out = command.split()[:2]
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, 'lldb.txt'), 'w')
    target = debugger.GetSelectedTarget()
    process = target.GetProcess()
    marks = {}
    ev(process, '@import UIKit', log)
    ev(process, '@import QuartzCore', log)
    go(debugger, process)
    t0 = time.time()
    while not find_line(logpath, lambda l: l.startswith('positioned')):
        if time.time() - t0 > 240:
            print('no positioned'); return
        time.sleep(0.05)
    subprocess.run(['xcrun', 'simctl', 'spawn', UDID, 'notifyutil', '-p', 'ph.telegra.demo.scriptGo'])
    marks['go'] = time.time()
    # the slow-down goes on 0.8 s after the type beat (clip 1.25 s): the roll-in has landed (~1.01 s), the send tap
    # (1.45 s) and everything after it run on the slowed clock
    is_type = lambda l: l.startswith('beat ') and '"action":"type"' in l
    while not find_line(logpath, is_type):
        if time.time() - t0 > 300:
            print('no type beat'); return
        time.sleep(0.002)
    marks['typeLine'] = time.time()
    time.sleep(0.8)
    stop(debugger, process)
    marks['stopped'] = time.time()
    is_flight = lambda l: l.startswith('sendTransition')
    marks['flightBeforeSlow'] = bool(find_line(logpath, is_flight))
    r = ev(process, SLOW % SPEED, log)
    print(r)
    try:
        ok = abs(float(r) - SPEED) < 1e-4
    except ValueError:
        ok = False
    if not ok:
        print('slow-down failed'); go(debugger, process); return
    go(debugger, process)
    marks['slowed'] = time.time()
    shots = []
    dumped = False
    flight = None
    while time.time() - marks['slowed'] < 26:
        if flight is None and find_line(logpath, is_flight):
            flight = marks['flightLine'] = time.time()
        now = time.time()
        name = 'shot_%05.2f.png' % (now - marks['slowed'])
        subprocess.run(['xcrun', 'simctl', 'io', UDID, 'screenshot', os.path.join(out, name)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shots.append({'file': name, 't': now, 'flightT': ((now - flight) * SPEED) if flight else None})
        if flight and not dumped and time.time() - flight > 1.5:
            stop(debugger, process)
            marks['dumpStop'] = time.time()
            desc = ev(process, '(id)[[(id)[[UIApplication sharedApplication] windows] firstObject] recursiveDescription]', open(os.devnull, 'w'))
            open(os.path.join(out, 'tree.txt'), 'w').write(desc)
            inspect(process, desc, log)
            go(debugger, process)
            marks['dumpGo'] = time.time()
            dumped = True
    json.dump({'marks': marks, 'shots': shots}, open(os.path.join(out, 'shots.json'), 'w'), indent=1)
    stop(debugger, process)
    log.close()
    print('done', marks)


def inspect(process, desc, log):
    lines = desc.splitlines()
    addr = lambda l: re.search(r'0x[0-9a-f]+', l).group(0)
    num = lambda e: ev(process, e, log)
    for i, l in enumerate(lines):
        if '_UIPortalView' not in l and 'PortalSourceView' not in l:
            continue
        a = addr(l)
        v = '((UIView *)%s)' % a
        log.write('\n=== %d: %s\n' % (i, l.strip()[:300]))
        num('NSStringFromCGRect((CGRect)[%s convertRect:(CGRect)[%s bounds] toView:nil])' % (v, v))
        num('(float)[(CALayer *)[(CALayer *)[%s layer] presentationLayer] opacity]' % v)
        num('(id)[(CALayer *)[%s layer] animationKeys]' % v)
        if '_UIPortalView' in l:
            num('(id)[%s valueForKey:@"sourceView"]' % v)
            num('(id)[(id)[%s valueForKey:@"sourceView"] superview]' % v)
        # ancestors, one description each
        x = a
        for depth in range(40):
            sup = num('(id)[(UIView *)%s superview]' % x)
            m = re.search(r'0x[0-9a-f]+', sup or '')
            if not m:
                break
            x = m.group(0)
            num('NSStringFromCGRect((CGRect)[(UIView *)%s convertRect:(CGRect)[(UIView *)%s bounds] toView:nil])' % (x, x))
            num('(float)[(CALayer *)[(CALayer *)[(UIView *)%s layer] presentationLayer] opacity]' % x)
            num('(BOOL)[(UIView *)%s clipsToBounds]' % x)
        log.write('--- siblings of each ancestor two levels up\n')
        c = num('(id)[(id)[(UIView *)%s superview] superview]' % a)
        m = re.search(r'0x[0-9a-f]+', c or '')
        if m:
            num('(id)[(id)[(UIView *)%s superview] subviews]' % m.group(0))


def __lldb_init_module(debugger, internal_dict):
    debugger.HandleCommand('command script add -f freeze.freeze_send freeze_send')
