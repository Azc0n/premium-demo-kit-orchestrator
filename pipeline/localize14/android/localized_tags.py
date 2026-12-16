"""Apply Review 10 tag motion in the coordinates reported by the local client."""
import cv2 as cv
import numpy as np

SPRING=[0,.009,.049,.138,.277,.462,.654,.814,.929,.989,1.,.975,.933,.891,.856,.834,.821,.805,.77,.694,.578,.432,.276,.144,.046,.018,.004,-.004,-.006,-.003,0,0]
def phase(k,t):
    return t-31-30*(k-2) if 2<=k<=5 else -1
def weight(k,t):
    u=phase(k,t)
    if not 0<u<31:return 0.
    j=int(u)
    return SPRING[j]+(SPRING[j+1]-SPRING[j])*(u-j)
def ease(x):
    t=max(0.,min(1.,x))
    return t*t*(3.-2.*t)
def box(p):
    return [round(c*780/1206) for c in p['px']]
def shift(cell,x,y,s,dx=0):
    return cv.warpAffine(cell,np.float32([[s,0,(1-s)*x+dx],[0,s,(1-s)*y]]),(cell.shape[1],cell.shape[0]),flags=cv.INTER_CUBIC)
class Pulse:
    def __init__(self,edit):
        self.neutral=a=edit.still(0)
        self.tabs=[]
        self.groups=[]
        self.sign=-1 if edit.rtl else 1
        g=edit.start['folderTags']
        for p in g['tabs'][1:5]:
            x,y,w,h=box(p)
            if x+w>779:continue
            p0,p1=max(0,x-19),min(780,x+w+19)
            local=a[y-10:y+h+10,p0:p1]
            gray=cv.cvtColor(local,cv.COLOR_RGB2GRAY).astype('f')
            ink=local[10:10+h,x-p0:x-p0+w]
            dark=np.percentile(ink.reshape(-1,3),.5,axis=0)
            mask=np.clip((252-gray)/max(30,252-dark.mean()),0,1)
            mask[mask<.04]=0.
            mask[:8,:]=mask[12+h:,:]=0.
            mask[:,:x-p0-2]=mask[:,x-p0+w+2:]=0.
            tint=np.array(list(bytes.fromhex(p['colour'][1:])))
            self.tabs.append((p['filter'],y-10,y+h+10,p0,p1,mask,dark,tint,w))
        rows={}
        for p in g['pills']:
            x,y,w,h=box(p)
            if 1<x and y+h<1156 and x+w<779:rows.setdefault(y,[]).append((p['filter'],x,w,h))
        for y,row in rows.items():
            row.sort(key=lambda p:p[1],reverse=edit.rtl)
            h=max(p[-1] for p in row)
            l,r=min(p[1] for p in row),max(p[1]+p[2] for p in row)
            pad=max(p[2] for p in row)*.4+9
            l=max(0,int(l-(pad if edit.rtl else 8)))
            r=min(780,int(r+(8 if edit.rtl else pad)))
            slab=a[y-9:y+h+9,l:r].copy()
            pills=[]
            for k,x,w,hh in row:
                left=x-l
                cell=np.zeros_like(slab)
                roi=np.s_[7:11+hh,left-2:left+w+2]
                cell[roi]=255-slab[roi]
                slab[roi]=255
                pills.append((k,left+(w if edit.rtl else 0),9+hh/2,w,cell))
            self.groups.append((y-9,y+h+9,l,r,slab,pills))
    def __call__(self,i,f):
        d=ease((i-5)/23.)*ease((177-i)/23.)
        if not d:return f
        k=1-.70*d
        out=cv.convertScaleAbs(self.neutral,alpha=k,beta=255*(1-k))
        # Unmodified material and live animated status above the tabs.
        out[:100]=f[:100]
        out[100:188,171:286]=f[100:188,171:286]
        for key,t,b,l,r,mask,dark,tint,w in self.tabs:
            p=weight(key,i)
            u=phase(key,i)
            a=ease(min((u+.25)/10,(26-u)/10))
            s=1+min(.32,32/max(32,w))*p
            mat=np.clip(shift(mask,(r-l-1)/2,(b-t-1)/2,s),0,1)
            zone=out[t:b,l:r]
            keep=(mask>0)|(mat>0)
            color=dark*(1-a)+tint*a
            zone[keep]=np.uint8(.5+255-(255-color)*mat[keep,None])
        for t,b,l,r,slab,pills in self.groups:
            zone=cv.convertScaleAbs(slab,alpha=k,beta=255*(1-k))
            delta=0.
            for key,x,y,w,cell in pills:
                amount=.36*weight(key,i-1.35)
                layer=shift(cell,x,y,1.+amount,delta) if amount or delta else cell
                cv.subtract(zone,layer,zone)
                delta+=self.sign*amount*(w+3)
            out[t:b,l:r]=zone
        return out
