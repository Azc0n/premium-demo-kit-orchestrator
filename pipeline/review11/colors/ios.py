"""Let the entire profile surface use the same palette clock."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'pipeline/review9/studio'))
import grade,palette8
from common import RAW,np,cv,soft,mix

class Gradient(palette8.Profile):
    def prepare(self,src,geo):
        super().prepare(src,geo)
        # The first fully seated native frame already has the second theme.
        # Extend the blue of the preceding frame into the two rounded corners.
        # Keep the status glyphs on their original timeline.
        # Include the last horizontal lip at the top of the glass.
        self.corner=np.maximum(self.corner,soft((212.-self.x)/58.)*soft((66.-self.y)/32.))
        blue=src.frame(geo.crop,243)[:284]
        self.seated=blue.copy()
        y,x=np.ogrid[:284,:1206]
        edge=np.minimum(x,1205-x)
        # At y=0 the recorded superellipse extends past the normal corner
        # mask. Finish that hairline against the same blue as the full pane.
        self.corner=np.maximum(self.corner,soft((315.-self.x)/48.)*soft((22.-self.y)/12.))
        for left,right,sample in ((0,238,333),(968,1206,776)):
            colors=np.median(blue[:210,sample:sample+42],axis=1)
            # The top of the avatar starts just above y=210. Continue the
            # outer vertical ramp from the same page at the edge.
            c=np.vstack((colors,blue[210:,42 if left==0 else 1161]))
            roi=self.seated[:,left:right]
            a=soft((247-y*.82-edge[:,left:right])/35.)*soft((216.-edge[:,left:right])/44.)
            a*=soft((180.-y)/35.)+soft((y-145.)/35.)*soft((68-edge[:,left:right])/13.)
            roi[:]=np.rint(roi+(c[:,None]-roi)*a[:,:,None])
        self.seated[:11]=self.seated[12:13]

class Finish(grade.Grade):
    def peer_colors(self,i,f):
        if i==209:self.palette=Gradient()
        if 209<=i<418:f=self.palette(self.src,self.geo,i,f)
        # The picker stays interactive. All pixels behind its sheet, including
        # both side gutters of the username and bio cards, follow one easing.
        for start in (244,298,353):
            if i==start-1:self.old=f[:1480].copy()
            if start<=i<start+15:
                progress=soft((i-start+1.)/16.)
                f[:1480]=mix(self.old,f[:1480],progress)
        if i>=412:f=mix(f,self.still(0),soft((i-411)/8.))
        return f

if __name__=='__main__':
    path=root/'.local/create11/colors/peer_colors'
    path.mkdir(exist_ok=True,parents=True)
    for rel in ['source','script.json','current-taps.json','slots.json']:
        if not (path/rel).exists():(path/rel).symlink_to(RAW/'iOS/peer_colors'/rel)
    Finish(path,Path(sys.argv[1]).resolve()).finish()
