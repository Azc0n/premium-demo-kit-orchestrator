"""Build a localized take with the captures' approved assets, labels and timing."""
import functools, json, os, re, shutil, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
PIPE=ROOT/'pipeline'
WORK=ROOT/'.local/locale14/android'
CUR=ROOT/'.local/current/pipeline/review5-android'
UI=WORK.parent/'ui'
P13=ROOT/'.local/create13'
sys.path.insert(0,str(PIPE/'tools'))
import generate_l10n as loc
sys.path.insert(0,str(PIPE/'localize14/ui'))
from targets import for_targets, menu_language, localize_quick_replies, complete_translations

def reference(name):
    """Use the actual English scene from this run for language-neutral assets."""
    frame=WORK/'masters/en'/(name+'.mp4')
    if not frame.is_file():raise FileNotFoundError(f'Record en/{name} before grading this scene')
    return frame

def read(p):return json.loads(p.read_text())
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+f'.{os.getpid()}.new')
    tmp.write_text(json.dumps(obj,indent=1,ensure_ascii=False)+'\n')
    tmp.replace(p)

V9=read(PIPE/'review9/droid13/manifest.json')['scenes']
V8=read(PIPE/'review8/droid/jobs.json')
V7=read(PIPE/'review7/android/jobs.json')
NAMES=sorted(set(V9)|set(V8)|set(V7))
assert len(NAMES)==32, NAMES
LANGS='ru ar de fa nl es it pt-br ko ms fr id uk uz pl tr kk be he'.split()
RECIPE={**read(CUR/'recipes.json'),**read(PIPE/'review7/android/recipes.json'),**read(PIPE/'review8/droid/recipes.json')}
for name,row in V9.items():
    RECIPE[name].update(frames=row['frames'],and_frames=row['frames'],dissolve=row.get('dissolve',0))

# The AVD always records the 14.5 s native script. Only the presentation
# has the extra holds, matching the paired iOS delivery.
sys.path.insert(0,str(PIPE/'localize14'))
try:
    from wall_clock import OUTPUT_FRAMES, RAW_FRAMES, REST_AT, REST_FRAMES
finally:
    sys.path.pop(0)
RECIPE['wallpapers'].update(and_frames=OUTPUT_FRAMES, frames=OUTPUT_FRAMES)

def inputs(name):
    if name=='gifts':
        base=ROOT/'.local/review10/Android/gifts'
        return base,base
    if name=='animated_emoji':
        base=P13/'glass/animated_emoji'
        return base,base
    if name in V9:
        return PIPE/'review9/droid13/profiles'/name, (ROOT/V9[name]['input']).parent
    folder=PIPE/('review8/droid' if name in V8 else 'review7/android')/'clips'/name
    return folder, CUR/'clips'/name

def profiles(name):
    if name in ('last_seen','message_privacy_legacy'):
        return {'A':'profile.android.A.json','B':'profile.android.B.json'}
    if name=='message_privacy':
        return {'S':'profile.owner.android.json','C':'profile.android.json'}
    return {'':'profile.android.json'}

def clone(src,dest):
    if src.is_dir():
        dest.mkdir(exist_ok=True,parents=True)
        for p in src.iterdir():
            if not p.name.startswith('.'):clone(p,dest/p.name)
    else:
        dest.parent.mkdir(exist_ok=True,parents=True)
        if dest.exists():dest.unlink()
        try:os.link(src,dest)
        except OSError:shutil.copyfile(src,dest)

@functools.lru_cache(maxsize=3)
def language(code):
    meta=next(v for v in read(UI/'languages.json')['languages'] if v['code']==code)
    tr=read(UI/'translations'/(code+'.json')) if code!='en' else {}
    extra=WORK.parent/"extra"/(code+".json")
    if extra.exists():tr.update(read(extra))
    pack=for_targets(loc.parse_android_xml(UI/'android'/(code+'.xml')))
    peers={k:tr.get(k,k) for k in ['Sweet Bakery','Sweet Bakery 🍰','Premium User']}
    return meta,tr,pack,peers

# Only switch a scene once its native capture uses the same resource pack.
MS_LABELS={'advanced_chat_management','ai_compose','animated_userpics','away_message','business_bots','business_intro','business_links','emoji_status','folder_tags','gifts','last_seen','message_privacy','message_privacy_legacy','no_ads','peer_colors','pm_noforwards','profile_badge','quick_replies','saved_tags','todo','translations','voice_to_text','wallpapers'}

def stage(folder,code,name,scale=2):
    src,assetroot=inputs(name)
    language.cache_clear()
    meta,tr,pack,peers=language(code)
    if name=='saved_tags':
        rel='markdown/workout.md'
        en=(PIPE/'clips/saved_tags'/rel).read_text().strip()
        (folder/'markdown').mkdir(exist_ok=True,parents=True)
        (folder/rel).write_text(tr.get(en,en)+'\n')
    folder.mkdir(exist_ok=True,parents=True)
    if (assetroot/'assets').exists():clone(assetroot/'assets',folder/'assets')
    if name=='gifts':
        # The upgradable plain Papakha comes from the archived Review 11
        # profile. After the upgrade use the Review 13 Papakha for status.
        plain=ROOT/'.local/review11/Android/gifts/assets'
        clone(plain,folder/'assets')
        finished=ROOT/'.local/create13/gifts/aligned/gifts/assets'
        a=read(plain/'gifts.android.json')
        b=read(finished/'gifts.android.json')
        clone(finished,folder/'assets')
        b['plainGifts']=a['plainGifts']
        b['upgradablePlain']=a['upgradablePlain']
        b['gifts'][0]['title']=b['upgradeResult']['model']['name']
        assert b['gifts'][0]['slug']==b['upgradeResult']['slug']
        b['statusGift']=b['upgradeResult']['slug']
        save(folder/'assets/gifts.android.json',b)
    if name not in V9:
        if (src/'assets').exists():clone(src/'assets',folder/'assets')
        for dst,other in read(PIPE/'review8/droid/wallpapers.json').items():
            if dst.startswith(name+'/'):clone(CUR/'clips'/other,folder.parent/dst)
    for f in ['website','article.md','reactions','collections','star_flight.json']:
        for p in [assetroot/f,src/f]:
            if p.exists():clone(p,folder/f)
    # Several native profiles refer to media alongside assets/. Bundle
    # the original relative paths so cached AVD state cannot hide omissions.
    for key in ('avatars','stories','photos','emoji','me.jpg'):
        for base in (CUR/'clips'/name,assetroot,src):
            if (base/key).exists():clone(base/key,folder/key)
    clone(UI/'android'/(code+'.xml'),folder/'lang.xml')
    if code=='ms' and name in MS_LABELS:
        # AAPT consumes the delimiter quotes added by Android's exporter
        # around space-padded values. The demo loader reads XML directly.
        source=folder/'lang.xml'
        text=re.sub(r'(<string name="[^"]+">)"([^"\n]*)"(</string>)',
                    lambda m:m[1]+m[2].strip()+m[3] if m[2]!=m[2].strip() else m[0],
                    source.read_text())
        source.unlink()
        source.write_text(text)
        pack=for_targets(loc.parse_android_xml(source))
    if name in ('infinite_reactions','effects') and code=='ms':
        # These Android resource strings carry Android XML quoting; the
        # offline loader receives the bare time pattern, including no padding.
        source=folder/'lang.xml'
        text=re.sub(r'(<string name="(?:formatterDay(?:12|24)H|Online(?:Count_[a-z]+)?)">)"([^"]*)"(</string>)',
                    lambda m:m[1]+m[2].strip()+m[3],source.read_text())
        source.unlink()
        source.write_text(text)
    if name=='gifts':
        source=folder/'lang.xml'
        text=re.sub(r'(<string name="Confirm">)"([^"\n]*)"(</string>)',lambda m:m[1]+m[2].strip()+m[3],source.read_text())
        source.unlink()
        import market
        import importlib,gift_labels
        importlib.reload(gift_labels)
        source.write_text(gift_labels.labels(market.labels(text,code) if code!='en' else text,code))
    if name=='ai_compose':
        from xml.sax.saxutils import escape
        aliases={'DemoEditorAlwaysTitle':'Always use in this chat','DemoEditorAlwaysFooter':'Every message you send in this chat will be rewritten with these settings.'}
        source=folder/'lang.xml'
        export=''.join('<string name="'+k+'">'+escape(tr.get(v,v))+'</string>\n' for k,v in aliases.items())
        txt=source.read_text().replace('</resources>',export+'</resources>')
        source.unlink()
        source.write_text(txt)
    if name in ('rich_formatting','business_links'):
        trpath=(WORK.parent/'l10n' if code in ('he','be') else PIPE/'l10n')/code/name
        if code=='en':trpath=PIPE/'clips'/name
        rel='article.md' if name=='rich_formatting' else 'website/teleport.html'
        clone(trpath/rel,folder/rel)
        if name=='business_links':
            night=folder/'website/teleport-night.html'
            data=(folder/rel).read_text()
            text=night.read_text()
            if code!='en':
                payload=re.search(r'(?m)^  var S = .+?;',data).group(0)
                text=re.sub(r'(?ms)^  var S = .+?;',lambda m:payload,text)
            text=text.replace('<html lang="en">','<html lang="'+code+'">',1)
            if code in ('ar','fa','he'):
                text=text.replace('var arr = [];','var arr = []; if(str===S.label){ var sp=document.createElement("span");sp.dir="rtl";sp.textContent=str;container.appendChild(sp);return [sp]; }')
                text=text.replace('sp.dir="rtl";','sp.dir="rtl";sp.style.opacity="0";').replace('var inStart = 0.167','var inStart = 0.54').replace('nOld)) * 0.55','nOld)) * 0.30')
            text=text.replace("window.setTimeout(window.promoStart, 180 * TS);","")
            night.unlink()
            night.write_text(text)
    if name=='effects' and code=='he':
        tr['Happy Birthday! Wishing you a day filled with happiness and a year filled with joy.']='יום הולדת שמח! יום נפלא ושנה מאושרת!'
    if name=='effects' and code=='ar':
        # Keep the first line clear of the RTL menu's selection pointer.
        tr['Happy Birthday! Wishing you a day filled with happiness and a year filled with joy.']='عيد ميلاد سعيد! أتمنى لكِ يوماً جميلاً وعاماً أسعد.'
    from scene_strings import dialogue, android_labels
    tr=dialogue('android',code,name,tr)
    if android_labels(folder,code,name):
        pack=for_targets(loc.parse_android_xml(folder/'lang.xml'))
    for variant,file in profiles(name).items():
        orig=read(src/file)
        if code=='en' and name=='saved_tags':
            from scene_strings import english_party
            orig=english_party(orig)
        for item in orig.get('contacts',[])+orig.get('channels',[])+orig.get('groups',[]):
            label=item.get('title') or (item.get('firstName','')+' '+item.get('lastName','')).strip()
            if label in tr:peers[label]=tr[label]
        pf=loc.translate_profile_obj(orig,tr,name,code,peers)
        if name=='effects':
            # A weekday always resolves to a previous day in the Android
            # fixture loader. Keep the invitation, replies and live birthday
            # message on one day, so no date separator enters the send.
            for message in pf['contacts'][0]['messages']:
                message.pop('weekday',None)
        if name=='ai_compose':loc.fix_ai_compose_profile(pf,tr)
        pf.update(appLanguage=meta['androidLocale'],languageFile='lang.xml')
        if name=='ai_compose':
            pf.setdefault('demoLook',{})['messageTime']='9:41 PM' if meta['hour12'] else '21:41'
        # A cut can join separately recorded native profiles. Allow the
        # second AVD capture to use its own original oversampling clock.
        clocks={}
        if variant:
            shows=read(PIPE/'localize14/bootstrap/scenes.json')['shows']
            spec=next(s for s in shows if s['id']==name)
            clocks=spec.get('android_scale_by_part',{}).get(variant,{})
        pf.setdefault('capture',{})['timeScale']=max(scale,clocks.get(code,clocks.get('*',0.)))
        pf.setdefault('clock',{})['hourFormat']='12' if meta['hour12'] else '24'
        scfile=orig.get('script','script.json')
        sc=loc.localize_script(read(src/scfile),'android',code,read(UI/'ui_targets_map.json')['targets'],pack,tr,peers,name)
        if name=='business_bots' and code=='ms' and name in MS_LABELS:
            # The chat must already be loaded before the bouquet arrives
            # at 127. Only the source transition is shorter. The published
            # move still follows the reference trajectory through frame 123.
            sc['slideTransitionMs']=255
        if name=='more_upload' and code in ('ar','fa','he','kk'):
            # RTL layout and the long Kazakh caption give the timestamp
            # its own line. Move the native chat up by that line's 14 dp.
            sc['start']['scroll']='message:4:289'
            for b in sc['beats']:
                q=b.get('params',{})
                if q.get('toMessage')==5 and b['t']>=6.2:q['topOffset']=float(q['topOffset'])-14.
        if name=='infinite_reactions':
            # Android indexes the rendered message, not its Markdown.
            # Some languages place the translated noun before Telemoji.
            rich=pf['groups'][0]['messages'][4]['text']
            shown=re.sub(r'\[([^\]]+)\]\(tg://emoji[^)]*\)',r'\1',rich)
            marker=' '.join(shown.split()[:2])
            if not marker.startswith('🤚'):raise ValueError(('festival anchor',marker))
            sc=json.loads(json.dumps(sc,ensure_ascii=False).replace('🤚 Telemoji',marker))
        if name=='infinite_reactions':
            from targets import reaction_pack
            reaction_pack(pf['emojiPacks'],sc)
            # Android enumerates every .tgs in the directory. Install the
            # same two rows as iOS without truncating the shared source pack.
            pack=next(p for p in pf['emojiPacks'] if p['shortName']=='RoboEmoji')
            tiles=sorted((folder/pack['dir']).glob('*.tgs'))[:16]
            if len(tiles)!=16 or tiles[-1].name!='15-robo-15.tgs':
                raise ValueError('Missing the selected Robo Emoji tile')
            pack['dir']='assets/picker/RoboEmoji'
            for i,tile in enumerate(tiles):
                clone(tile,folder/pack['dir']/f'{i+1:02d}_🤖.tgs')
        if name=='quick_replies':localize_quick_replies(pf,sc,code)
        for index,beat in enumerate(sc.get('beats',[])):
            params=beat.get('params') or {}
            if beat.get('peer') in peers:beat['peer']=peers[beat['peer']]
            for key in ('row','peer','recipient','group'):
                if isinstance(params.get(key),str) and params[key] in peers:params[key]=peers[params[key]]
            if name=='infinite_reactions' and beat.get('name')=='resetReactions':
                messages=pf['groups'][0]['messages']
                source=orig['groups'][0]['messages']
                mapping={}
                for key in params['messages']:
                    for old,new in zip(source,messages):
                        if old.get('text','').startswith(key):
                            text=new['text'].split('[')[0].splitlines()[0].strip()
                            if text:mapping[key]=text
                params['messages']=[mapping.get(key,key) for key in params['messages']]
            if code=='fa' and name=='message_privacy' and (beat.get('target') or '').startswith('alert.button:'):
                # The AVD's number formatter uses Persian digits for the
                # pluralized payment label even when the format key is %d.
                beat['target']=beat['target'].translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
            if name=='advanced_chat_management' and 'rows' in params:
                params['rows']=[peers.get(k,k) for k in params['rows']]
            if (beat.get('target') or '').startswith('profile.action:') and name=='last_seen':
                beat['target']='profile.action:'+pack['ProfileActionsMessage']
            if name=='ai_compose' and beat.get('target')=='sheet.button:emojify':
                beat['target']='sheet.button:@AIEditorEmojify'
            if name=='translations' and read(src/scfile)['beats'][index].get('target')=='contextMenu.item:Arabic':
                beat['target']='contextMenu.item:'+menu_language(code)
            if name=='more_upload' and beat.get('name')=='sizePulse':
                # The Android target is startsWith on the live size label.
                # Match the unique first digit, independent of decimal mark.
                params['label']='۴' if code=='fa' else '4'
            if name=='gifts' and beat['t']==8.4 and beat['action']=='scroll':beat['by']=187
            if name=='todo' and beat.get('target')=='todo.title':beat['t']=2.27
            if name=='todo' and (beat.get('target') or '').startswith('todo.item'):beat['t']=round(beat['t']+.105,3)
            if name=='business_intro' and beat.get('name')=='restartIntroSticker' and 5.<beat['t']<6.:
                # In the device-shop card the reviewed AVD has phase 101
                # at f417. The current client starts at f319 + one draw.
                beat.setdefault('params',{})['frame']=4
            if name=='effects' and beat.get('target')=='effectPicker.item:🍾':beat['t']=5.49
            if name=='effects' and beat.get('name')=='confirmSentMessages':beat['t']=10.16
            if name=='effects' and beat.get('name')=='playMessageEffect':beat['t']=10.32
            if name=='effects' and beat.get('action')=='longPress':
                beat['hold']=max(beat['hold'],round(.65/scale,3))
            if name=='ai_compose' and beat.get('action')=='type':
                from typing14 import shape
                fix=next(r for r in pf['aiEditor']['aiResponses'] if r['mode']=='fix') if beat['t']>5 else None
                beat['text']=shape(beat['text'],fix,tr.get('__ai_fix_pairs__',[]) if fix else [])
                loc.fix_ai_compose_profile(pf,tr)
                english=read(src/scfile)['beats'][index]
                import unicodedata
                def letters(s):return max(1,sum(unicodedata.combining(ch)==0 for ch in s)-1)
                beat['stagger']=round(english['stagger']*letters(english['text'])/letters(beat['text']),6)
            if name=='rich_formatting' and beat.get('action')=='type':
                text=(folder/'article.md').read_text().split('\n\n')
                beat['text']='\n\n'.join([text[0].lstrip('# '),text[1]])
            if name=='peer_colors' and beat.get('name')=='studioIn':
                params['message']=next(b['target'].split(':',1)[1] for b in sc['beats'] if b.get('target','').startswith('chat.message:'))
            if 'message' in params and isinstance(params['message'],str) and params['message'] in tr:
                params['message']=tr[params['message']]
            if name=='translations' and 'translations' in params:
                labels=params['translations']
                labels[code]=tr.get(labels['en'],labels['en'])
                if code=='ar':labels['ja']=tr.get('__translations_ja__',{}).get(labels['en'],'北京がおすすめです。高層ビルが並び、胡同や公園もあります。')
            if beat.get('name')=='dragTab':
                for k in ('from','onto'):
                    if params.get(k) in tr:params[k]=tr[params[k]]
                if code in ('es','he','id','it','kk','ms','pl','pt-br') or (WORK/'shorttabs'/code).is_file():params['from']='@FilterAllChatsShort'
            if name=='business_intro' and beat.get('name')=='restartIntroSticker' and beat.get('t',0)>0:
                beat['t']=round(beat['t']+.12,3)
        if name=='translations':
            if code!='en':complete_translations(pf,sc,code,tr)
            # Anchor the translated message through relayout in both chats.
            # A later recenter scroll would visibly undo the change in height.
            sc['beats']=[b for b in sc['beats'] if not (b['action']=='scroll' and b['t'] in (5.45,7.95))]
            for t,index,ms in ((1.61,1,1060),(4.91,3,3490)):
                sc['beats'].append(dict(t=t,action='command',name='holdTranslationY',params={'message':index,'ms':ms},hidden=True))
            sc['beats'].sort(key=lambda b:b['t'])
        if name=='business_links':
            pos=next(j for j,b in enumerate(sc['beats']) if b.get('target')=='web.button')
            sc['beats'].insert(pos,dict(action='command',name='webEval',params={'js':'void 0'},t=5.46,hidden=True))
            # Let the native WebView load and decode its photo with the CTA
            # still hidden. Remove only that setup interval from SDK output.
            sc['skipFrames']=[213,96]
            sc['duration']+=1.6
            for event in sc['beats']:
                if event['t']>3.53:
                    start=3.80 if event.get('params',{}).get('js')=='promoStart()' else event['t']
                    event['t']=round(start+1.6,5)
        if name=='wallpapers':
            if round(sc['duration']*60)!=RAW_FRAMES:
                raise ValueError('Wallpaper capture clock does not match the script')
            # The finished card rests on screen. Record that rest instead of
            # holding a frame under a sticker that keeps playing.
            for beat in sc['beats']:
                if beat['t']>=REST_AT:beat['t']=round(beat['t']+REST_FRAMES/60.,5)
                if beat.get('name')=='playSticker':beat['params']['rate']=900./(RAW_FRAMES+REST_FRAMES-1)
            sc['duration']=round(sc['duration']+REST_FRAMES/60.,5)
            # Returning to the initial theme restores the gallery action.
            sc['beats']=[b for b in sc['beats'] if b.get('name')!='selectTheme']
            if __package__:
                from .wallpaper_presets import PRESETS, GALLERY
            else:
                from wallpaper_presets import PRESETS, GALLERY
            sc['beats'].extend(dict(t=frame/60.,action='command',name='selectTheme',
                                    params=dict(emoticon=emoji),hidden=True)
                               for frame,emoji in PRESETS)
            for beat in sc['beats']:
                if 'ChooseBackgroundFromGallery' in beat.get('target',''):
                    beat.update(t=GALLERY/60.)
                    beat.pop('hidden',None)
            sc['beats'].sort(key=lambda b:b['t'])
        if name=='todo' and not any(b.get('name')=='preloadGallery' for b in sc['beats']):
            sc['lead']=max(1.35,sc['lead'])
            sc['beats'].insert(0,dict(t=-1.05,action='command',name='preloadGallery',hidden=True))
        if name=='last_seen' and variant=='A':
            sc['fitSettings']=True
            for beat in sc['beats']:
                if beat['action']=='scroll' and beat['t']==5.12:beat.update(by=227,duration=.708)
        if name=='last_seen' and variant=='B':
            sc['idleFrames']=420
            if code=='ms' and name in MS_LABELS:
                # Reserve the complete chat for privacy_slide's end frame
                # on the slower Pixel. The approved curve sets the speed.
                sc['slideTransitionMs']=178
            for beat in sc['beats']:
                if beat['t']>=7:beat['t']=round(beat['t']-7.,4)
                if beat.get('target','').startswith('chat.message:'):
                    # Pre-open by two display ticks to account for the
                    # native menu layout and first reaction texture upload.
                    beat['t']=round(beat['t']-2./60.,5)
            # Actual script duration is shortened without altering the assembled length.
            sc['duration']-=7.
        if name=='gifts':
            import importlib
            importlib.reload(market)
            market.inject(pf,sc)
        sc['warmup']=name in ('emoji_status','saved_tags','infinite_reactions','animated_emoji','animated_userpics') and sc.get('warmup',False)
        if name=='infinite_reactions':
            # Finish the rehearsal after the second picker preload and
            # dismissal. Waiting for the final sticker is useful only in
            # the actual capture, when the same sticker already has data.
            for event in sc['beats']:
                if event.get('t',0.)>5.5:event['warmup']=False
        if name in ('peer_colors','pm_noforwards'):
            # A neutral handle shared by iOS and Android. Update explicit
            # navigational targets too, even in local references.
            def handle(v):
                if isinstance(v,list):return [handle(q) for q in v]
                if isinstance(v,dict):return {k:handle(q) for k,q in v.items() if k!='profileBackgroundEmoji' or name=='pm_noforwards'}
                if isinstance(v,str):
                    if name=='pm_noforwards':
                        if v=='penelope':return 'sunbeam8'
                        return v.replace('@penelope','@sunbeam8')
                    return v.replace('sarahfox1995','artwave1995')
                return v
            pf,sc=handle(pf),handle(sc)
        if name=='emoji_status':
            pf['me']['username']='sunnyday'
            # The speaker's bio lives in the call, outside the profile.
            about='23 y.o. designer from San Francisco'
            short={'de':'Designer aus San Francisco, 23','es':'Diseñador de San Francisco, 23 años',
                   'pl':'Projektant z San Francisco, 23 lata','he':'מעצב בן 23 מסן פרנסיסקו',
                   'kk':'Сан-Франциско, дизайнер, 23 жаста','tr':'Tasarımcı, 23, San Francisco'}
            for beat in sc['beats']:
                if beat.get('name')=='videoChatSetup' and code!='en':
                    for item in beat['params']['participants']:
                        if item.get('about')==about:item['about']=short.get(code,tr[about])
        if name=='saved_tags':
            from targets import animated_checkmark
            pf.setdefault('savedTags',{})['opaqueTagStrip']=False
            if code in ('fa','ko','kk','id'):pf['savedTags']['landMaxShift']=5
            # A distinct file name prevents the client from reusing the static tile.
            asset='assets/emoji/doneAnimatedSticker.tgs'
            clone(animated_checkmark(),folder/asset)
            pf['customEmoji']['✅']=asset
        if code!='en' and (WORK/'personal-names').is_file():
            import personas,casting,importlib
            importlib.reload(casting)
            importlib.reload(personas)
            personas.rename_people(code,name,pf,sc)
            if code=='ko':
                # These remaining two-word labels are business names and
                # aliases. The Korean client reverses separate given and
                # family names, which would also break a row-based tap.
                for label_user in [pf.get('me',{}),*pf.get('contacts',[])]:
                    if label_user.get('lastName'):
                        title=(label_user.get('firstName','')+' '+label_user['lastName']).strip()
                        label_user.update(firstName=title,lastName='')
            def label(v):
                return (v.get('title') or ((v.get('firstName') or '')+' '+(v.get('lastName') or ''))).strip()
            aliases={label(a):label(b) for section in ('contacts','groups','channels') for a,b in zip(orig.get(section,[]),pf.get(section,[])) if label(a)}
            def resolve(tree):
                if isinstance(tree,list):
                    for v in tree:resolve(v)
                elif isinstance(tree,dict):
                    for key,value in tree.items():
                        if not isinstance(value,str):resolve(value)
                        elif key in ('peer','row','recipient','group') and value in aliases:
                            tree[key]=aliases[value]
                        elif key in ('target','fromTarget','toTarget') and value.startswith('chatList.row:'):
                            actor,suffix=value[13:],''
                            if actor.endswith('.avatar'):actor,suffix=actor[:-7],'.avatar'
                            tree[key]='chatList.row:'+aliases.get(actor,actor)+suffix
            resolve(sc)
        if name=='gifts':
            for entity in [pf['me']]+pf.get('contacts',[]):
                old=entity.get('username')
                if old in ('ron','jennifer'):
                    entity['username']={'ron':'aurora','jennifer':'lumina'}[old]
            sender=next(i for i,v in enumerate(orig['contacts']) if v['firstName']=='Roberto')
            party=pf['contacts'][sender]
            source=folder/'assets/gifts.android.json'
            manifest=read(source)
            manifest['promoArtist']=(party['firstName']+' '+party.get('lastName','')).strip()
            save(source,manifest)
        if name=='ai_compose':
            from ai_labels import short_labels
            short_labels(pf,code)
        # Film the native scrolling list through the floating header.
        # Earlier recipes erased the list before the glass could sample it.
        if name in ('business_bots', 'translations', 'voice_to_text', 'faster_download'):
            pf.get('visualClock', {}).pop('messageHeaderFade', None)
            sc.pop('listClipTop', None)
        import chat_beats
        chat_beats.apply(name,pf,sc)
        import screen_beats
        screen_beats.apply(folder,name,variant,pf,sc)
        save(folder/scfile,sc)
        save(folder/file,pf)
    return folder
if __name__=='__main__':
    code=sys.argv[1]
    for key in sys.argv[2:] or NAMES:
        p=stage(WORK/'test2'/code/key,code,key)
        missing=[]
        for f in profiles(key).values():
            missing.extend(k for k in json.dumps(read(p/f),ensure_ascii=False).split('"') if k.startswith('assets/') and not (p/k).exists())
        print(key,RECIPE[key]['and_frames'],len(missing),missing[:3])
