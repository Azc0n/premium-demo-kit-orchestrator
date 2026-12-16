"""Bind both Android list badges to the actual title ink before the 3D flight."""
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root/'pipeline/review11/badge'))
from render import RAW, android8, badge, Join, artwork, cv, np, soft

TITLE = np.s_[129:185, 39:221]
MARKS = (np.s_[133:179, 226:269], np.s_[689:724, 352:385])


def core(tile):
    r, g, b = tile.astype('f').transpose(2, 0, 1)
    mask = (b-r > 32) & (b-g > 18) & (b > 115)
    solid = cv.erode(mask.astype('u1'), np.ones((3,3),'u1')).astype(bool)
    assert solid.sum() > 60
    return np.median(tile[solid].astype('f'), axis=0)


class BlueFlight(android8.AndroidFlight):
    header = (452.5,137.,24.)
    row = (367.5,706.5,23.)

    def prepare(self, src, geo):
        self.header, self.row = type(self).header, type(self).row
        clean = src.frame(geo.crop,154).copy()
        self.blue = core(clean[TITLE])
        self.pigments = [core(clean[m]) for m in MARKS]
        assert self.blue[0] < 45 and self.blue[1] > 120 and self.blue[2] > 205
        self.recolor(clean)
        self.paint = Join('Android',src,geo,self)
        # Both moving and static parts share one antialiased endpoint.
        # The original chat endpoint and the SceneKit material stay intact.
        self.paint.art[1] = artwork(clean,self.row)
        print('RGB in emulator capture',self.blue,'flight endpoint',self.paint.art[1][-1])

    def recolor(self, frame):
        for area,pigment in zip(MARKS,self.pigments):
            tile = frame[area]
            rgb = tile.astype('f')
            r,g,b = rgb.transpose(2,0,1)
            # Chroma encodes the original coverage on a neutral surface.
            # This also preserves the native row dimming and the moving
            # page edge during the two partially visible title frames.
            scale = np.clip((b-g)/(pigment[2]-pigment[1]),0.,1.)
            scale *= soft((b-r-1.)/12.)*soft((r-g-1.)/12.)
            tile[:] = np.uint8(np.clip(np.rint(rgb+scale[:,:,None]*(self.blue-pigment)),0,255))

    def __call__(self,src,geo,i,f):
        if i == 0:
            self.prepare(src,geo)
        if 96 <= i <= 203:
            f=f.copy()
            self.recolor(f)
        old=badge.paint
        badge.paint=self.paint
        try:
            return super().__call__(src,geo,i,f)
        finally:
            badge.paint=old


if __name__=='__main__':
    out = Path(sys.argv[1]) if len(sys.argv)>1 else root/'.local/create12/final/Android'
    android8.AndroidFlight = BlueFlight
    android8.export('profile_badge',RAW,out)
