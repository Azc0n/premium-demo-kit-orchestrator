"""Master the R12 Faster Downloads pair from the verified simulator takes."""
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
STUDIO=ROOT/'pipeline/review9/studio'
sys.path[:0]=[str(STUDIO),str(ROOT/'pipeline/review10')]
from common import RAW, cv, read, render
import android8
import fast
from sample8 import encode
from wheel import Wheel
from motion import Counter
from plate import Plate

SCENE='faster_download'
FINAL=ROOT/'.local/create12/final'
SOURCES=read(STUDIO/'takes.json')

def fonts(src,ios):
    # Read only the narrow strips required by the device glyph atlases.
    areas=([(196,448,663,555),(286,1488,794,1601),(25,1040,568,1270)] if ios
           else [(116,260,408,344),(180,983,500,1100),(8,700,411,871)])
    keys=['zip','pdf','vid']
    needed=([26,40,134,176,224],[150,160],[319,324,326,327,328,331,333,337,339,
                 342,343,349,354,355,357,361,363,380,400,456,479,480,482])
    strips={}
    stream=cv.VideoCapture(str(src),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
    try:
        for i in range(483):
            if not stream.grab():raise RuntimeError(f'Missing frame {i}')
            for part,bounds,indices in zip(keys,areas,needed):
                if i in indices or (part=='zip' and i in (38,139,144,159)):
                    x,y,r,b=bounds
                    strips[part,i]=stream.retrieve()[1][y:b,x:r].copy()
    finally:stream.release()
    get=lambda part,i:strips[part,i]
    docs=Wheel(ios,False,get)
    badge=Wheel(ios,True,get)
    return Counter(docs,'zip'), Counter(docs,'pdf'), Plate(badge,get)

def master(platform):
    ios=platform=='iOS'
    folder=RAW/platform/SCENE
    spec=SOURCES[platform+'/'+SCENE]
    import hashlib
    for rel,expected in spec['sources'].items():
        h=hashlib.sha256()
        with (folder/rel).open('rb') as file:
            for chunk in iter(lambda:file.read(1<<20), b''): h.update(chunk)
        if h.hexdigest()!=expected:raise ValueError(f'Unexpected take: {folder/rel}')
    output=FINAL/platform/(SCENE+'.mp4')
    with tempfile.TemporaryDirectory() as work:
        if ios:
            from grade import Grade
            grade=Grade(folder,output.parent,RAW)
            taps=grade.taps
            movie=Path(work)/'sample.mp4'
            encode(folder,read(folder/'slots.json'),movie)
        else:
            movie=folder/'cut.mov'
            taps=read(folder/'touches.json')
            prep=android8.Download(folder.parent/'profile_badge/cut.mov')
        assert taps['taps']==spec['contacts']
        archive,document,video=fonts(movie,ios)
        def edit(src,geo,i,frame):
            if not ios:frame=fast.render(prep,src,geo,i,frame)
            archive.document(frame,i)
            document.document(frame,i)
            video(frame,i)
            return frame
        render(movie,output,spec['frames'],taps,edit,spec['region'])

if __name__=='__main__':
    for arg in sys.argv[1:] or ['iOS','Android']:
        if arg not in ('iOS','Android'):raise ValueError(arg)
        master(arg)
