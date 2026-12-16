"""One group message, a long press and a response from friends."""
import copy, json
from pathlib import Path


def story(s, ios):
    beats = {b['t']: b for b in s['beats']}
    out = [b for b in s['beats'] if b['t'] <= 0]
    def at(source, frame, rehearse=False):
        b = copy.deepcopy(beats[source])
        b['t'] = round(frame/60, 6)
        b.pop('note', None)
        if rehearse:
            b.pop('warmup', None)
        out.append(b)
        return b
    if ios:
        for b in out:
            if b.get('name') == 'playSticker':
                b['params'].update(rate=1.0, frame=150)
        at(7.435,43)['duration']=0.63
        at(7.995,110)
        at(9.05,180)
        at(3.3,261)['params'].update(duration=1.13)
        at(10.2,337)['params'].update(duration=1.05,offset=8)
        at(10.94,430)['hold']=0.97
        for n,f in zip((12.05,12.29,12.48,12.67,12.89),(516,531,544,556,570)):
            at(n,f)
        at(13.61,630)
        for b in s['beats']:
            if b['t']==15.914:
                b['t']=11.12
                if b.get('action')=='scroll': b['duration']=0.625
                out.append(b)
        at(15.983,689)
        at(16.45,717)
        at(17.0,750)
    else:
        for b in out:
            if b.get('name') == 'pinPackEmoji':
                b['params']['packs'].append('RoboEmoji')
        at(9.1,43,True)
        at(10.2,110,True)
        at(11.5,180,True)
        at(4.25,261,True)['params'].update(duration=1.13)
        at(5.92,337,True)['params'].update(section='Fox Emoji',duration=1.05)
        at(7.6,425)
        at(13.15,430)
        for n,f in zip((15.1,15.25,15.4,15.55,15.7),(539,548,557,566,575)):
            at(n,f)
        at(19.6,636,True)
        at(19.7,650,True)
        at(17.6,690)['params']['messages']=['🤚 Telemoji']
        for b in s['beats']:
            if b.get('name')=='restartCustomEmoji' and b['t']>0:
                b['t']=11.6
                out.append(b)
        at(20.95,717)
        at(21.0,720)
    s.update(beats=out, duration=12.0,frames=720)
    for key in list(s):
        if key.startswith('_'):
            del s[key]
    assert all(a['t']<=b['t'] for a,b in zip(out,out[1:]))


def apply(root):
    root=Path(root).resolve()
    p=root/'pipeline'
    if (root/'.git').exists() or '@PROJECT@' in (p/'tools/env.sh').read_text():
        raise ValueError('Use a prepared project copy from tools/prepare.py')
    for ios in (True,False):
        d=p/('review5-ios' if ios else 'review5-android')/'clips/infinite_reactions'
        script=d/('ios/script.json' if ios else 'script.android.json')
        if ios:
            profile=Path(root)/json.loads((p/'review5-ios/takes.json').read_text())['infinite_reactions']['options']['qr-assets']/'qr-studio.json'
        else:
            profile=d/'profile.android.json'
        data=json.loads(profile.read_text())
        packs=data['packs' if ios else 'emojiPacks']
        if not packs[0]['title'].startswith('Fox'):
            raise ValueError('Check the pinned packs')
        packs.insert(4,packs.pop(0))
        s=json.loads(script.read_text())
        story(s,ios)
        profile.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        script.write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
    path=p/'review5-android/recipes.json'
    x=json.loads(path.read_text())
    x['infinite_reactions'].update(and_frames=720,frames=720)
    path.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
