import numpy as np,cv2 as cv
from cuts import Edit as Legacy
from pathlib import Path
dissolve={'translations':4,'no_ads':6,'pm_noforwards':6}
def retarget(key,taps):
 if key=='quick_replies':
  for tap,x in zip(taps['taps'],(104.,96.)):tap['x']=x
 if key=="translations":taps["taps"][-1]["x"]=228.3
 if key=="pm_noforwards":taps["taps"][0]["x"]=143
 if key=='business_links':taps['taps'][0]['x']=142
 if key=='effects':taps['taps'][4]['x']=239.5
 if key=='message_privacy_legacy':
  for tap,x in zip(taps['taps'],(146,70,356)):tap['x']=x
 if key=='message_privacy':
  for tap,x in zip(taps['taps'],(356,356,214,353,291,353)):tap['x']=x
  # The client really toggles this checkbox on the first payment.
  taps['taps'].insert(4,dict(t=10.5,x=57.7,y=416.4,kind='tap'))
  for item in taps['taps'][4:6]:item['y']-=146.*402./780.
 if key=='last_seen':
  for tap,x in zip(taps['taps'],(148,131,356,345,152.3,74,264.7)):tap['x']=x
  # closeMenu occurs at 14.633 in the capture. Tap the free area beside
  # the menu, clear of both the animated sticker and the available items.
  taps['taps'].append(dict(t=14.633,x=327.,y=457.,kind='tap'))
 if key=="more_upload":
  taps["taps"][-1]["x"]=122
  taps['taps'][1]['y']-=3.*402./780.
 if key=="wallpapers":
  taps["taps"][3].update(x=222.,y=347.)
  # The dimming slider itself shows the gesture. Retain every native
  # position and both end values, but hide the two blue drag indicators.
  taps['taps']=[t for t in taps['taps'] if t['kind']!='drag']
 if key=='todo':
  taps['taps'][1]['y']-=5.*402./780.
 if key in ('more_upload','no_ads'):
  for tap in taps['taps']:tap['y']-=49.*402./780.

def adjust(self,i,f):
 key=self.key
 if key=="advanced_chat_management":
  import r8archive
  return r8archive.fix(self,i,f)
 if key=="business_links":
  import r8browser
  return r8browser.fix(self,i,f)
 if key=='quick_replies':
  import r8quick
  return r8quick.fix(self,i,f)
 if key=='pm_noforwards':
  import r8pm
  return r8pm.fix(self,i,f)
 if key=='translations':
  import r8translate
  return r8translate.fix(self,i,f)
 if key=='no_ads':
  import r8ad
  from r9bottom import channel
  return channel(self,i,r8ad.fix(self,i,f))
 if key=="more_upload":
  import upload
  import r9bottom,r9progress
  return r9bottom.upload(self,i,r9progress.progress(i,upload.fix(self,i,f)))
 if key=='message_privacy':
  import r8stars
  return r8stars.fix(self,i,f)
 if key=='last_seen':
  import r8privacy
  return r8privacy.last_seen(self,i,f)
 if key=='wallpapers':
  import r8walls
  return r8walls.fix(self,i,f)
 if key=='todo':
  import r8todo
  return r8todo.fix(self,i,f)
 if key=='business_intro':
  import r8intro
  return r8intro.fix(self,i,f)
 if key=='effects':
  import r8effects
  return r8effects.fix(self,i,f)
 if key=='business_bots':
  import r8business
  return r8business.bots(self,i,f)
 if key=='rich_formatting':
  import r8article
  return r8article.fix(self,i,f)
 if key=='message_privacy_legacy':return Legacy.legacy(self,i,f)
 return f
