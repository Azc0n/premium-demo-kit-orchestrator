"""Keep the real Links plate behind the input until browser handoff."""
import cv2 as cv
def fix(self,i,f):
 if not 98<=i<=210:return f
 u=max(0.,min(1.,(i-202.)/9.))
 fade=u*u*(3.-2.*u)
 h=round(81.*f.shape[1]/390.)
 base=self.still(97)[:h]
 f[:h]=cv.addWeighted(base,1.-fade,f[:h],fade,0.)
 return f
