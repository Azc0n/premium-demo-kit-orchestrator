"""Create a fresh, relocatable iOS simulator project for the 17 scenes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import cv2 as cv
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import prepare

def keyboard(folder):
    # The capture has opaque keyboard corners from a different chat.
    # Preserve the keyboard glass. The real current background shows through.
    image=folder/'keyboard.png'
    native=cv.imread(str(image),cv.IMREAD_COLOR)
    alpha=np.full(native.shape[:2],255,np.uint8)
    for side in [1,-1]:
        part=native[:112,::side][:,:112]
        hue=part[...,1].astype(float)-part[...,0]
        mask=np.uint8(np.clip((26-hue)/17.,0.,1.)*255)
        alpha[:112,::side][:,:112]=cv.GaussianBlur(mask,(3,3),.53)
    x=np.arange(1206)
    edge=(np.minimum(x,1205-x)>94)
    for y,weight in enumerate((15,46,103,165,241)):
        alpha[y,edge]=weight
    if not cv.imwrite(str(image),np.dstack([native,alpha])):
        raise OSError(image)

def movie(source,folder):
    # Framing leaves the complete video and its two-line caption clear of
    # the 8 pt composer inset on a 402 x 603 pt viewport.
    clip,thumb=folder/'drone-crop.mp4',folder/'drone-crop.jpg'
    common=['ffmpeg','-v','error','-nostdin','-y','-i']
    subprocess.run(common+[source,'-vf','crop=474:400:30:0','-an','-c:v','libx264',
                          '-threads','3','-preset','fast','-crf','12','-pix_fmt','yuv420p',clip],check=True)
    subprocess.run(common+[clip,'-vframes','1','-q:v','2',thumb],check=True)

def apply(project):
    directory=project/'pipeline/review5-ios'
    clips=project/'pipeline/clips'
    index=json.loads((directory/'takes.json').read_text())
    def folder(name):
        return directory/index[name]['dir']
    edits=(HERE/'changes.json').read_text().replace('{project}',str(project)).replace('{root}',str(ROOT))
    changes=json.loads(edits)
    for scene,files in changes.items():
        for name,fields in files.items():
            path=folder(scene)/name
            data=json.loads(path.read_text())
            for keys,value in fields:
                node=data
                for item in keys[:-1]:
                    node=node[item]
                if value=={"remove":True}:
                    node.pop(keys[-1],None)
                else:
                    node[keys[-1]]=value
            path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    keyboard(folder('effects'))
    movie(clips/'more_upload/assets/review/drone.mp4',folder('more_upload'))
    article=(clips/'rich_formatting/article.md').read_text()
    article=article.replace('assets/photos/dubai-skyline.jpg','assets/review/dubai.jpg')
    (folder('rich_formatting')/'article-review.md').write_text(article)
    return list(changes)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dest',type=Path,default=ROOT/'.local/capture-review8-ios17')
    args=ap.parse_args()
    project=prepare.expand(args.dest.expanduser().resolve(),current=True)
    scenes=apply(project)
    prepare.verify(project)
    print(len(scenes),'take scripts ready at',project)

if __name__=='__main__':main()
