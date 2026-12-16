from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os,json,sys,subprocess as sp,time,hashlib,math
P=Path(__file__).resolve().parent.parent
D=Path(os.environ.get('REVIEW10_TEMP',P.parents[1]/'.local/create10')).resolve()
dest=D/'final'
previous=Path(os.environ.get('REVIEW9_HOME',P.parents[2]/'TG Premium Paywall Demo/Review-9'))
data=json.loads((previous/'clips.json').read_text())
spec={os+'/'+item['id']:(None,t['new']['frames'],t['new']['sha256']) for item in data['shows'] for os,t in item['tracks'].items()}
def changed(k):
    return any(hashlib.sha256((dest/p/(k+'.mp4')).read_bytes()).hexdigest()!=spec[p+'/'+k][2] for p in ('iOS','Android'))
sys.path.insert(0,str(P/'review'))
from build import NOTES
NAMES = {
'infinite_reactions':'Unlimited Reactions',
'animated_userpics':'Animated Profile Pictures',
'profile_badge':'Premium Badge',
'ai_compose':'AI Editor',
'more_upload':'4 GB Uploads',
'quick_replies':'Quick Replies',
'last_seen':'Last Seen & Read Time',
'effects':'Message Effects',
'wallpapers':'Wallpapers for Both Sides',
'saved_tags':'Saved Message Tags',
'rich_formatting':'Article Formatting',
'voice_to_text':'Voice-to-Text',
'business_hours':'Opening Hours',
'peer_colors':'Name & Profile Colors',
'gifts':'Gift Upgrades',
'emoji_status':'Emoji Status',
'animated_emoji':'Animated Emoji',
'business_location':'Business Location',
'business_bots':'Business Chatbots',
'business_intro':'Start Page',
'business_links':'Chat Links',
'message_privacy':'Star Messages',
'message_privacy_legacy':'Message Privacy',
'pm_noforwards':'Disable Sharing',
'todo':'Collaborative Checklists',
'no_ads':'No Ads',
'folder_tags':'Folder Tags',
'advanced_chat_management':'Advanced Chat Management',
'greeting_message':'Greeting Messages',
'away_message':'Away Messages',
'faster_download':'Faster Downloads',
'translations':'Real-Time Translation'}
assert list(NAMES)==list(NOTES)
HERO=[834,185,163,387,41,287,822,695,461,170,273,566,108,272,382,269,285,103,160,181,276,355,141,116,217,111,105,164,107,92,360,248]
def font(size,w=2):return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',size,index=w)
def star(img,x,y,r):
 a=Image.new('L',(r*8,r*8))
 d=ImageDraw.Draw(a)
 points=[]
 for i in range(10):
    angle=math.pi*i/5-math.pi/2
    rad=r*(3.3 if i%2==0 else 1.78)
    points.append((r*4+math.cos(angle)*rad,r*4+math.sin(angle)*rad))
 d.polygon(points,255)
 d.line(points+[points[0]],255,width=round(r*.94),joint='curve')
 for xx,yy in points[::2]:
    rad=r*.46;d.ellipse((xx-rad,yy-rad,xx+rad,yy+rad),255)
 color=Image.new('RGB',a.size);c=ImageDraw.Draw(color)
 for i in range(r*16):
    u=i/(16*r)
    c.line((0,i,i,0),fill=(int(42+216*u),int(199-123*u),255),width=2)
 img.paste(color.resize((2*r,2*r),Image.Resampling.LANCZOS),(x-r,y-r),a.resize((2*r,2*r),Image.Resampling.LANCZOS))
def header(n,key):
    b=Image.new('RGB',(1656,1360),'#101217'); d=ImageDraw.Draw(b)
    title=NAMES[key]
    gray='#929ba9'
    star(b,62,58,26)
    d.text((103,59),title,font=font(46),anchor='lm',fill='#f9fafc')
    d.text((1438,60),'Telegram Premium',font=font(29,2),anchor='rm',fill='#d2d6e0')
    d.line((1468,43,1468,77),fill='#343a45',width=2)
    d.text((1530,60),f'{n+1:02d}',font=font(30),anchor='rm',fill='#f9fafc')
    d.text((1542,60),'/ 32',font=font(28,5),anchor='lm',fill=gray)
    for i in range(32):
        d.rounded_rectangle((36+i*49.75,107,36+i*49.75+41,112),radius=2,fill=('#8195ff' if i<n else '#f6f8ff' if i==n else '#343946'))
    for x,label,hue in [(36,'iOS','#62c5ff'),(840,'Android','#8de0b8')]:
        f=font(28)
        left=x+390-int((d.textlength(label,font=f)+26)/2)
        d.ellipse((left,1319,left+13,1332),fill=hue)
        d.text((left+27,1326),label,font=f,anchor='lm',fill='#e3e6ec')
    return b
base=D/'reel';base.mkdir(exist_ok=True)
def encode(n,key):
    count=spec['iOS/'+key][1]; png=base/(key+'.png');mp4=base/(key+'.mp4');temp=base/(key+'.staging.mp4')
    header(n,key).save(png)
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-filter_complex_threads','2']
    for platform in ['iOS','Android']:cmd+=['-threads','2','-i',str(dest/platform/(key+'.mp4'))]
    cmd+=['-threads','1','-framerate','60','-i',str(png),'-filter_complex',
         '[2:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,loop=loop=-1:size=1:start=0,setpts=N/(60*TB)[bg];[bg][0:v]overlay=36:134:shortest=1[left];[left][1:v]overlay=840:134:shortest=1[out]',
         '-map','[out]','-an','-frames:v',str(count),'-r','60','-pix_fmt','yuv420p','-c:v','h264_videotoolbox','-profile:v','high','-b:v','14500k','-g','60','-bf','0','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-video_track_timescale','60000',str(temp)]
    sp.run(cmd,check=True)
    verify(temp,count)
    temp.replace(mp4)
    print(time.strftime('%H:%M:%S'),n+1,key,count,round(mp4.stat().st_size/1048576,2),flush=True)
def verify(movie,count):
    v=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,avg_frame_rate,duration,width,height','-of','json',movie]))['streams'][0]
    assert (int(v['nb_frames']),v['avg_frame_rate'],v['width'],v['height'])==(count,'60/1',1656,1360),v
def assemble(short=False):
    chapters=[';FFMETADATA1','title=Telegram Premium · Review 10','artist=Telegram Premium']
    inputs=[]; count=0
    for key,title in NAMES.items():
        if short and not changed(key):continue
        movie=base/(key+'.mp4')
        frames=spec['iOS/'+key][1]; verify(movie,frames)
        inputs+=["file '"+movie.name+"'"]
        chapters+=['[CHAPTER]','TIMEBASE=1/60','START='+str(count),'END='+str(count+frames),'title='+title]
        count+=frames
    (base/'order.txt').write_text('\n'.join(inputs)+'\n')
    (base/'meta.txt').write_text('\n'.join(chapters)+'\n')
    output=D/('Review-10-Changes.mp4' if short else 'Review-10-English.mp4')
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','1','-i',base/'order.txt','-i',base/'meta.txt','-map','0:v:0','-map_metadata','1','-map_chapters','1','-c:v','copy','-bsf:v','setts=pts=N*1000:dts=N*1000:duration=1000:time_base=1/60000','-video_track_timescale','60000','-movflags','+faststart',output],check=True)
    verify(output,count)
    print('ALL DONE',count,output.stat().st_size,flush=True)

def compile_all(complete=True):
    for n,k in enumerate(NAMES):
        sources=[dest/p/(k+'.mp4') for p in ('iOS','Android')]
        if not all(p.is_file() for p in sources):
            if complete:raise FileNotFoundError(k)
            continue
        output=base/(k+'.mp4')
        stamp=base/(k+'.sha256')
        token=' '.join(hashlib.sha256(p.read_bytes()).hexdigest() for p in sources)
        if output.exists() and stamp.exists() and stamp.read_text()==token:continue
        encode(n,k)
        stamp.write_text(token)
    if complete:
        assemble()
        assemble(True)
if __name__=='__main__':
    compile_all('--partial' not in sys.argv)
