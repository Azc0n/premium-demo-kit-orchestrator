from paths import *
# Move full-rate actions across intervals verified as static on the native captures.
# Each tuple inserts (positive) or removes (negative) ticks in a specific rest.
rests={
 'Android/rich_formatting':[],
 'iOS/effects':[(130,3),(266,-3)],
 'Android/business_links':[(258,-9),(272,-9),(336,18),(475,11),(525,-11)],
 'Android/business_bots':[(83,-2),(153,3),(248,-1)],
 'Android/last_seen':[(46,21),(117,-7),(220,-14),(326,3),(421,-3)],
 'iOS/last_seen':[(83,11),(162,2),(234,-13),(527,6),(638,-6)],
 'iOS/message_privacy_legacy':[(87,2),(211,-2),(318,-9),(369,9)],
 'Android/message_privacy_legacy':[(53,1),(140,-1),(291,-3),(362,3)],
}
def timebase(key,count):
 z=list(range(count))
 for a,step in reversed(rests.get(key,[])):
  if step<0:del z[a:a-step]
  else:z[a:a]=[a]*step
 assert len(z)==count and z[-1]==count-1
 return z
def prepare(edit,total):
 key=edit.pl+'/'+edit.key
 if key not in rests and not (edit.src.path.endswith('.mkv') and edit.key in ('business_bots','message_privacy','business_links','gifts','pm_noforwards')):return
 media=edit.src; original=media.frames;crop=edit.crop; one=media.frame
 bank=[np.frombuffer(img.tobytes(),np.uint8).reshape(img.shape) for img in original(crop,0,total)]
 assert len(bank)==total
 media.frame=lambda box,i:bank[i].copy() if box==crop and 0<=i<total else one(box,i)
 clock=timebase(key,total)
 def stream(box,start,count):
  assert box==crop and start==0
  for i in clock[:count]:yield bank[i].copy()
 media.frames=stream
if __name__=='__main__':
 from batch import plan
 for key,r in rests.items():
  pl,k=key.split('/')
  f,taps,*_=plan(pl,k)
  data=json.load(open(taps))
  for point in data['taps']:
   i=point['t']*60;point['t']=(i+sum(offset for tick,offset in r if tick<i))/60
  d=V/'edits'/key;d.mkdir(parents=True,exist_ok=True);(d/'custom.json').write_text(json.dumps(data,indent=1))
