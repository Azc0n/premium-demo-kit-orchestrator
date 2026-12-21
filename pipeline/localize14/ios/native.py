"""Prepare and capture localized iOS takes against the real simulator client."""
import os, json, sys, time, subprocess, re, shutil
import gzip
from pathlib import Path
R=Path(__file__).resolve().parents[3]
P=Path(__file__).resolve().parent
I=Path(os.getenv('IOS_DEMO_ROOT',R/'.local/locale14/ios')).resolve()
C=I/'catalog/project' if (I/'catalog/project/pipeline/review5-ios/takes.json').is_file() else I/'project'
BASE=C/'pipeline/review5-ios'
ASSETS=R/'pipeline/assets/language-packs'
sys.path.insert(0,str(R/'pipeline/tools'))
import generate_l10n as g
sys.path.insert(0,str(P.parent/'ui'))
from targets import for_targets, localize_quick_replies, complete_translations
def read(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def locate(path):
    for root in [I.parent/'ui',ASSETS,I.parent]:
        f=root/path
        if f.is_file():return f
    raise FileNotFoundError(path)

def stage_voice_reaction(dst):
    """Play one press in the moving native reaction chip, including its return."""
    target = dst/'voice-reactions'/'👍'
    target.mkdir(parents=True, exist_ok=True)
    with gzip.open(R/'pipeline/clips/voice_to_text/assets/thumbsup-activate.tgs') as src:
        press = json.load(src)
    layer, = press['layers']

    def eased(points):
        keys = [dict(t=t, s=values) for t, *values in points]
        for key in keys[:-1]:
            key.update(o=dict(x=[.33]*3, y=[0]*3), i=dict(x=[.67]*3, y=[1]*3))
        return dict(a=1, k=keys)

    # Marat's press lifts, holds, then settles at the native glyph size.
    # Compensate for the upward swing within the 512 px sticker canvas.
    layer['ks']['s'] = eased([(t, s, s, 100) for t, s in
                               [(0, 64), (9, 97), (16, 113), (29, 94), (46, 94), (60, 64)]])
    layer['ks']['p'] = eased([(0, 256, 252, 0), (10, 256, 254, 0),
                              (19, 256, 311, 0), (29, 256, 252, 0)])

    def save(name, animation):
        data = json.dumps(animation, separators=(',', ':')).encode()
        (target/name).write_bytes(gzip.compress(data, mtime=0))

    # A MINI WebP replaces the animated center. An omitted around role
    # falls back to another copy of the press over the avatar.
    save('Reaction MINI.tgs', press)
    # Both roles must have the same lifetime. The client hides the moving
    # center as soon as the surrounding effect ends.
    save('SUPER.tgs', dict(press, assets=[], layers=[]))


def stage_voice_media(dst, profile):
    stage_voice_reaction(dst)
    video, = (msg['media'] for msg in profile['arrivals'] if msg['media']['type'] == 'round')
    # The source contains 79 silent frames. Give them one continuous pass
    # through the expanded circle, including the 2s progress stroke. This
    # changes only input timestamps and copies the original H.264 packets.
    movie = dst/'lane-preview.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-itsscale', '2.5',
                    '-i', video['path'], '-an', '-c:v', 'copy', '-movflags', '+faststart',
                    str(movie)], check=True)
    video['path'] = str(movie.resolve())


def prepare_translation_history(script, lang):
    """Keep the original actions, independent of the catalog timecodes."""
    beats = script['beats']
    scrolls = [i for i, b in enumerate(beats) if b['action'] == 'scroll']
    if (scrolls != [1, 3, 4, 7, 9, 13, 14] or beats[4].get('params', {}).get('toMessage') != 2
            or beats[7].get('params', {}).get('toMessage') != 2):
        raise ValueError('Expected the channel return and the two group replies')
    # The translated row can be recycled while it enters the viewport.
    # Measure distance once, without chasing its live top every other tick.
    offsets = {'en':1183,'ar':953,'de':1116,'es':1138,'fa':975,'fr':1024,'id':1183,'it':1003,
               'he':912,'ko':841,'ms':1183,'nl':1115,'pl':1113,'ru':1276,'tr':1069,
               'uk':1252,'uz':1137,'pt-br':1183}
    if lang in offsets:
        beats[4].pop('params')
        beats[4]['by'] = beats[3]['by'] - offsets[lang]
    else:
        beats[4]['params']['track'] = False
    if lang in ('uk', 'be', 'pl', 'kk'):
        from targets import menu_language
        beats[12]['target'] = 'contextMenu.item:' + menu_language(lang)
    # No extra forward scroll or corrections under the translating text.
    # The replies share one lower edge through both changes of language.
    # In English the list hits its upper limit after 175 pt of travel.
    # End the curve there so the last 43 pt do not run against the stop.
    beats[7]['params']['topOffset'] = 303 if lang == 'en' else 346
    script['beats'] = [b for i, b in enumerate(beats) if i not in (3, 9, 13, 14)]


def prepare(lang,key,destination=None):
    ent=read(BASE/'takes.json')[key]
    if not ent.get('portable'):raise RuntimeError('Run rebuild.py bootstrap for the current scene catalog')
    source=C
    base=BASE/ent['dir']
    scene=key.split('/')[0]
    dst=(destination or I/'prep')/lang/scene/'ios'
    if key!=scene:dst=dst/key.split('/')[-1]
    dst.mkdir(exist_ok=True,parents=True)
    if (base/'assets').exists() and not (dst/'assets').exists():(dst/'assets').symlink_to((base/'assets').resolve())
    tr={'Family':'Family','23 y.o. designer from San Francisco':'23 y.o. designer from San Francisco'} if lang=='en' else read(locate('translations/'+lang+'.json'))
    extra=I.parent/'extra'/(lang+'.json')
    if extra.exists():tr.update(read(extra))
    ui=read(ASSETS/'ui_targets_map.json')['targets']
    from scene_strings import dialogue
    from take_strings import for_take
    tr=dialogue('ios',lang,scene,tr)
    strings=for_take(lang,key,locate('ios/'+lang+'.strings'),dst)
    labels=for_targets(g.parse_ios_strings(str(strings)))
    peers={k:tr.get(k,k) for k in ['Sweet Bakery','Sweet Bakery 🍰','Premium User']}
    obj=read(base/'profile.json')
    if lang=='en' and scene=='saved_tags':
        from scene_strings import english_party
        obj=english_party(obj)
    for group in (*obj.get('channels',[]),*obj.get('groups',[])):
        if isinstance(group,dict) and group.get('title') in tr:peers[group['title']]=tr[group['title']]
    for peer in obj.get('contacts',[]):
        name=(peer.get('firstName','')+' '+peer.get('lastName','')).strip()
        if name and name in tr:peers[name]=tr[name]
    def folded(s):
        return re.sub(r'\s+', ' ', s.replace('– there','–there').replace('’',"'").replace('­','').strip())
    for k,v in tr.copy().items():
        if isinstance(v,str) and '](tg://emoji?name=' in k:tr[k.replace(')[',') [')]=v.replace(')[',') [')
    normalized={folded(k):val for k,val in tr.items() if isinstance(val,str)}
    def aliases(o):
        if isinstance(o,dict):
            for val in o.values():aliases(val)
        elif isinstance(o,list):
            for val in o:aliases(val)
        elif isinstance(o,str) and o not in tr and folded(o) in normalized:tr[o]=normalized[folded(o)]
    aliases([obj,read(base/'script.json')])
    for x,y in tr.copy().items():
        if x.startswith('Hi, I need a flower bouquet for my girlfriend Ariel.') and '🪼' in x and 'tg://' in x:
            msg='Hi, I need a flower bouquet for my girlfriend Ariel. [🌷](tg://emoji?name=jellyfish)\n\nI guess she likes water lilies, kelp and corals [🌸](tg://emoji?name=coral)'
            tr[msg]=y.replace('[🪼](tg://emoji?name=jellyfish)','').replace('🪸','🌸').replace('\n\n',' [🌷](tg://emoji?name=jellyfish)\n\n')
        if x.startswith('Thursday I can') and not '🌛' in x:tr.setdefault('Friday evening or Saturday at noon?',y)
        if '](tg://emoji?name=' in x:tr[x.replace(')[',') [')]=y.replace(')[',') [')
    if extra.exists():tr.update(read(extra))
    if lang=='en':
        profile=obj
        script=read(base/'script.json')
        script['language']='en'
    else:
        profile=g.translate_profile_obj(obj,tr,scene,lang,peers)
        if scene=='ai_compose':
            g.fix_ai_compose_profile(profile,tr)
            from ai_labels import short_labels
            short_labels(profile,lang)
        script=g.localize_script(read(base/'script.json'),'ios',lang,ui,labels,tr,peers,scene)
    if scene=='folder_tags':
        # All five localized folder titles have to fit during the 1.287x
        # pulse. Set the native item padding before recording so even the
        # final glyph is present in the source, rather than a clipped tile.
        inset={'de':11,'nl':7,'pt-br':10,'ms':8,'id':8,'uk':10,
               'uz':7,'pl':7,'tr':11,'kk':11}.get(lang)
        if inset is not None:
            profile['folderTabInset']=inset
    if scene=='rich_formatting' and lang!='en':
        # The native editor formats block 2, after the title and a blank
        # paragraph. The initial typing sequence is separate from the
        # article Markdown that supplies the rest of the document.
        for beat in script['beats']:
            if beat.get('action')=='type' and '\n' in beat.get('text',''):
                title,_,intro=beat['text'].partition('\n')
                title=title.replace(' 🇦🇪','\u00a0🇦🇪')
                beat['text']=title+'\n\n'+intro.lstrip('\n')
    if scene=='no_ads':
        from channel_scroll import lengthen,offsets
        lengthen(script,offsets(I,lang))
    if scene=='voice_to_text' and lang=='fr':
        # Keep the French question and its punctuation together in the
        # outgoing iOS transcription, including the reaction transition.
        profile['voiceToText']['outgoingTranscription']='La sriracha douce, ça va\u202f?'
    if scene=='animated_emoji' and lang in {'kk','be'}:
        # The compositor sometimes falls back to 45 Hz during slideReset.
        # Capture two native exposures per final step on that gesture. The
        # hidden keyboard tap and all visible touches keep their own clocks.
        start=next(b['t'] for b in script['beats'] if b.get('name')=='slideReset')
        for beat in script['beats']:
            if beat.get('name')=='slideReset':
                beat['params']['duration']*=2
            elif beat.get('name')=='playSticker' and beat['t']>start:
                beat['t']=round(2*beat['t']-start,6)
                beat['params']['rate']*=.5
            elif beat['t']>start:
                beat['t']=round(beat['t']+.6,6)
        script.update(duration=8.1,frames=486)
    if scene=='ai_compose':
        # Time the last fully visible glyph to the same beat as the short
        # English draft. Match grapheme clusters, not UTF-8 byte counts.
        import unicodedata
        drafts=[b for b in script['beats'] if b.get('action')=='type']
        from drafts import prepare_lines
        prepare_lines(drafts,profile,lang)
        for b,duration in zip(drafts,(1.59,1.58)):
            count=sum(not unicodedata.combining(ch) and ch not in ('\u200c','\u200d') for ch in b['text'])
            gap=(duration-.207)/max(1,count-1)
            b['stagger']=round(min(.052,max(.0132,gap)),6)
            b['params'].update(glyph=.207,blur=True,growLines=True)
    if scene=='translations':
        if lang!='en':complete_translations(profile,script,lang,tr)
        prepare_translation_history(script,lang)
    # Preserve release and menu selection times. Offset the recognizer
    # against real grid settling and locale-specific menu creation latency.
    # The earliest press is still after scrollReactionPanel ends at 6.803 s.
    if scene=='emoji_status' and lang in ('uk','id','ms'):
        for beat in script['beats']:
            if beat.get('action')=='press' and beat.get('target')=='status.item:duck-hat':
                delay={'uk':4,'id':11,'ms':5}[lang]/60.
                beat.update(t=round(beat['t']+delay,4),hold=round(beat['hold']-delay,4))
    if scene in ('business_bots','business_links'):
        # Keep the last character on the same native tick as English.
        # The bot URL and sheet controls retain their original timings.
        import unicodedata
        onset=.009*30 if scene=='business_bots' else .00682*105
        for beat in script['beats']:
            if beat.get('action')=='type' and beat.get('target')=='composer.input':
                letters=sum(not unicodedata.combining(ch) and ch!='\u200c' for ch in beat['text'])
                if scene=='business_links' and lang in ('ar','fa','he'):
                    # RollIn merges decreasing glyph rectangles into one
                    # strip. Native incremental typing shapes the connected
                    # script on each update, including the final character.
                    beat['rollIn']=False
                    onset=.815
                    if lang=='fa':
                        # As in the English take, keep the four line starts
                        # evenly spaced. The same text must come back when
                        # the site's link is opened in the second chat.
                        draft=beat['text']
                        spaces=[i for i,ch in enumerate(draft) if ch==' ']
                        cuts={min(spaces,key=lambda i:abs(i-len(draft)*j/4.)) for j in (1,2,3)}
                        beat['text']=''.join('\n' if i in cuts else ch for i,ch in enumerate(draft))
                        for link in profile['businessLinksDemo']['resolve'].values():
                            if link.get('message')==draft:link['message']=beat['text']
                beat['stagger']=round(onset/max(1,letters-1),7)
    if scene=='more_upload' and lang=='id':
        # The last line shares the 28 pt inset composer with emoji and send.
        # Keep the Indonesian wording and let UIKit lay out the shorter last
        # line identically for the initial draft and the closing reveal.
        for beat in script['beats']:
            if beat.get('action')=='type' and beat.get('target')=='composer.input':
                beat['text']=beat['text'].replace('gampang\nbuat video ', 'gampang buat video\n')
    if scene=='faster_download' and lang in ('fa','kk','ko','ar','he'):
        # Localized captions add or remove a line, and RTL scripts use
        # taller glyph metrics. Ask the chat history to pin the next clip
        # at the same physical row as in English after the first scroll.
        for beat in script['beats']:
            if beat.get('action')=='scroll' and beat.get('target')=='chat' and 'by' in beat:
                beat.pop('by')
                beat['params']={'toMessage':6,'topOffset':359.+1./3.}
    if scene=='wallpapers':
        # The unlocked Apply button is at rest. Move that idle interval
        # into the live conversation so the sticker keeps playing while
        # the viewer reads the new wallpaper message, before the reply.
        from wallpaper_clock import READING
        for beat in script['beats']:
            if 564<=round(60*beat['t'])<=672:
                beat['t']=round(beat['t']-READING/60.,6)
            if beat.get('name')=='deliver':beat['params']['now']=True
    if scene=='quick_replies':
        localize_quick_replies(profile,script,lang)
        for beat in script['beats']:
            if beat.get('action')!='type' or not beat.get('params',{}).get('filterOnce'):continue
            # The client filters after the final character's delay
            # plus 35% of its roll. Short and long shortcuts must have
            # the same last onset, including the two-letter Korean name.
            letters=len(beat['text'])
            beat['stagger']=round(.320/max(1,letters-1),4)
            beat['params']['glyph']=.157

    for b in script['beats']:
        params=b.get('params',{})
        for k in ('group','channel'):
            if isinstance(params.get(k),str):params[k]=peers.get(params[k],params[k])
        if scene=='emoji_status' and b.get('name')=='videoChatSetup':
            # The male designer's about line is embedded in the call's
            # synthetic participant list rather than the profile contacts.
            about='23 y.o. designer from San Francisco'
            short={'de':'Designer aus San Francisco, 23', 'es':'Diseñador de San Francisco, 23 años',
                   'pl':'Projektant z San Francisco, 23 lata', 'he':'מעצב בן 23 מסן פרנסיסקו',
                   'kk':'Сан-Франциско, дизайнер, 23 жаста', 'tr':'Tasarımcı, 23, San Francisco'}
            for person in params.get('participants',[]):
                if person.get('about')==about:person['about']=short.get(lang,tr[about])
        if scene=='emoji_status' and params.get('target')=='settings.row:Set Emoji Status':
            params['target']='settings.row:'+labels['PeerInfo.SetEmojiStatus']
        if scene=='gifts' and b.get('target')=='sheet.button:OK':b['target']='sheet.button:'+labels.get('Common.OK','OK')
        if scene=='infinite_reactions':
            def localized(value):
                if not isinstance(value,str):return value
                return g.localize_target('chat.message:'+value,'ios',lang,ui,labels,tr,peers,scene).split(':',1)[1]
            if 'message' in params:params['message']=localized(params['message'])
            if 'messages' in params:params['messages']=[localized(item) for item in params['messages']]
        if b.get('peer') in peers:b['peer']=peers[b['peer']]
        if 'rows' in b.get('params',{}):
            b['params']['rows']=[peers.get(item,item) if isinstance(item,str) else item for item in b['params']['rows']]
        for k in ('row','from','onto','peer'):
            params=b.get('params',{})
            if params.get(k) and isinstance(params[k],str) and params[k] in peers:params[k]=peers[params[k]]
    if scene=='infinite_reactions':
        # All taps refer to the waving-hand message. Its localized festival
        # title changes in Hebrew and Belarusian. Use the visible emoji prefix.
        script=json.loads(json.dumps(script,ensure_ascii=False).replace('🤚 Telemoji Fest','🤚'))
    if scene=='saved_tags':
        # The native seed rounds a relative age to integral seconds. Keep
        # the photo album away from the boundary of its displayed minute.
        for group in profile.get('groups',[]):
            if Path(group.get('avatarPath','')).name=='ny24-party.jpg':
                for message in group.get('messages',[]):
                    if message.get('time')=='9:40 PM' and message.get('media',{}).get('type')=='album':
                        message['time']='9:40:30 PM'
        from targets import menu_checkmark
        profile['customEmoji']['t05✅']=str(menu_checkmark(R/'.local/locale14/ios/emoji'))
        # The magnifier has no text label on some app language packs.
        script['beats'][6]['target']=[364,86]
    if scene=='animated_userpics':
        script['warmup']=False
        # Decode the 480 source pictures before the clip's live clock.
        script['lead']=13.5
        script['beats'][0]['t']=-13.2
    if scene=='advanced_chat_management':
        for b in script['beats']:
            if b.get('name') in ('archivePrepare','archiveFly'):b['params']['archiveRow']=labels['ChatList.ArchivedChatsTitle']
            if b.get('name')=='dragTab':
                b['params'].update({'from':labels['ChatList.Tabs.All'],'onto':tr['Family']})
    if scene=='profile_badge':
        for b in script['beats']:
            if b.get('name')=='starFlight':b['params']['row']=peers['Premium User']
    if scene=='todo':script['start']['peer']=profile['groups'][0]['title']
    if scene=='business_links' and lang!='en':
        def localize_page(node):
            if not isinstance(node,dict):return
            if 'htmlPath' in node:
                page=dst/'teleport-ios.html'
                g.localize_teleport_html(node['htmlPath'],str(page),tr,lang,lang in ('he','fa','ar'))
                node['htmlPath']=str(page)
            for v in node.values():localize_page(v)
        localize_page(profile)
    if key=='message_privacy_legacy/A':
        script['beats'][5]['target']='settings.row:'+labels['Settings.Privacy.Messages']
    if key=='last_seen/A':
        script['beats'][3]['params']['offset']=192
        # The 603 pt crop hides the lower part of the real list. Additional
        # lines above this setting move the switch in 16 pt steps. Register
        # its final centre at 375 pt, leaving space for both footnotes.
        above={'ar':-2,'he':-2,'ko':-2,'en':-1,'ms':-1,
               'fr':1,'be':2,'uk':3}.get(lang,0)
        script['beats'][6]['params']['bottomInset']=415
        script['beats'][7]['params']['offset']=239+16*above
    if key=='last_seen/B':script['beats'][4]['target']=[51,475]
    if scene=='pm_noforwards':
        items=','.join(labels[k] for k in ('Conversation.ContextMenuCopy','Conversation.ContextMenuForward','Conversation.ContextMenuShare','Gallery.SaveImage'))
        for b in script['beats']:
            if str(b.get('target','')).startswith('sheet.button:'):b['target']='sheet.button:'+labels['DisableSharing.Confirm']
            if b.get('name') in ('redHighlight','removeRestrictedItems'):b.setdefault('params',{})['items']=items
    if scene=='business_location':
        script['beats'][3]['target']=[38,82]
        profile['location']['distanceLocale']=next(v['iosLocale'] for v in read(locate('languages.json'))['languages'] if v['code']==lang)
    for root,target in [(base,dst),(base.parent,dst.parent)]:
        for path in root.iterdir():
            if base.name=='animated_emoji' and root==base.parent:continue
            if path.name=='article-review.md':
                article=target/path.name
                if not article.is_symlink():
                    g.localize_article_md(str(path),str(article),tr)
                    if lang=='he':
                        # Hebrew's first glyph otherwise sits under its
                        # right-hand list marker. Keep this inset in the
                        # first line of the paragraph, preserving its wrap.
                        text=article.read_text(encoding='utf-8')
                        article.write_text(re.sub(r'(?m)^- (?=[א-ת])','- \u200f\u2002\u2009',text),encoding='utf-8')
                continue
            if path.name in ('ios' ,'A','B','S','C','script.json','profile.json') or (target/path.name).exists():continue
            (target/path.name).symlink_to(path.resolve())
    options={k:source/v for k,v in ent['options'].items()}
    if scene in ('animated_emoji','gifts'):options['qr-assets']=base/'qr'
    if scene=='infinite_reactions':
        from targets import reaction_pack
        original=options['qr-assets']
        packs=read(original/'qr-studio.json')
        reaction_pack(packs['packs'],script)
        # Keep asset links private to this capture. Never modify a shared catalog.
        qr=dst/'reaction-packs'
        qr.mkdir(exist_ok=True)
        for resource in original.iterdir():
            if resource.name=='qr-studio.json':continue
            link=qr/resource.name
            if not link.exists() and not link.is_symlink():link.symlink_to(resource.resolve())
        write(qr/'qr-studio.json',packs)
        options['qr-assets']=qr
    if scene=='gifts' and profile.get('username')=='ron':
        profile['username']='aurora'
    if scene=='peer_colors':
        for contact in profile.get('contacts',[]):
            if contact.get('username')=='sarahfox1995':
                contact['username']='artwave1995'
        for beat in script.get('beats',[]):
            if isinstance(beat.get('target'),str):
                beat['target']=beat['target'].replace('sarahfox1995','artwave1995')
        msg=next(b['target'].split(':',1)[1] for b in script['beats'] if str(b.get('target','')).startswith('chat.message:'))
        for b in script['beats']:
            if b.get('name') in ('studioIn','studioOut'):b.setdefault('params',{})['message']=msg
        for b in script['beats']:
            if str(b.get('target','')).startswith('studio.name:') or str(b.get('target','')).startswith('studio.profile:'):b['hidden']=True
    from personas import rename_people
    renamed=rename_people(lang,scene,profile,script)
    print('Localized display names',lang,key,renamed,flush=True)
    write(dst/'profile.json',profile);write(dst/'script.json',script)
    return dst,strings,options
def calibrated(lang,key,out):
    # Captions can wrap to a different number of lines. Save the measured
    # travel for the next recording, leaving the attempt budget to the caller.
    if key!='no_ads':return True
    from channel_scroll import calibrate
    return calibrate(I,lang,(out/'autopilot.log').read_text())
def capture(lang,key,n,**options):
    for attempt in range(3):
        out=record(lang,key,n,**options)
        if calibrated(lang,key,out):return out
    raise ValueError('Channel scroll did not return to the first post')
def record(lang,key,n,*,timeline=None,motion=None,motion_profile=None,capture_codec='h264',directed=False):
    if capture_codec not in ('h264', 'hevc'):
        raise ValueError('Unsupported simulator capture codec')
    from load import pace
    if key=="ai_compose" and (I/"hold-ai").exists():raise RuntimeError("AI retake deferred pending shorter copy")
    # Permit a clean checkout to borrow one idle simulator after the
    # current job exits. Do not claim a compositor slot while waiting.
    hold=I/'dev'/(str(n)+'.hold')
    if hold.is_file():print('Device reserved',n,flush=True)
    while hold.is_file():
        if (I/'pause').exists():raise RuntimeError('Paused')
        time.sleep(1.)
    pace(I,lang,key)
    if key=='plate/wallpapers':
        # Give both native colour previews enough real time to settle.
        # The short take is registered into the main take's 870 frames.
        dst,strings,options=prepare(lang,'wallpapers',I/'prep-plate')
        script=read(dst/'script.json')
        beats=[]
        for beat in script['beats']:
            if beat.get('name')=='selectTheme':
                when={'💜':3.15,'🏠':4.10}.get(beat['params']['emoticon'])
                if when is None:continue
                beat['t']=when
            elif beat['t']>=3.8:continue
            beats.append(beat)
        script.update(duration=5.3,frames=318,lead=2.5,warmup=False,
                      beats=beats+[dict(t=5.7,action='end')])
        write(dst/'script.json',script)
    elif key=='plate/effects':
        # Film the same drawer on the simulator with no particles above it.
        # The isolated take never enters the localized masters directory.
        dst,strings,options=prepare(lang,'effects',I/'prep-plate')
        script=read(dst/'script.json')
        beats=[]
        for b in script['beats']:
            if b.get('target')=='effectPicker.item:🍾':continue
            if b.get('target')=='effectPicker' and b.get('action')=='scroll':
                b['duration']=1.5
            if b['t']>=7:continue
            beats.append(b)
        script.update(duration=8.5,beats=beats+[dict(t=9.0,action='end')])
        write(dst/'script.json',script)
    elif key=='plate/infinite_reactions':
        # Record additional native scroll positions on a retry. Message
        # transitions remain on the original clock in the main take.
        factor=int(os.environ.get('PREMIUM_DRAWER_FACTOR','2'))
        dst,strings,options=prepare(lang,'infinite_reactions',I/'prep-plate')
        script=read(dst/'script.json')
        extension=0.
        spans=[]
        for beat in script['beats']:
            start=beat['t']
            beat['t']=round(start+extension,6)
            if beat.get('name')=='scrollReactionPanel':
                duration=beat['params']['duration']
                spans.append([start,duration])
                beat['params']['duration']=factor*duration
                extension+=(factor-1)*duration
        script['duration']=round(script['duration']+extension,6)
        script['frames']=round(script['duration']*60)
        write(dst/'script.json',script)
    elif timeline is not None:
        from direction import CROSS_SCREEN, prepare_story
        if directed and key in CROSS_SCREEN:
            dst,strings,options=prepare_story(prepare,lang,key,timeline/'prep')
        else:
            dst,strings,options=prepare(lang,key,timeline/'prep')
        script=read(dst/'script.json')
        from scenario import apply_timeline
        profile=read(dst/'profile.json')
        plan=apply_timeline(script,profile,motion,scene=key,motion_profile=motion_profile,directed=directed)
        if plan['checks'].get('badgeFlights'):
            from badge_flight import stage
            stage(dst)
        if directed and key == 'voice_to_text':
            stage_voice_media(dst, profile)
            # art/bootstrap.py renders the original SceneKit model before capture.
            poses = R/'.local/review9/studio/voice'
            for index in range(63):
                pose = poses / f'{index:03d}.png'
                if not pose.is_file():
                    raise FileNotFoundError(pose)
            link = dst/'voice-poses'
            if not link.exists():
                link.symlink_to(poses, target_is_directory=True)
        if plan['checks'].get('blockedScreenshot'):
            shutil.copyfile(R/'pipeline/review5-ios/post/pm-keyboard.png',dst/'pm-keyboard.png')
        write(dst/'profile.json',profile)
        write(dst/'script.json',script)
    else:
        dst,strings,options=prepare(lang,key)
    out=(timeline or I)/'raw'/lang/key;out.mkdir(exist_ok=True,parents=True)
    if timeline is not None:
        (out/'timeline.json').unlink(missing_ok=True)
    device=(I/'dev'/str(n)).read_text().strip()
    if lang=='en' and (I/'timer/TimerProbe.app').exists() and not (I/'timer/en/ok.json').is_file():
        import fcntl
        with (I/'timer/probe-lock').open('a') as probe:
            fcntl.flock(probe,fcntl.LOCK_EX)
            if not (I/'timer/en/ok.json').is_file():
                import timer
                timer.take(device,['en'])
    cfg={q['code']:q for q in read(locate('languages.json'))['languages']}.get(lang,{'iosLocale':{'he':'he_IL','be':'be_BY'}.get(lang,lang),'iosLanguage':lang,'hour12':False})
    launch=(BASE/'record.sh').read_text()
    if capture_codec != 'h264':
        if launch.count('recordVideo --codec h264') != 1:
            raise ValueError('Cannot identify the simulator capture command')
        launch=launch.replace('recordVideo --codec h264','recordVideo --codec '+capture_codec)
    launch=launch.replace('"${EXTRA[@]}" > /dev/null','"${EXTRA[@]}" -AppleLocale '+cfg['iosLocale']+' -AppleLanguages "('+cfg['iosLanguage']+')" -AppleICUForce24HourTime '+('NO' if cfg['hour12'] else 'YES')+' -AppleICUForce12HourTime '+('YES' if cfg['hour12'] else 'NO')+' > /dev/null')
    launch=launch.replace('xcrun simctl boot "$U" 2>/dev/null || true','').replace('xcrun simctl bootstatus "$U" -b > /dev/null','')
    launch=launch.replace('sleep 1.5; fi','sleep 0.95; fi').replace('sleep 0.6','sleep 0.25')
    launch=launch.replace('sleep 0.95; fi','sleep 1.45; fi')
    # Only the historical catalog uses a screenshot to cover a keyboard swap.
    capture_keys = key == 'animated_emoji' and not directed and lang != 'en'
    if capture_keys:
        # The system keyboard lives in a different process. UIKit cannot
        # snapshot it when the emoji panel opens. Get the matching keys
        # during this simulator's warm-up and let the native slide use them.
        wait='wait_for "^positioned" 240 || exit 1'
        assert launch.count(wait)==1
        keys_ready = '''wait_for "^warmup command openKeyboard" 240 || exit 1
sleep 1.05'''
        launch=launch.replace(wait,keys_ready+'''
xcrun simctl io "$U" screenshot "$OUT/keyboard-screen.png" || exit 1
"$PREMIUM_CAPTURE_PYTHON" -c 'from PIL import Image
import sys
screen=Image.open(sys.argv[1])
assert screen.size==(1206,2622)
screen.crop((0,1719,1206,2622)).save(sys.argv[2],icc_profile=screen.info.get("icc_profile"))
assert Image.open(sys.argv[2]).size==(1206,903)' "$OUT/keyboard-screen.png" "$OUT/keyboard-light.png" || exit 1
rm -f "$OUT/keyboard-screen.png"
wait_for "^warmup command keyboardSlide" 240 || exit 1
if ! grep -q '^warmup command keyboardSlide .*source=keyboard-light.png' "$LOG"; then
    echo 'Missing software keyboard. Disable Device > Keyboard > Simulate Hardware Keyboard in Device Hub.' >&2
    exit 1
fi
'''+wait)
    # Keep using the installed CoreSimulator associated with these booted
    # devices even if the App Store replaces Xcode mid-batch.
    simctl=Path('/Library/Developer/PrivateFrameworks/CoreSimulator.framework/Versions/A/Resources/bin/simctl')
    if simctl.is_file():
        launch=launch.replace('xcrun simctl ',str(simctl)+' ')
    (out/'launch.sh').write_text(launch)
    cmd=['zsh',out/'launch.sh' ,dst,'--profile',dst/'profile.json','--release','--language',lang,'--strings',strings,'--out',out,'--udid',device,'--no-install']
    for k,v in options.items():cmd.extend(['--'+k,v])
    import hashlib
    (out/'ui.sha256').write_text(hashlib.sha256(strings.read_bytes()).hexdigest()+'\n')
    with (out/'capture.log').open('w') as file:
        subprocess.run(cmd,env={**os.environ,'T':str(C/'telegram-ios-master'),'PREMIUM_CAPTURE_PYTHON':sys.executable},cwd=C,stdout=file,stderr=subprocess.STDOUT,check=True,timeout=150)
    if timeline is not None:
        from motion import compiled_motion
        write(out/'motion.json',compiled_motion(script['beats']))
        write(out/'timeline.json',plan)
    if capture_keys:
        log=(out/'autopilot.log').read_text()
        if not re.search(r'^command keyboardSlide .*keyboard \(0\.0, 573\.0, 402\.0, 301\.0\).*source=keyboard-light\.png',log,re.M):
            raise ValueError('Native keyboard geometry or source changed: '+str(out))
    if key=='pm_noforwards':
        report=(out/'autopilot.log').read_text()
        if not re.search(r'^removeRestrictedItems: 4 rows to the dust',report,re.M):
            raise ValueError('Incomplete restricted-item animation. '+str(out))
    if key in ('plate/wallpapers','plate/effects'):
        from finish import normalized
        list(normalized(out,'top',318 if key=='plate/wallpapers' else 510,index_only=True))
    elif key=='plate/infinite_reactions':
        from finish import normalized
        list(normalized(out,'top',script['frames'],index_only=True))
        write(out/'scrolls.json',spans)
        write(out/'scroll-factor.json',factor)
    return out
if __name__=='__main__':
   t=time.monotonic()
   try:print(capture(sys.argv[1],sys.argv[2],int(sys.argv[3])))
   finally:print('capture',sys.argv[1:4],time.monotonic()-t)
