"""Record the live, translated context menu and pressed state on a dedicated iOS simulator."""
from native import *
langs=[c for c in read(P.parent/'bootstrap/scenes.json')['languages'] if c!='en']
from pathlib import Path
import cv2 as cv,numpy as np
stage=I/'timer'
ref=R/'pipeline/review13/status'
app=stage/'TimerProbe.app'
def build(udid):
    import plistlib
    from sources import backdrop
    from rebuild import BUNDLE,sim
    stage.mkdir(exist_ok=True,parents=True)
    project=Path(os.getenv('IOS_REFERENCE',R/'clients/ios')).resolve()
    build=(project/'bazel-bin').resolve(strict=True)
    # Bazel's execroot directory does not depend on the checkout's name.
    base=build.parents[2]
    part=Path('submodules/TelegramUI/Components/EmojiStatusSelectionComponent')
    shim=(ref/'TimerProbe.swift').read_text()
    # Use the actual client component and the localized, pluralized titles
    # rather than changing or rebuilding either installed Telegram client.
    start=shim.index('        let strings =')
    end=shim.index('        let entries =',start)
    shim=shim[:start]+'''        let titles = Array(CommandLine.arguments.dropFirst().prefix(5))
'''+shim[end:]
    (stage/'TimerProbe.swift').write_text(shim)
    swift=(R/'clients/ios'/part/'Sources/EmojiStatusPreviewScreen.swift').read_text()
    code=swift.split('private final class TimeSelectionControlComponent')[0].replace('TelegramOfflineDemo.isEnabled','false')
    (stage/'Timer.swift').write_text(code+(stage/'TimerProbe.swift').read_text())
    dev=subprocess.check_output(['xcode-select','-p'],text=True).strip()
    sdk=subprocess.check_output(['xcrun','--sdk','iphonesimulator','--show-sdk-path'],text=True).strip()
    params=(build/part/'EmojiStatusSelectionComponent.swiftmodule-0.params').read_text().replace('__BAZEL_XCODE_DEVELOPER_DIR__',dev).replace('__BAZEL_XCODE_SDKROOT__',sdk)
    params=[v.strip('"') for v in params.splitlines()]
    extra=params[params.index('-module-cache-path'):-2]
    extra[1]=str(stage/'cache')
    extra.remove('-warnings-as-errors')
    extra.remove('-static')
    extra[extra.index('-module-name')+1]='TimerProbeApp'
    flags=['xcrun','--sdk','iphonesimulator','swiftc','-sdk',sdk,'-target','arm64-apple-ios15.0-simulator']
    subprocess.run([*flags,*extra,'-O','-emit-object','-o',stage/'Timer.o',stage/'Timer.swift'],cwd=base,check=True)
    links={}
    frameworks={}
    modules=['TelegramUI','TelegramCore','Postbox','SwiftSignalKit','MtProtoKit']
    if (build/'Telegram/WidgetRuntimeFramework_bin-0.params').exists():modules.append('WidgetRuntime')
    for name in modules:
        params=build/f'Telegram/{name}Framework_bin-0.params'
        # In the current client, TelegramCore links Postbox directly.
        # Older layouts can still expose it as a separate framework.
        if name=='Postbox' and not params.is_file() and any(
                '/Postbox/libPostbox' in path for path in links):
            continue
        args=params.read_text().splitlines()
        def add(v):
            if v.endswith('.a') and (base/v).is_file():links[v]=True
        for n,v in enumerate(args):
            if v=='-filelist':
                for lib in (base/args[n+1]).read_text().splitlines():add(lib)
            if v in ('-framework','-weak_framework') and not args[n+1].endswith('Framework'):frameworks[args[n+1]]=True
            if v.startswith('-Wl,'):v=v[4:]
            add(v)
    (stage/'libraries').write_text('\n'.join(links)+'\n')
    app.mkdir(exist_ok=True)
    args=[*flags,stage/'Timer.o','-Xlinker','-filelist','-Xlinker',stage/'libraries','-Xlinker','-dead_strip','-Xlinker','-ObjC','-lc++','-lz','-licucore','third-party/recaptcha/RecaptchaEnterprise.xcframework/ios-arm64_x86_64-simulator/RecaptchaEnterprise.framework/RecaptchaEnterprise','-lsqlite3','-liconv','-lbz2','-lresolv','-o',app/'TimerProbe']
    for framework in frameworks:args+=['-framework',framework]
    subprocess.run(args,cwd=base,check=True)
    info=dict(CFBundleName='TimerProbe',CFBundleExecutable='TimerProbe',CFBundleIdentifier='local.review.TimerProbe',CFBundlePackageType='APPL',CFBundleShortVersionString='1.0',CFBundleVersion='1',MinimumOSVersion='15.0',UILaunchScreen={},UIDeviceFamily=[1],UIStatusBarHidden=True,UIApplicationSceneManifest=dict(UIApplicationSupportsMultipleScenes=False,UISceneConfigurations={}))
    (app/'Info.plist').write_bytes(plistlib.dumps(info))
    client=Path(sim('get_app_container',udid,BUNDLE,'app'))
    for item in ('PresentationStrings.data','en.lproj/Localizable.strings'):
        (app/item).parent.mkdir(exist_ok=True)
        source=build/'Telegram/GeneratedPresentationStrings/Resources' if item.endswith('.data') else client
        shutil.copyfile(source/item,app/item)
    backdrop(app/'Backdrop.png')
    subprocess.run(['codesign','--force','--sign','-',app],check=True)
def take(udid,codes=None):
    from rebuild import SIM
    sim=SIM
    identifier='local.review.TimerProbe'
    subprocess.run([*sim,'install',udid,app],check=True)
    for lang in codes or ('en',*langs):
        if (I/'pause').exists():break
        tr=read(I.parent/'ui/post/ios'/(lang+'.json'))
        labels=[tr[k] for k in ['Set for 1 hour','Set for 2 hours','Set for 8 hours','Set for 2 days','Other…']]
        folder=stage/lang;folder.mkdir(exist_ok=True)
        # Bind the captured text to this version of the actual sample
        # surface. An earlier localized take is not a valid cache hit.
        import hashlib
        signature=hashlib.sha256((app/'Backdrop.png').read_bytes()).hexdigest()
        old=read(folder/'ok.json') if (folder/'ok.json').is_file() else {}
        for kind in ('idle','pressed'):
            dest=folder/(kind+'.png')
            if (dest.exists() and old.get('surface')==signature and old.get('labels')==labels
                    and old.get(kind)==hashlib.sha256(dest.read_bytes()).hexdigest()):continue
            subprocess.run([*sim,'launch',udid,identifier,*labels,*(['--pressed'] if kind=='pressed' else [])],check=True)
            time.sleep(2.2)
            previous=None
            for attempt in range(18):
                subprocess.run([*sim,'io',udid,'screenshot',str(dest)],check=True)
                im=cv.imread(str(dest))
                if im.shape==(2622,1206,3):
                    part=im[948:1609,320:880]
                    settled=np.percentile(part,.4)<9 and (np.median(part[436:512,60:485])<225)==(kind=='pressed')
                    if settled and previous is not None and cv.absdiff(part,previous).mean()<.12:break
                    previous=part.copy() if settled else None
                time.sleep(.36)
            else:raise ValueError(('Unsettled menu',lang,kind))
            subprocess.run([*sim,'terminate',udid,identifier],check=True)
        a,b=[cv.imread(str(folder/(k+'.png')))[1360:1460,350:845] for k in ('idle','pressed')]
        delta=cv.absdiff(a,b).mean()
        if delta<12:raise ValueError(('No pressed state',lang,delta))
        write(folder/'ok.json',{'labels':labels,'press':round(delta,2),'surface':signature,
              **{k:hashlib.sha256((folder/(k+'.png')).read_bytes()).hexdigest() for k in ('idle','pressed')}})
        print(time.strftime('%T'),lang,labels,flush=True)
if __name__=='__main__':
    if '--build' in sys.argv:build((I/'dev'/'1').read_text().strip())
    else:take((I/'dev'/sys.argv[1]).read_text().strip())
