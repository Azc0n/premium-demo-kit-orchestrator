from capture import *
import traceback
D=W/'candidates'
tools=P/'pipeline/tools'
def process(key):
 r=recipes[key]
 d=W/'ios'/key
 assert (d/'normready').exists(),key
 out=d/'final.mp4'
 src=d/'take.mp4'
 film=tools/'finish_clip.py'
 if key=='more_upload':film=W/'inline.py'
 if key=='emoji_status':film=W/'emoji-finish.py'
 if key=='wallpapers':film=W/'wall-finish.py'
 if key=='message_privacy_legacy':film=W/'focus/legacy.py'
 if key=='last_seen':film=W/'focus/finish_clip.py'
 if key=='pm_noforwards' and (W/'pm-finish.py').exists():film=W/'pm-finish.py'
 def run(*arg):
  return subprocess.run([sys.executable,*arg],stdout=lf,stderr=subprocess.STDOUT,check=True)
 print(time.strftime('%H:%M:%S'),key,'start',flush=True)
 with open(d/'finish.log','w') as lf:
  if 'composite' in r:
   timeline=r['timeline']
   if (d/'timeline.txt').exists():timeline=(d/'timeline.txt').read_text().strip()
   src=d/'assembly.mkv'
   arg=[]
   for tag,*_ in r['takes']:
    taps=d/tag/'taps.json'
    if (d/tag/'custom.json').exists():taps=d/tag/'custom.json'
    arg+=['--take',f'{tag}={d/tag/"take.mp4"}','--taps',f'{tag}={taps}']
    if key=='message_privacy' and tag=='C':arg+=['--take',f'B={d/tag/"take.mp4"}']
   if not src.exists() or os.getenv('REASSEMBLE'):
    run(film,'compose',*arg,'--timeline',timeline,'--region',r['region'],'--out',src,'--taps-out',d/'taps.json')
  elif key=='folder_tags':
   run(W/'pillfinish.py','--in',src,'--geometry',d/'autopilot.log','--timeline',W/'pills.json','--out',d/'tags.mp4')
   src=d/'tags.mp4'
  elif r.get('scene'):
   if not (d/'scene.mkv').exists() or os.getenv('REASSEMBLE'):
    run(film,'scene','--in',src,'--out',d/'scene.mkv','--region','top','--label','Screenshot Blocked','--still','645','--status-frame','253')
   src=d/'scene.mkv'
  ts=json.loads((d/'taps.json').read_text())
  taps=ts['taps']
  if key=='infinite_reactions' and not any(8.9<t['t']<9.4 and t['kind']=='drag' for t in taps):
   taps.append(dict(kind='drag',t=9.05,x=349,y=109,to=[349,154],duration=.89,easing='easeInOut')); taps.sort(key=lambda t:t['t'])
  offsets={'infinite_reactions':[0,3,4,1,0,1,1,1,1,1],'animated_userpics':[1,2],'business_location':[9,2],'business_links':[1,5,5,4],'peer_colors':[1,0,1,0,0,0,0,4,1,1,1,1,1,0,2],'wallpapers':[2,5,6,6,7,1,2,2,1],'saved_tags':[6,0,4,1,1,1],'todo':[0,5,1],'business_hours':[2,3],'away_message':[1,3],'greeting_message':[0,3],
           'effects':[0,0,2,0,0,5],'more_upload':[0,5,4],'voice_to_text':[2,2,1,4],'rich_formatting':[1,2,1,1,1,1,2],'no_ads':[3],'profile_badge':[2,6],'faster_download':[3,3,1],'emoji_status':[0,2,4,0,0,0],'gifts':[9,1,1,1,2,2],'last_seen':[0,4,3,4,6,0,0,3]}
  for item,ofs in zip(taps,offsets.get(key,[])):
   item['t']=(round(item['t']*60)+ofs)/60
  if (d/'custom.json').exists():ts=json.loads((d/'custom.json').read_text())
  (d/'final_taps.json').write_text(json.dumps(ts,indent=2))
  if (d/'trimmed.mp4').exists():src=d/'trimmed.mp4'
  arg=[]
  dissolves={}
  if key in dissolves:arg+=['--dissolve-to-start',str(dissolves[key])]
  run(film,'finish','--in',src,'--out',out,'--taps',d/'final_taps.json','--region',r['region'],'--frames',str(r['frames']),'--seam','force','--allow-seam','--preset','medium',*arg)
 os.replace(out,D/(key+'.mp4'))
 print(time.strftime('%H:%M:%S'),key,'finished',flush=True)
 (d/'finished').touch()
if __name__=='__main__':
 for key in sys.argv[1:]:
  try:process(key)
  except Exception as e:traceback.print_exc()
