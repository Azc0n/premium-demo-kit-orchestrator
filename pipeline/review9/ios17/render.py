#!/usr/bin/env python3
"""Render 780 x 1170 60p loops directly from the normalized 3x simulator captures."""
import argparse, dataclasses, json, os, subprocess, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
PIPE=HERE.parents[1]
ROOT=PIPE.parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('feature')
parser.add_argument('batch')
parser.add_argument('cut',nargs='?',default='v1')
parser.add_argument('--takes-root',type=Path,default=ROOT/'.local/review9/ios17')
parser.add_argument('--output',type=Path,default=ROOT/'.local/review9/renders/iOS')
parser.add_argument('--project',type=Path,default=ROOT/'.local/current')
args=parser.parse_args()
os.environ.update(P=str(args.project.resolve()),U=str(args.takes_root.resolve()),F=str(args.output.resolve()))
sys.path.extend([str(PIPE/'review7/ios'),str(PIPE/'review7/four')])
from export import Edit, read, write, sha, engine, mix, smooth, np, cv, P, F, U
import joined, motion, tempfile
from functools import lru_cache

def compose_pm(d):
    target=d/'scene.mkv'
    if not target.exists():
        temp=target.with_name('building.mkv')
        subprocess.run([sys.executable,P/'review5-ios/post/pm-finish.py','scene','--in',
                        d/'source/take.mp4','--out',temp,'--region','top',
                        '--label','Screenshot Blocked','--still','645','--status-frame','253'],check=True)
        temp.rename(target)
    return target

def compose_tags(d):
    import folder_tags
    dest=d/'pulse.mov'
    if not dest.is_file():
        with tempfile.TemporaryDirectory(dir=d) as tmp:
            path=Path(tmp).resolve()/'takes/first/folder_tags'
            path.mkdir(parents=True)
            (path/'source').symlink_to((d/'source').resolve(),target_is_directory=True)
            folder_tags.build(P.parent,Path(tmp),dest)
    return dest

# Centres of visible labels, measured on the corresponding 3x recordings.
# A UITableView row can be tapped anywhere. In a demo the type is the target.
TOUCH_X={
    'last_seen':{0:155.,1:70.,2:108.,3:342.5,6:226.},
    'message_privacy_legacy':{0:155.,1:71.},
    'message_privacy':{1:158.},
    'quick_replies':{0:152.,1:142.},
    'pm_noforwards':{2:272.},
    'rich_formatting':{2:183.},
    'translations':{4:286.,5:251.},
    'wallpapers':{2:282.,4:221.5},
    'more_upload':{2:110.}
}

class Cut(Edit):
    def setup(self):
        self.prepare()
        from edge9 import NativeEdge, WINDOWS
        self.edge=NativeEdge(self) if self.key in WINDOWS else None
        if self.key in ('pm_noforwards','wallpapers'):
            from profile9 import PlainProfile
            self.plain=PlainProfile(self)
        for j,x in TOUCH_X.get(self.key,{}).items():
            self.taps['taps'][j]['x']=x
        if self.key=='todo':
            self.taps['taps'][1]['y']=561.5
        if self.key=='more_upload':
            self.taps['taps'][2]['y']=607.
            self.taps['taps'][1]['y']=815.
        if self.key=='wallpapers':
            # The two dimmer drags remain in the real take. Suppress only
            # the synthetic contact overlay over the slider.
            self.taps['taps']=[t for t in self.taps['taps'] if t.get('kind')!='drag']
            self.taps['taps'][3]['y']=569.
        self.metadata['touches']=[dict(t,frame=round(t['t']*60)) for t in self.taps['taps']]
    def prepare(self):
        k=self.key
        self.metadata['source_revision']='13.5.1'
        if k in ('last_seen','message_privacy_legacy'):
            recipes={'message_privacy_legacy':(('A',0,386),('B',106,235),(51,51),630),
                     'last_seen':(('A',0,448),('B',482,950),(33,31),990)}
            recipe=recipes[k]
            self.timeline=joined.Timeline(self,recipe)
            if k=='message_privacy_legacy':
                from settings8 import settle_flip
                settle_flip(self.timeline)
            self.n=recipe[-1]; self.region='top'
            if k=='last_seen':
                self.taps['taps'][1]['t']=191/60
                self.metadata['accent_frames']=[806,881]
            return
        if k=='message_privacy':
            import privacy
            return privacy.setup(self)
        self.path=self.d/'source/take.mp4'
        self.taps=read(self.d/'source/taps.json')
        self.region=read(self.d/'script.json')['region']
        self.n=read(self.d/'source/take.json')['frames']
        self.offsets.update(no_ads=[1],pm_noforwards=[2,5,3,2,0],effects=[0,1,2,0,0,5])
        for t,ofs in zip(self.taps['taps'],self.offsets.get(k,[])):
            t['t']=(round(t['t']*60)+ofs)/60
        if k=='pm_noforwards':
            self.path=compose_pm(self.d)
        if k=='folder_tags':
            self.path=compose_tags(self.d)
        if k=='advanced_chat_management':
            import pageslide
            home=Path.cwd()
            try:
                os.chdir(HERE)
                pageslide.setup(self)
            finally:
                os.chdir(home)
        if self.region=='bottom':
            # iPhone 18 Pro leaves 20 pt additional space for the Home indicator.
            # Move the video viewport up in native display coordinates. Keep the
            # same transform for downsampling, touches and crops used for edits.
            base=engine.resolve_geometry
            def bottom(src,region,screen_width):
                geo=base(src,region,screen_width)
                x,y,w,h=geo.crop
                shift=round(20*geo.px_per_pt)
                assert y>=shift
                return dataclasses.replace(geo,crop=(x,y-shift,w,h),window_y0_pt=geo.window_y0_pt-20)
            engine.resolve_geometry=bottom
            self.metadata.update(inset_adjustment_pt=20)
        board=read(self.d/'board.json')
        gaps=board['jitters']
        if k=='more_upload':
            from history import History
            self.timeline=History(self,[i for i in gaps if 303<i<359])
            gaps=[]
        if k=='no_ads':
            from history import History
            # Only source-cadence stalls in the embedded movies. The actual
            # history movement has a separate measured track.
            self.timeline=History(self,[i for i in gaps if i<=35 or 145<=i<=225])
            gaps=[]
        if k=='business_intro':gaps=[298,486]
        if k=='effects':gaps+=[429,458,580]
        if k=='wallpapers':gaps+=[17] if self.take=='n24' else [582]
        if k=='business_links':gaps+=[56,212]
        if k=='quick_replies':gaps+=[31,233,296]
        if k=='rich_formatting':gaps=[199,202,207,212,261]
        if k=='todo':gaps+=[2,28]
        if k=='effects':
            from effect_timing import Effects
            self.timeline=Effects(self,gaps)
            self.metadata['phase_adjustment']=[sorted(Effects.steps),sorted(Effects.skips)]
        elif gaps:self.timeline=motion.Midpoints(self,gaps)
        if k in ('rich_formatting','quick_replies','todo','wallpapers','more_upload','business_bots','business_links','effects','translations','no_ads'):
            from scenes import stage
            stage(self)
    @lru_cache(12)
    def still(self,n):
        material=super().still(n)
        if n in {'wallpapers':(187,225,632,652,673,838,856),'business_bots':(310,338),'translations':(0,287)}.get(self.key,()):
            return self.edge.paste(n,material.copy(),ref=True)
        return material
    def hook(self,src,geo,i,f):
        self.src=src; self.crop=geo.crop
        if self.edge is not None:
            f=self.edge.paste(i,f)
        f=self.image(i,f)
        from travel import correct
        f=correct(self,i,f)
        from corners8 import polish
        f=polish(self,i,f)
        if self.key in ('pm_noforwards','wallpapers'):
            f=self.plain.paste(i,f)
        if self.key in ('todo','wallpapers','more_upload'):
            from attach9 import align
            f=align(self,i,f)
        if self.key in ('business_links','last_seen','pm_noforwards','rich_formatting','wallpapers','todo'):
            from status8 import harmonize
            return harmonize(self,i,f)
        return f
    def image(self,i,f):
        k=self.key
        if k in ('last_seen','message_privacy_legacy'):
            from settings8 import polish
            f=polish(self,i,f)
        if k=='advanced_chat_management':
            import pageslide
            return pageslide.custom(self,i,f)
        if k=='folder_tags' and i in (59,113):
            f[196:]=mix(self.still(i-1)[196:],self.still(i+1)[196:],.5)
            return f
        if k=='folder_tags' and i>=182:
            # The supplied Cake animation loops at f179. Show only one
            # complete play, resting in its real native initial pose.
            tag=np.s_[132:203,416:496]
            f[tag]=self.still(181)[tag]
            return f
        if k=='last_seen':
            from readtime import polish
            return polish(self,i,f)
        if k=='pm_noforwards' and i<310:
            from protection8 import polish
            return polish(self,i,f)
        if k=='pm_noforwards' and 625<i<630:
            # A camera flash should have a short exposure ramp into white.
            # Retain the actual shutter instant and the original decay.
            return mix(f,self.still(630),smooth((i-625)/5.)**1.3)
        if k=='pm_noforwards' and 668<i<749:
            # Keep the protected still pixel-registered while the title holds.
            # Original subpixel motion was rounded to integer sizes at 3x.
            return self.still(668).copy()
        if k=='message_privacy':
            import privacy
            return privacy.polish(self,i,f)
        if k in ('rich_formatting','quick_replies','todo','wallpapers','more_upload','business_bots','business_links','effects','translations','no_ads'):
            from scenes import polish
            return polish(self,i,f)
        return f

if __name__=='__main__':
    Cut(args.feature,args.batch,args.cut).finish()
