"""Real Pixel AVD capture with persistent language-aware device and per-take witnesses."""
import json, os, time, subprocess, sys, datetime, re, shutil
from pathlib import Path
from stage import *
sys.path.insert(0,str(CUR))
import recorder_adapter as rec

class Session:
    def __init__(self,port):
        self.port=port
        self.d=rec.Device('emulator-'+str(port))
        self.d.logcat=lambda:subprocess.check_output(['adb','-s',self.d.serial,'logcat','-d','-s','PromoDemo']).decode('utf-8','replace')
        self.verified()
        self.gallery=False
        self.clock=None
        self.size=None

    def verified(self):
        pid=read(WORK/'workers'/f'{self.port}.pid')
        assert isinstance(pid,int) and 5554<=self.port<=5598 and not self.port%2
        cmd=subprocess.check_output(['ps','-p',str(pid),'-o','command='],text=True)
        if not re.search(r'qemu-system-.* -avd pixel-paywall -read-only .* -port '+str(self.port)+r'\s*$',cmd):
            raise RuntimeError('Not the queue’s disposable emulator')
        if self.d.adb('emu','avd','name',capture=True).splitlines()[0].strip()!='pixel-paywall':
            raise RuntimeError('Wrong AVD')

    def shell(self,cmd):
        return self.d.shell(cmd,capture=True)

    def wait_event(self,needle,timeout,poll=.3):
        # Consume the emulator event stream once. Forking a new adb client
        # every 300 ms from the capture process interrupts the SDK gRPC
        # threads, especially when several AVDs are running simultaneously.
        started=time.monotonic()
        try:
            output=subprocess.run(['adb','-s',self.d.serial,'logcat','-e',needle,'-m1','-s','PromoDemo'],
                                  capture_output=True,timeout=timeout,check=False)
        except subprocess.TimeoutExpired:
            return needle in self.d.logcat()
        if output.returncode==0 and needle.encode() in output.stdout:return True
        return self.d.wait_for_logcat(needle,timeout=max(.25,timeout-(time.monotonic()-started)),poll=poll)

    def prepare(self):
        d=self.d
        rec.ensure_no_decorations(d)
        self.shell('''settings put global sysui_demo_allowed 1
settings put global auto_time 0
settings put global auto_time_zone 0
setprop persist.sys.timezone Asia/Dubai
setprop debug.tg.promo_demo_network fast
settings put system screen_off_timeout 1800000
svc wifi disable
svc data disable
device_config put privacy camera_mic_icons_enabled false
device_config put privacy location_indicators_enabled false
for p in POST_NOTIFICATIONS READ_MEDIA_IMAGES READ_MEDIA_VIDEO READ_MEDIA_AUDIO CAMERA READ_CONTACTS RECORD_AUDIO; do pm grant org.telegram.messenger.beta android.permission.$p 2>/dev/null || true;done''')
        rec.redo_status_bar(d,{'clock':{'time':'10:30 AM'}})
        self.size=self.shell('wm size').strip().split()[-1]

    def transfer(self,folder,name):
        d=self.d
        self.shell('am force-stop '+rec.PKG+'; rm -rf /data/local/tmp/pw14; mkdir -p /data/local/tmp/pw14')
        d.adb('push',str(folder),'/data/local/tmp/pw14/',capture=True)
        self.shell('''chmod -R a+rX /data/local/tmp/pw14
run-as org.telegram.messenger.beta rm -rf files/promo-demo
run-as org.telegram.messenger.beta mkdir -p files
run-as org.telegram.messenger.beta cp -R /data/local/tmp/pw14 files/promo-demo''')
        dim='1206x2262' if name=='effects' else '1206x1884' if name in ('wallpapers','todo') else '1206x2622'
        if self.size!=dim:
            self.shell('wm size '+('reset' if dim=='1206x2622' else dim))
            self.size=dim
            time.sleep(1)
        if not self.gallery and name in ('wallpapers','todo'):
            subprocess.run(['bash',str(CUR/'gallery.sh'),str(self.port)],env=dict(os.environ,P=str(ROOT/'.local/current'),W=str(CUR)),check=True)
            self.gallery=True

    def setup(self,name,file,pf):
        clock=pf.get('clock',{})
        ts=pf['capture']['timeScale']
        t=clock.get('time','10:30 PM')
        dt=datetime.datetime.strptime(clock.get('date','2026-11-03')+' '+t, '%Y-%m-%d %I:%M %p' if t.endswith(('AM','PM')) else '%Y-%m-%d %H:%M')
        moment=dt.strftime('%m%d%H%M%Y.%S')
        zone=clock.get('timezone','Asia/Dubai')
        fmt=clock['hourFormat']
        if not re.fullmatch(r'[A-Za-z_+-]+(/[A-Za-z_+-]+)*',zone):raise ValueError(zone)
        assert fmt in ('12','24')
        self.shell(f'''am force-stop {rec.PKG}
setprop debug.tg.promo_demo {name}/{file}
setprop debug.tg.promo_demo_timescale {ts}
settings put system time_12_24 {fmt}
setprop persist.sys.timezone {zone}
date {moment}
for v in window_animation_scale transition_animation_scale animator_duration_scale; do settings put global $v {ts};done
am broadcast -a com.android.systemui.demo -e command clock -e hhmm {dt.strftime('%H%M')}''')
        self.hhmm=dt.strftime('%H%M')

    def settle_status(self):
        """Re-enter SystemUI's demo mode until the bar has one Wi-Fi icon."""
        import status_icons
        for attempt in range(4):
            if not status_icons.on_screen(self.d.serial):return
            print('duplicated status icon, demo mode restarted',attempt+1,flush=True)
            rec.redo_status_bar(self.d,{'clock':{'time':'10:30 AM'}})
            self.shell('am broadcast -a com.android.systemui.demo -e command clock -e hhmm '+self.hhmm)
            time.sleep(1)
        raise RuntimeError('duplicated status icon')

    def one(self,folder,code,name,variant,file,out):
        tstart=time.monotonic()
        d=self.d
        pf=read(folder/file)
        sc=read(folder/pf['script'])
        ts=pf['capture']['timeScale']
        if name=='last_seen':
            # A full-height settings page stops the RecyclerView early on
            # compact translations. Constrain only the filmed settings pass.
            dim='1206x2064' if variant=='A' else '1206x2622'
            if self.size!=dim:
                self.shell('wm size '+('reset' if dim=='1206x2622' else dim))
                self.size=dim
                time.sleep(1.)
        self.setup(name,file,pf)
        d.adb('logcat','-c')
        d.shell('am','start','-W','-n',f'{rec.PKG}/{rec.ACTIVITY}','--es','demo',name,capture=True)
        if not self.wait_event('seeded',timeout=18,poll=.18):
            raise RuntimeError('no seeding')
        time.sleep(.75)
        d.command('script',{'stage':'prepare'})
        duration=ts*(sc['duration']+sc['lead']+sc.get('tail',.5))
        if not self.wait_event('"event":"ready"',timeout=40+(duration+5*ts)*sc.get('warmup',False)):
            raise RuntimeError('no ready event')
        preparation=d.logcat()
        prep_errors=rec.errors_in(rec.script_lines(preparation))
        if prep_errors:raise RuntimeError(str(prep_errors))
        self.settle_status()
        print('ready',name,variant,round(time.monotonic()-tstart,2),flush=True)
        stem=out/f'{name}.android.en{variant}'
        raw=str(stem)+'.raw.webm'
        # The AVD still renders 1206×2622. Capture at exact 2x logical display
        # resolution so simultaneous VP9 encoders have spare exposure budget.
        if Path(raw).exists():raise RuntimeError('refusing to replace a take')
        if 'Application Not Responding' in self.shell('dumpsys window windows | grep mCurrentFocus || true'):
            raise RuntimeError('unresponsive AVD')
        live=None
        if os.environ.get('PIXEL_STREAM')=='1' or (WORK/'workers'/f'{self.port}.stream').exists():
            import stream, importlib
            importlib.reload(stream)
            live=stream.Take(self.port,sc,stem,ts,name)
        else:
            reply=d.adb('emu','screenrecord','start','--size','804x1748','--fps','60','--bit-rate','10M','--time-limit','600',raw,capture=True)
            if 'OK' not in reply:raise RuntimeError(reply)
        t0=time.monotonic()
        try:
            time.sleep(1.04)
            go=time.monotonic()
            d.command('script',{'stage':'go'})
            if not self.wait_event('"event":"done"',timeout=duration+19,poll=.3):
                raise RuntimeError('missing done')
            time.sleep(.22)
        finally:
            if live is not None:live.close()
            else:d.adb('emu','screenrecord','stop',capture=True)
        log=d.logcat()
        text=d.read_app_file('files/promo-demo/out/autopilot.log') or ''
        Path(str(stem)+'.log').write_text(text+'\n'+log)
        lines=[row for row in (rec.script_lines(text) or rec.script_lines(log)) if not row.get('warmup')]
        errors=rec.errors_in(lines)
        if errors:raise RuntimeError(str(errors))
        taps=json.loads(d.read_app_file('files/promo-demo/out/taps.json'))
        if sc.get('idleFrames'):
            for gesture in taps['taps']:gesture['t']=round(gesture['t']+sc['idleFrames']/60.,4)
        if 'skipFrames' in sc:
            first,length=sc['skipFrames']
            for gesture in taps['taps']:
                if gesture['t']*60>first:
                    gesture['t']=round(gesture['t']-length/60.,5)
        save(Path(str(stem)+'.taps.json'),taps)
        stamp=next(l for l in lines if l.get('event')=='positioned')
        take=dict(go_offset=go-t0,positioned_uptime=stamp['uptime'],t0_uptime=stamp['t0'],timeScale=ts,lines=lines,attempt=1,recorded_at=time.strftime('%Y-%m-%d %H:%M:%S'),language=code,serial=d.serial)
        rows,worst=rec.beat_table(lines,ts,12)
        if not any(l.get('event')=='done' for l in lines):raise RuntimeError('no done witness')
        for _ in range(60):
            if live is not None:break
            if Path(raw).is_file() and Path(raw).stat().st_size>65536:break
            time.sleep(.2)
        else:raise RuntimeError('empty recording')
        save(Path(str(stem)+'.take.json'),take)
        print('captured',code,name,variant,round(time.monotonic()-tstart,2),len(taps['taps']),flush=True)
    def capture(self,folder,code,name,scale=2):
        self.verified()
        upgraded=WORK/'upgraded.apk'
        if upgraded.exists() and getattr(self,'installed',None)!=upgraded.stat().st_mtime:
            self.d.adb('install','-r','-t',str(upgraded),capture=True)
            self.installed=upgraded.stat().st_mtime
            self.prepare()
        # The shared recipe is checked on every shot, including English.
        sys.path.insert(0,str(PIPE/'localize14'))
        try:
            import scene_spec,importlib
            importlib.reload(scene_spec)
            expected=scene_spec.frames(name,'Android')
            if expected!=RECIPE[name]['and_frames']:
                raise ValueError(f'{name}: Android frame count differs from the shared timeline')
            base=float(scene_spec.android_scale(name,code))
        finally:sys.path.pop(0)
        scale=max(scale,base) if scale>3. else base
        if (WORK/'requested'/(code+'-'+name+'.json')).exists():
            scale=max(scale,8.7)
        retry=WORK/'retakes'/code/(name+'.json')
        if retry.exists():scale=max(scale,read(retry)['scale'])
        import partial14
        partjob=partial14.ticket(code,name)
        if partjob.exists():scale=max(scale,read(partjob)['scale'])
        # Telegram's native upgrade toast is timed independently of the
        # slowed reel. Preserve the recipe clock even on motion retakes.
        if name=='gifts':
            scale=base
        if name=='gifts' and code=='en':
            import support
            support.capture(self)
        stage(folder,code,name,scale)
        self.transfer(folder,name)
        out=folder/'out'
        out.mkdir(exist_ok=True)
        for part,file in profiles(name).items():
            if partial14.duplicate(folder,code,name,part,file):continue
            try:self.one(folder,code,name,part,file,out)
            except BaseException as exc:
                if name=='advanced_chat_management' and 'dragTab: no tab' in str(exc):
                    # Native tab width depends on the language. Android
                    # falls back to the compact string on narrower rows.
                    (WORK/'shorttabs').mkdir(exist_ok=True)
                    (WORK/'shorttabs'/code).touch()
                (out/'failure.log').write_text(self.d.logcat())
                raise
        if name=='ai_compose':
            picks=read(next(out.glob('*.picks.json')))['picks']
            marks=[(32,165),(175,210),(243,318),(365,413),(440,479),(516,621),(634,672),(712,787),(893,944)]
            ratios=[len(set(picks[a:b]))/(b-a) for a,b in marks]
            print('native AI sampling',code,ratios,flush=True)
            if min(ratios)<.75 or sum(ratios)/len(ratios)<.902:
                raise RuntimeError(f'ai timing {min(ratios)}: {ratios}')
        if name=='animated_userpics':
            # The video decoder can present its poster only, with one
            # fresh Surface buffer per tick. Test actual RGB exposure IDs.
            samples=read(next(out.glob('*.picks.json')))['selection']
            active=len({row[3] for row in samples[285:445]})
            if active<142:raise RuntimeError(f'stalled profile movie {active}/160')
        if name=='peer_colors':
            picks=read(next(out.glob('*.picks.json')))['picks']
            if len(set(picks[204:243]))<18:raise RuntimeError('profile lift missing exposures')
        if name=='profile_badge':
            from inspect14 import verify_badge
            verify_badge(out)
        import status_icons
        status_icons.check(out)
        import chat_beats
        if name in chat_beats.GRID:
            import scroll_grid
            sc=read(folder/read(folder/next(iter(profiles(name).values())))['script'])
            bad=scroll_grid.hitches(out/f'{name}.android.en.cut.mov',sc)
            if bad:raise RuntimeError(f'uneven scroll at {bad}')
        import retakes,quality,importlib
        importlib.reload(quality)
        importlib.reload(retakes)
        stats=retakes.keep_best(out,code,name)
        print('native measured',name,stats['drops'],stats['weak'],stats.get('selected','new'),flush=True)
        save(out/'done.json',{'lang':code,'scene':name,'time':time.time(),'named':(WORK/'personal-names').exists(),'casting':True,'build':self.installed if hasattr(self,'installed') else None})
if __name__=='__main__':
    port=int(sys.argv[1])
    ses=Session(port)
    ses.prepare()
    for task in sys.argv[2:]:
        code,name=task.split('/')
        target=WORK/'takes'/code/name
        if (target/'out/done.json').exists():continue
        try:ses.capture(target,code,name)
        except Exception as exc:
            import traceback
            traceback.print_exc()
