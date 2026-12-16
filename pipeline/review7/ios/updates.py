import cv2 as cv,numpy as np
def plan(edit):
 import motion;motion.prepare(edit)
 k=edit.key
 if k=='advanced_chat_management' and edit.revision!='base':
  import pageslide;pageslide.setup(edit)
 if k=='business_intro':
  edit.n=348
 if k=='translations' and edit.revision=='soft8':
  import translate7
  return translate7.plan(edit)
 if k=='translations':
  edit.extra=['--start-frame','28']; edit.n=361
  a=edit.taps['taps'][0]; a['t']=(62-28)/60
  edit.taps['taps'].append(dict(a,t=(316-28)/60))
def mix(a,b,t):return cv.addWeighted(a,1-t,b,t,0)
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def correct(edit,i,f):
 k=edit.key
 if k=='translations' and edit.revision=='soft8':
  import translate7
  return translate7.correct(edit,i,f)
 import trim_glass;f=trim_glass.fix(edit,i,f)
 if hasattr(edit,'pages'):
  import pageslide;return pageslide.custom(edit,i,f)
 if k=='rich_formatting' and hasattr(edit,'shifts'):
  from scrolling import custom
  return custom(edit,i,f)
 if k=='last_seen' and i in (156,173):
  # Profile toggle and subtitle changed on two consecutive display cycles.
  a=edit.timeline
  before,after=(a.still(0,a.a[1]+i+x) for x in (-1,1))
  f=mix(before,after,.5)
 if (k=='folder_tags' and edit.revision=='v3' and i in (59,113) or
     k=='business_intro' and i in (33,167)):
  # Subtle spring rest before the next label. Blend its real neighbours.
  a,b=edit.still(i-1),edit.still(i+1)
  f=mix(a,b,.5)
 return f
