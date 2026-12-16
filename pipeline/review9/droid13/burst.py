"""Pre-render the original Thumbs Up SUPER reaction once at the shared phase."""
from pathlib import Path
import sys
from hashlib import sha256
from rlottie_python import LottieAnimation
import numpy as np
import cv2 as cv

def bake(path,out):
    path=Path(path);out=Path(out)
    digest=sha256(path.read_bytes()).hexdigest()
    if not digest.startswith('05c567e41ad7'):raise ValueError('Unexpected SUPER reaction')
    out.mkdir(parents=True,exist_ok=True)
    movie=LottieAnimation.from_tgs(str(path))
    for age in range(45):
        phase=round(age/.342)
        sample=movie.render_pillow_frame(phase,width=800,height=800)
        image=cv.resize(np.asarray(sample),(400,400),interpolation=cv.INTER_AREA)
        bgra=cv.cvtColor(image,cv.COLOR_RGBA2BGRA)
        if not cv.imwrite(str(out/f'{age:03}.png'),bgra):raise OSError(out)

if __name__=='__main__':
    bake(*sys.argv[1:])
