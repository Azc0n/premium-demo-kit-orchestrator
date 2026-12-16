"""Keep native backdrops diffused until their corresponding menus have left."""
from functools import lru_cache
import cv2 as cv
import numpy as np
from export import mix,smooth

def ramp(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)

def soften(frame,sigma):
    if sigma<.28:return frame
    factor=4 if sigma>=7 else 2 if sigma>=3.8 else 1
    if factor==1:return cv.GaussianBlur(frame,(0,0),sigma)
    reduced=cv.resize(frame,None,fx=1./factor,fy=1./factor,interpolation=cv.INTER_AREA)
    return cv.resize(cv.GaussianBlur(reduced,(0,0),sigma/factor),frame.shape[1::-1],interpolation=cv.INTER_LINEAR)

def language_picker(edit,i,f):
    # The native transition turns clear before the eight rows have left.
    # Use the actual selected menu at the start of release. Uncover the
    # underlying words only after the last legible menu letter has receded.
    scale=(.986,.944,.861,.742,.585,.413,.238,.103,.036)[i-451]
    origin=np.float32([1090.,408.])
    x,y=np.rint(origin+(np.float32([498.,492.])-origin)*scale).astype(int)
    w,h=round(660*scale),round(1128*scale)
    active=np.s_[y:y+h,x:x+w]
    source=edit.still(450)[492:1620,498:1158]
    under=edit.still(461)
    zone=np.s_[468:1643,431:1206]
    f[zone]=under[zone]
    j,k=np.ogrid[:h,:w]
    r=93.*scale
    corners=np.hypot(np.maximum(r-np.minimum(k,w-1-k),0.),np.maximum(r-np.minimum(j,h-1-j),0.))
    cover=ramp((r-corners)/2.5).astype('f')
    ink=smooth((459.-i)/5.)
    alpha=smooth((460.-i)/4.)
    field=np.zeros(f.shape[:2],'f')
    field[active]=cover*alpha
    shadow=soften(field,31*scale+7.)
    patch=f[zone]
    patch[:]=np.rint(patch*(1.-.115*shadow[zone][...,None])).astype('u1')
    front=cv.resize(source,(w,h),interpolation=cv.INTER_AREA)
    if i>453:front=soften(front,min(6.,(i-453)*.9))
    frosted=soften(under[active],18.)
    composite=mix(frosted,front,ink)
    cv.blendLinear(composite,f[active],field[active],1.-field[active],f[active])
    return f

def lift_draft(edit,i,f):
    # iOS leaves the previous three-line text over the new two-line bubble
    # and the input. Its position is fixed until the dissolve finishes.
    # Invert only the ink of the original preview with its measured opacity.
    if i<=613:
        zone=np.s_[1218:1402,268:970]
        panel=edit.still(595)[zone].astype('f')
        ink=np.clip((246.-panel[...,1])/225.,0.,1.)
        y,x=np.ogrid[1218:1402,268:970]
        ink*=ramp((x-269.)/5.)*ramp((969.-x)/6.)
        ink*=np.where(y>1335,ramp((697.-x)/9.),1.)
        target=f[zone]
        white=ramp((target[...,1].astype('f')-168.)/50.)
        clean=ramp((target[...,2].astype('f')-96.)/76.)
        amount=[14.,10.,6.9,4.6,2.8,1.3,.55][i-607]
        recovery=amount*ink*white*clean
        target[:]=np.rint(np.minimum(255.,target+recovery[...,None])).astype('u1')
    # The receding text menu leaves a tiny thumbnail below the microphone
    # after the editor is gone. Use the actual unobstructed background.
    zone=np.s_[1440:1467,1003:1077]
    y,x=np.ogrid[1440:1467,1003:1077]
    cover=ramp((x-1003.)/8.)*ramp((1076.-x)/9.)*ramp((y-1440.)/4.)*ramp((1466.-y)/4.)
    cv.blendLinear(edit.still(618)[zone],f[zone],cover.astype('f'),(1.-cover).astype('f'),f[zone])
    return f

@lru_cache(1)
def sent(edit):
    return lift_draft(edit,607,edit.still(607).copy())

def send_menu(edit,i,f):
    # Separate the defocus and reveal. Mixing both rendered text layouts
    # directly would show six baselines during the transition.
    step=i-594
    t=smooth(step/13.)
    out=smooth(step/8.45)
    old=edit.still(594)
    new=sent(edit)
    y=np.arange(len(f),dtype='f')[:,None]
    x=np.broadcast_to(np.arange(f.shape[1],dtype='f')[None,:],f.shape[:2])
    # Preserve the original resting keyboard. Move the chat in the same
    # direction as its last native 8.3 pt trip into the live burst.
    rise=117.*((13.-step)/13.)**1.2
    follow=ramp((y-300.)/156.)*ramp((1480.-y)/194.)
    yy=np.broadcast_to(y-rise*follow,f.shape[:2])
    chat=cv.remap(new,x,yy,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    chat=soften(chat,45.*(1.-smooth((step-4.)/9.)))
    if out<1.:
        shift=out*122.
        yy=np.broadcast_to(y-shift*ramp((y-190.)/124.),f.shape[:2])
        pane=cv.remap(old,x,yy,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        pane=soften(pane,19.*smooth(step/7.))
        chat=mix(pane,chat,out)
    # Keep the Dynamic Island sharp throughout the transition.
    crown=mix(old[:189],new[:189],t)
    alpha=ramp((y[:189]-146.)/42.)[...,None]
    chat[:189]=np.rint(crown+(chat[:189].astype('f')-crown)*alpha).astype('u1')
    return chat

def payment(edit,i,f):
    # Keep the original alert and system materials. iOS begins reducing
    # the glass opacity before removing the balance and confirmation copy.
    opening=i<630
    a,b=(590,604) if opening else (679,692)
    before=edit.still(a)
    after=edit.still(b)
    t=smooth((i-a)/(b-a))
    end=1542 if opening else 1480
    y,x=np.ogrid[:end,:1206]
    card=np.s_[451:end,:]
    chip=np.s_[151:378,251:950]
    plateau=mix(before[:end],after[:end],t)
    def diffuse(zone,a,b,section_distance,span):
        u=smooth((i-a)/(b-a))
        blur_from=smooth((i-a)/(0.50*(b-a)))
        blur_to=smooth((b-i)/(0.52*(b-a)))
        front=before[zone]
        back=after[zone]
        amount=1.-u if not opening else u
        # A slight settling motion in the modal sheet. The label in the
        # title bar keeps its position inside the original system capsule.
        if zone==card:
            settle=.948+.052*smooth(amount/.68)+.006*np.sin(np.pi*smooth((amount-.39)/.61))
            p=cv.getRotationMatrix2D((603.,533.),0.,settle)
            def transform(tile):
                return cv.warpAffine(tile,p,tile.shape[1::-1],flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            if opening:back=transform(back)
            else:front=transform(front)
        src=soften(front,span*blur_from)
        dst=soften(back,span*blur_to)
        keep=ramp(section_distance[zone]/18.).astype('f')
        cv.blendLinear(mix(src,dst,u),plateau[zone],keep,1.-keep,plateau[zone])
    section=np.minimum((533. if opening else 492.)-np.abs(y-985.),517.-np.abs(x-603.))
    label=np.minimum(111.-np.abs(y-260.),330.-np.abs(x-603.))
    diffuse(card,a,b,section,25.)
    diffuse(chip,a+2,b,label,12.)
    # The input and the bubble leaving it remain live simulator pixels.
    alpha=ramp((end-y)/36.).astype('f')
    alpha=np.broadcast_to(alpha,plateau.shape[:2])
    cv.blendLinear(plateau,f[:end],alpha,1.-alpha,f[:end])
    return f

def paid_toast(edit,i,f):
    # Actual undo capsule after the second payment. Phase out the sharp
    # moving text underneath before revealing the second line of the toast.
    y,x=np.ogrid[:162,:1134]
    shape=81.-np.hypot(np.maximum(np.abs(x-566.5)-486.,0.),y-80.5)
    zone=np.s_[378:540,36:1170]
    ink=smooth((i-834.)/9.)
    frost=smooth((i-831.)/6.)
    blur=soften(f[344:576],26.)[34:196,36:1170]
    plate=edit.still(844)[zone]
    glass=mix(blur,soften(plate,6.*(1.-ink)),ink)
    alpha=(ramp(shape/2.2)*frost).astype('f')
    cv.blendLinear(glass,f[zone],alpha,1.-alpha,f[zone])
    return f

def checklist(edit,i,f):
    # Recents and the form share a moving sheet. Register its measured
    # top edge before fading either of the two centre titles.
    top=(214,216,219,222,228,233,236,239,241,243,243)[i-85]
    start=edit.still(84)
    finish=edit.still(96)
    u=smooth((i-84)/12.)
    def merge(y0,y1,x0,x1,radius):
        def part(img,dy):return img[y0+dy:y1+dy,x0:x1]
        a=part(start,213-top)
        b=part(finish,243-top)
        alpha=smooth((i-84)/5.5)
        beta=smooth((96-i)/5.5)
        src=soften(a,alpha*radius)
        dst=soften(b,beta*radius)
        return mix(src,dst,u)
    title=np.s_[top+55:top+162,368:838]
    f[title]=merge(top+55,top+162,368,838,12.)
    # Preserve the live bottom tab bar and its glass travelling highlight.
    y0=top+189
    y,x=np.ogrid[y0:1775,:1206]
    dist=np.hypot(np.maximum(np.abs(x-603.)-440.,0.),y-1656.)
    mask=ramp((dist-87.)/15.)*ramp((y-y0)/12.)*ramp((1775.-y)/30.)
    mask=mask.astype('f')
    body=merge(y0,1775,0,1206,16.)
    dest=f[y0:1775]
    cv.blendLinear(body,dest,mask,1.-mask,dest)
    return f

@lru_cache(1)
def before_menu(edit):
    a=edit.still(54)
    sharp=a.astype('f')-soften(a,21.).astype('f')
    hi=a[:,:,1].astype('f')
    contrast=hi-cv.GaussianBlur(hi,(0,0),5.)
    energy=cv.boxFilter(contrast*contrast,-1,(91,91))
    return sharp,contrast,energy

def present_menu(edit,i,f):
    # The first part of UIKit's material transition dilutes a *sharp* copy
    # of the chat and keyboard. Register that layer against the stationary
    # source, estimate its remaining opacity and remove just its detail.
    # Leave the menu title, keyboard edge, reactions and held bubble live.
    sharp,ink,energy=before_menu(edit)
    weight=(.91,.815,.706,.598,.478,.36,.268,.193,.143,.112,.084,.066,.052,.037,.028,.022,.016,.013,.009,.006)[i-62]
    y=np.arange(1809,dtype='f')[:,None]
    zone=ramp((y-150.)/45.)*ramp((1180.-y)/31.)+ramp((y-1390.)/24.)
    shade=f[:,:,1].astype('f')
    current=shade-cv.GaussianBlur(shade,(0,0),5.)
    corr=cv.boxFilter(ink*current,-1,(91,91))
    amount=np.clip(corr/(energy+3.),0.,weight)
    amount*=ramp(energy/26.)*zone*smooth((i-61.)/5.)
    f[:]=np.clip(np.rint(f-sharp*amount[...,None]),0.,255.).astype('u1')
    return f

def gallery_tabs(i,f):
    # The gallery grid lines are still visible behind the translucent
    # attachment bar in the native simulator. Keep the moving selector,
    # the Gallery glyph and the original tab names at full resolution.
    steps=(202,171,135,111,89,71,56,43,32,28,16,10,6,3,1)
    top=1557+(steps[i-32] if i<47 else 0)
    height=min(1809-top,186)
    tile=f[top:top+height,66:1140]
    raw=tile.astype('f')
    y,x=np.ogrid[:height,:1074]
    edge=np.hypot(np.maximum(np.abs(x-536.5)-444.,0.),y-92.5)
    alpha=ramp((91.-edge)/5.).astype('f')
    glyph=ramp((raw[...,1]-88.)/82.) * ramp((88.-raw[...,2]+raw[...,1])/55.)
    weight=alpha*glyph
    textless=cv.resize(np.dstack((raw*weight[...,None],weight)),(179,max(2,height//6)),interpolation=cv.INTER_AREA)
    blurred=cv.resize(cv.GaussianBlur(textless,(0,0),4.),tile.shape[1::-1])
    plate=np.clip(blurred[...,:3]/np.maximum(.0001,blurred[...,3:]),0.,255.)
    u=smooth((97.-i)/9.)
    # Keep the animated active glass above the frosted grid. Its shadow
    # and the tint on Gallery have their own opacity through the transition.
    cursor=(184.,232.,296.,376.,467.,557.,648.,735.,819.,891.,943.,979.,1000.,1015.)[max(0,i-83)]
    distance=np.hypot(np.maximum(np.abs(x+66.-cursor)-29.,0.),y-92.)
    on=ramp((87.-distance)/6.).astype('f')
    weight*=1.-on*(.59+.41*smooth((i-83.)/3.))
    tint=4.*on*(1.-smooth((i-83.)/3.))
    tile[:]=np.rint(raw+(plate-raw-tint[...,None])*weight[...,None]*.96*u).astype('u1')
    return f
