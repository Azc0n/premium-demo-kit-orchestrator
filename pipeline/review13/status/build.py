"""Use the prebuilt simulator dependencies from a local Telegram iOS build."""
from pathlib import Path
import os,sys,subprocess,shlex,plistlib,shutil

here=Path(__file__).resolve().parent
root=here.parents[2]
work=root/'.local/create13/status'
proj=Path(os.environ.get('IOS_REFERENCE',root.parent/'TG Premium Paywall Demo/telegram-ios-master'))
build=(proj/'bazel-bin').resolve()
base=(proj/'bazel-telegram-ios-master').resolve()
part=Path('submodules/TelegramUI/Components/EmojiStatusSelectionComponent')
swift=(root/'clients/ios'/part/'Sources/EmojiStatusPreviewScreen.swift').read_text()
code=swift.split('private final class TimeSelectionControlComponent')[0].replace('TelegramOfflineDemo.isEnabled','false')
(work/'Timer.swift').write_text(code+(here/'TimerProbe.swift').read_text())
dev=subprocess.check_output(['xcode-select','-p'],text=True).strip()
sdk=subprocess.check_output(['xcrun','--sdk','iphonesimulator','--show-sdk-path'],text=True).strip()
params=(build/part/'EmojiStatusSelectionComponent.swiftmodule-0.params').read_text().replace('__BAZEL_XCODE_DEVELOPER_DIR__',dev).replace('__BAZEL_XCODE_SDKROOT__',sdk)
params=[v.strip('"') for v in params.splitlines()]
extra=params[params.index('-module-cache-path'):-2]
extra[1]=str(work/'cache')
extra.remove('-warnings-as-errors')
extra.remove('-static')
extra[extra.index('-module-name')+1]='TimerProbeApp'
flags=['xcrun','--sdk','iphonesimulator','swiftc','-sdk',sdk,'-target','arm64-apple-ios15.0-simulator']
if '--link' not in sys.argv:
    subprocess.run([*flags,*extra,'-O','-emit-object','-o',work/'Timer.o',work/'Timer.swift'],cwd=base,check=True)
links={}
frameworks={}
for name in ('TelegramUI','TelegramCore','Postbox','SwiftSignalKit','MtProtoKit'):
    args=(build/f'Telegram/{name}Framework_bin-0.params').read_text().splitlines()
    def add(v):
        if v.endswith('.a') and (base/v).is_file():links[v]=True
    for n,v in enumerate(args):
        if v=='-filelist':
            for lib in (base/args[n+1]).read_text().splitlines():add(lib)
        if v in ('-framework','-weak_framework') and not args[n+1].endswith('Framework'):frameworks[args[n+1]]=True
        if v.startswith('-Wl,'):v=v[4:]
        add(v)
(work/'libraries').write_text('\n'.join(links)+'\n')
app=work/'TimerProbe.app'
app.mkdir(exist_ok=True)
args=[*flags,work/'Timer.o','-Xlinker','-filelist','-Xlinker',work/'libraries','-Xlinker','-dead_strip','-Xlinker','-ObjC','-lc++','-lz','-licucore','third-party/recaptcha/RecaptchaEnterprise.xcframework/ios-arm64_x86_64-simulator/RecaptchaEnterprise.framework/RecaptchaEnterprise','-lsqlite3','-liconv','-lbz2','-lresolv','-o',app/'TimerProbe']
for framework in frameworks:args+=['-framework',framework]
subprocess.run(args,cwd=base,check=True)
info=dict(CFBundleName='TimerProbe',CFBundleExecutable='TimerProbe',CFBundleIdentifier='local.review.TimerProbe',CFBundlePackageType='APPL',CFBundleShortVersionString='1.0',CFBundleVersion='1',MinimumOSVersion='15.0',UILaunchScreen={},UIDeviceFamily=[1],UIStatusBarHidden=True,UIApplicationSceneManifest=dict(UIApplicationSupportsMultipleScenes=False,UISceneConfigurations={}))
(app/'Info.plist').write_bytes(plistlib.dumps(info))
import cv2 as cv, numpy as np
udid=(work.parent/'gifts/udid').read_text().strip()
client=Path(subprocess.check_output(['xcrun','simctl','get_app_container',udid,'ph.telegra.Telegraph','app'],text=True).strip())
for item in ('PresentationStrings.data','en.lproj/Localizable.strings'):
    (app/item).parent.mkdir(exist_ok=True)
    source=build/'Telegram/GeneratedPresentationStrings/Resources' if item.endswith('.data') else client
    shutil.copyfile(source/item,app/item)
cap=cv.VideoCapture(str(work/'sample.mp4'))
cap.set(1,484)
image=cap.read()[1]
for j in range(910,1628):
    band=np.linspace(0.,1.,730)[None,:,None]
    image[j:j+1,238:968]=image[j:j+1,237:238]*(1.-band)+image[j:j+1,968:969]*band
image[910:1650]=cv.GaussianBlur(image[910:1650],(81,81),22.)
cv.imwrite(str(app/'Backdrop.png'),image)
subprocess.run(['codesign','--force','--sign','-',app],check=True)
subprocess.run(['xcrun','simctl','install',udid,app],check=True)
subprocess.run(['xcrun','simctl','launch',udid,info['CFBundleIdentifier']],check=True)
import time
time.sleep(3)
subprocess.run(['xcrun','simctl','io',udid,'screenshot',work/'sim.png'],check=True)
subprocess.run(['xcrun','simctl','terminate',udid,info['CFBundleIdentifier']],check=True)
subprocess.run(['xcrun','simctl','launch',udid,info['CFBundleIdentifier'],'--pressed'],check=True)
time.sleep(2.)
subprocess.run(['xcrun','simctl','io',udid,'screenshot',work/'pressed.png'],check=True)
