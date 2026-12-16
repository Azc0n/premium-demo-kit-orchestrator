"""The original SceneKit badge with a continuous trajectory in display space.
One set of poses is shared between platforms. Scale, path and spin are
independent. Never express the motion relative to a moving navigation bar.
"""
from pathlib import Path
from math import sin,cos,pi,exp
import sys,json,subprocess,os
import cv2 as cv
import numpy as np
HERE=Path(__file__).resolve().parent
N=[58,51]
SAMPLES=[(-.10,.22),(0.,.56),(.10,.22)]
def ease(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)
def beta(t,a,b):
    q=a/(a+b)
    return (t/q)**a*((1.-t)/(1.-q))**b
def motion(way,n):
    t=max(0,min(1,n/N[way]))
    # Integrated velocity with zero derivatives at both static badges.
    speed = 6.25 if way else 7.21
    p=1.-(1.-t)**speed*(1.+speed*t)
    q=1.-(1.-t)**5.77*(1.+5.77*t)
    lift=beta(t,1.95,6.7) if way else beta(t,2.08,5.27)
    phase=ease(t/.155)*(1.-ease((t-.53)/.38))
    # One turn each way. The departure exposes the face at peak scale.
    # The return spends longer facing the reader before banking away.
    if way:
        turn=1-(1-t)**4*(1.+4*t+10*t*t)
    else:
        turn=1-(1-t)**5.85*(1.+5.85*t)
    yaw=2*pi*turn*(-1 if way==0 else 1)
    tilt=(.138 if way==0 else -.155)*lift
    roll=(-.125 if way==0 else .129)*sin(2*pi*t)*phase
    glint=(2*ease((t-.101)/.34)-1)*2.15
    return dict(yaw=yaw,tilt=tilt,roll=roll,glint=glint,blend=(1-p if way else p),phase=phase),p,q,lift

def render(scene,dest):
    dest.mkdir(exist_ok=True,parents=True)
    poses=[]
    for way,limit in enumerate(N):
        for i in range(limit+1):
            for j,(dn,wt) in enumerate(SAMPLES):
                spec=motion(way,i+dn)[0]
                poses.append(dict(spec,name=f'{way}_{i}_{j}'))
    path=dest/'poses.json'
    path.write_text(json.dumps(poses,indent=1))
    subprocess.run(['swiftc','-suppress-warnings','-O',str(HERE/'star.swift'),'-o',str(dest/'draw')],check=True)
    subprocess.run([str(dest/'draw'),str(scene),str(dest),str(path),'832'],check=True)
    ref=cv.imread(str(dest/'0_0_1.png'),-1)
    x,y,w,h=cv.boundingRect((ref[:,:,3]>127).astype('uint8'))
    print('Face:',x,y,w,h,flush=True)
    (dest/'box.json').write_text(json.dumps([x+w/2,y+h/2,h]))

def paint(frame,dest,way,n,header,row):
    a,b=(row,header) if way else (header,row)
    ref=json.loads((dest/'box.json').read_text())
    s=frame.shape[1]/780.
    centerX,centerY,h0=ref
    layers=[]
    for j,(dn,weight) in enumerate(SAMPLES):
        spec,p,q,lift=motion(way,n+dn)
        x=(a[0]*(1-q)+b[0]*q+(25 if way else -24)*lift)*s
        y=(a[1]*(1-p)+b[1]*p)*s
        size=((1-p)*a[2]+p*b[2]+(243 if way else 286)*lift)*s
        k=size/h0
        origin=(round(x-425*k-3),round(y-425*k-3))
        sprite=cv.imread(str(dest/f'{way}_{n}_{j}.png'),-1)
        assert sprite.shape==(832,832,4)
        # Reduce the sideways wobble caused by a slightly off-axis pivot.
        moments = cv.moments(sprite[:, :, 3])
        x0 = centerX + .54*lift*(moments['m10']/moments['m00']-centerX)
        y0 = centerY + .47*lift*(moments['m01']/moments['m00']-centerY)
        layers.append((sprite,x,y,k,weight,origin,x0,y0))
    x1,y1=np.maximum((0,0),np.min([l[5] for l in layers],axis=0))
    x2,y2=np.minimum(frame.shape[1::-1],np.ceil(np.max([(x+430*k+2,y+430*k+2) for _,x,y,k,*_ in layers],axis=0)).astype(int))
    region=frame[y1:y2,x1:x2]
    accum=np.zeros((*region.shape[:2],4),'f')
    for sprite,x,y,k,weight,_,x0,y0 in layers:
        # Premultiply before moving the silhouette to avoid dark edge pixels.
        f=cv.cvtColor(sprite,cv.COLOR_BGRA2RGBA).astype('f')
        f[:,:,3:]/=255.
        f[:,:,:3]*=f[:,:,3:]
        side=max(16,int(round(832*k*1.42)))
        reduced=cv.resize(f,(side,side),interpolation=cv.INTER_AREA)
        m=k*832/side
        affine=np.float32([[m,0,x-x1-k*x0+(m-1)*.5],[0,m,y-y1-k*y0+(m-1)*.5]])
        accum+=weight*cv.warpAffine(reduced,affine,(x2-x1,y2-y1),flags=cv.INTER_CUBIC)
    # Light contact shadow in the middle of the flight.
    alpha=np.clip(accum[:,:,3:],0,1)
    lift=motion(way,n)[-1]
    if lift>.03:
        small=cv.resize(alpha,(max(1,alpha.shape[1]//5),max(1,alpha.shape[0]//5)),interpolation=cv.INTER_AREA)
        shadow=cv.GaussianBlur(small,(0,0),3.4*s)
        shadow=cv.resize(shadow,alpha.shape[1::-1])
        shadow=np.roll(shadow,round(7*s),0)
        region[:]=np.rint(region*(1-shadow[:,:,None]*lift*np.float32([.12,.15,.06]))).astype('uint8')
    region[:]=np.rint(np.clip((1-alpha)*region+accum[:,:,:3],0,255)).astype('uint8')

if __name__=='__main__':render(Path(sys.argv[1]),Path(sys.argv[2]))
