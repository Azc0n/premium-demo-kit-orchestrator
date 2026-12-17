"""Bind the results of the full batch and scene-specific audits to one playlist."""
import json,hashlib
from scene_spec import SCENES,TOTAL_FRAMES

EDGE_REPORTS = {
    'edge_checks.py': 'edges.json',
    'android/header_check.py': 'android-headers.json',
    'android/upload_check.py': 'android-uploads.json',
    'android/privacy_check.py': 'android-privacy.json',
    'android/reply_check.py': 'android-replies.json',
}


# Some controls appear in clips that also have header checks.
# Require their own reports without counting any film twice as a moving edge.
CONTROL_REPORTS = {
    'android/reaction_check.py': ('android-reactions.json', 'infinite_reactions'),
    'android/bot_check.py': ('android-bots.json', 'business_bots'),
    'android/quick_check.py': ('android-quick.json', 'quick_replies'),
    'android/checklist_check.py': ('android-checklist.json', 'todo'),
    'android/link_date_check.py': ('android-link-date.json', 'business_links'),
    'android/voice_timer_check.py': ('android-voice-timer.json', 'voice_to_text'),
}


# These samples overlap with edge and label tests. Count them separately
# and require their exact set of languages and platforms on every release.
REVISION_REPORTS = {
    'ios/upload_integrity.py': 'ios-upload-integrity.json',
    'ios/gift_check.py': 'ios-gift-layout.json',
    'android/charge_check.py': 'paid-labels.json',
    'seam_check.py': 'system-seams.json',
    'ios/transition_check.py': 'ios-transitions.json',
    'ios/profile_title_check.py': 'profile-titles.json',
    'android/geometry_check.py': 'geometry.json',
    'android/transition_check.py': 'transitions.json',
    'android/rtl_check.py': 'rtl.json',
    'art/badge_check.py': 'badge.json',
    'review16_checks.py': 'localized-motion.json',
    'polish/thumb_check.py': 'thumbs.json',
    'android/screens_check.py': 'android-screens.json',
    'art/background_check.py': 'channel-background.json',
    'android/backdrop_check.py': 'chat-backdrop.json',
    'android/scrollbar_check.py': 'scrollbars.json',
}


def check_revision(reports, clips, languages):
    def all_languages(platform, scenes):
        return {f'{code}/{platform}/{scene}' for code in languages for scene in scenes}
    groups = {
        'ios-upload-integrity.json': all_languages('iOS', ('more_upload',)),
        'ios-gift-layout.json': all_languages('iOS', ('gifts',)),
        'paid-labels.json': all_languages('Android', ('message_privacy',)),
        'system-seams.json': (all_languages('iOS', ('business_links','emoji_status','business_bots','business_location','animated_userpics','pm_noforwards')) |
                              all_languages('Android', ('pm_noforwards',))),
        'ios-transitions.json': all_languages('iOS', ('emoji_status','translations')),
        'profile-titles.json': all_languages('iOS', ('last_seen','message_privacy_legacy')),
        'geometry.json': all_languages('Android', (
            'message_privacy', 'animated_userpics', 'todo', 'pm_noforwards', 'advanced_chat_management')),
        'transitions.json': all_languages('Android', ('more_upload','last_seen','gifts','translations')),
        'rtl.json': {f'{code}/Android/{scene}' for code in ('ar','fa','he')
                     for scene in ('message_privacy','business_location','ai_compose','gifts','wallpapers','emoji_status')
                     if (code,scene) != ('fa','emoji_status')},
        'badge.json': {f'ru/{platform}/profile_badge' for platform in ('iOS','Android')},
        'android-screens.json': all_languages('Android', (
            'rich_formatting', 'peer_colors', 'gifts', 'emoji_status', 'animated_emoji',
            'business_links', 'message_privacy_legacy', 'todo')),
        'thumbs.json': all_languages('iOS', ('effects',)) | all_languages('Android', ('effects',)),
        'channel-background.json': all_languages('iOS', ('no_ads',)) | all_languages('Android', ('no_ads',)),
        'chat-backdrop.json': all_languages('Android', ('infinite_reactions',)),
        'scrollbars.json': all_languages('Android', SCENES),
        'localized-motion.json': (all_languages('Android', ('animated_emoji','saved_tags','peer_colors')) |
                                  all_languages('iOS', ('saved_tags','peer_colors'))),
    }
    counts = {}
    for filename in REVISION_REPORTS.values():
        checks = read(reports / filename)
        if set(checks) != groups[filename]:
            raise ValueError(('Incomplete checks',filename,sorted(set(checks) ^ groups[filename])[:5]))
        for key, row in checks.items():
            if row.get('status') != 'ok' or row.get('sha256') != clips[key]['sha256']:
                raise ValueError(('Inspect frame measurements',filename,key))
        counts[filename] = len(checks)
    return counts


def check_controls(reports, clips, languages):
    counts = {}
    for name, scene in CONTROL_REPORTS.values():
        rows = read(reports / name)
        expected = {f'{code}/Android/{scene}' for code in languages}
        if set(rows) != expected:
            raise ValueError(('Missing or unexpected control checks', scene))
        for key, row in rows.items():
            if row['status'] != 'ok' or row['sha256'] != clips[key]['sha256']:
                raise ValueError(('Inspect Android control', key))
        counts[scene] = len(rows)
    return counts


def check_edges(reports, clips, ios):
    from scene_spec import DIRS
    targets = {
        'iOS': ('quick_replies', 'business_bots', 'infinite_reactions',
                'voice_to_text', 'greeting_message', 'away_message', 'todo', 'more_upload', 'no_ads', 'animated_emoji'),
        'Android': ('ai_compose', 'business_bots', 'effects', 'faster_download',
                    'infinite_reactions', 'quick_replies', 'rich_formatting', 'todo',
                    'translations', 'voice_to_text', 'wallpapers', 'more_upload',
                    'no_ads', 'last_seen', 'greeting_message', 'away_message'),
    }
    expected = {f'{code}/{p}/{n}' for code in DIRS for p, group in targets.items() for n in group}
    checked = {}
    for name in EDGE_REPORTS.values():
        for key, row in read(reports / name).items():
            if key in checked or row['status'] != 'ok' or row['sha256'] != clips[key]['sha256']:
                raise ValueError(('Inspect moving chat', key))
            checked[key] = row['sha256']
    for code in DIRS:
        for name in targets['iOS'][:-3]:
            key = f'{code}/iOS/{name}'
            row = ios[key]
            metric = 'arrival_detail' if name in ('todo', 'away_message', 'greeting_message') else 'below_input_detail'
            if (row['errors'] or row['sha256'] != clips[key]['sha256']
                    or metric not in row['measured']):
                raise ValueError(('Inspect iOS control', key))
            checked[key] = row['sha256']
    if set(checked) != expected:
        raise ValueError('Missing or unexpected edge measurements')
    return len(checked)


def read(p):
    return json.loads(p.read_bytes())

def write(pack,reports):
    path=pack/'clips.json'
    inventory=path.read_bytes()
    manifest=json.loads(inventory)
    clips=manifest['clips']
    summary=read(reports/'summary.json')
    results=read(reports/'results.json')
    ai=read(reports/'editor.json')
    ios=read(reports/'ios.json')
    labels=read(reports/'labels.json')
    android=read(reports/'android-labels.json')
    checked={**labels,**android}
    groups={'iOS':('wallpapers','no_ads'),
            'Android':('wallpapers','no_ads','translations','faster_download')}
    expected={f'{code}/{p}/{name}' for code in manifest['counts']
              for p,names in groups.items() for name in names}
    if len(labels)!=60 or len(android)!=60 or set(checked)!=expected:
        raise ValueError('Incomplete localized label checks')
    for k,row in checked.items():
        if row['status']!='ok' or row['sha256']!=clips[k]['sha256']:
            raise ValueError(('Inspect delivered text',k))
        if k.endswith('/wallpapers') and row.get('order',{}).get('status') != 'ok':
            raise ValueError(('Inspect wallpaper message order', k))
    for code in manifest['counts']:
        reading=ios[code+'/iOS/more_upload']['measured']
        if reading['draft_checked']!=139 or reading['draft_coverage']<.94:
            raise ValueError(('Inspect upload draft',code))
    pairs=read(reports/'layout.json')
    extra=read(reports/'horizontal.json')
    if summary.get('boundaryScans')!=1280:raise ValueError('Missing boundary scans')
    if not (manifest['complete'] and len(clips)==summary['railsChecked']==1280
            and set(clips)==set(results) and summary['frames']==manifest['frames']==TOTAL_FRAMES
            and not summary['errors'] and all(r['reviewed'] for r in summary['flagged'].values())):
        raise ValueError('Batch has not cleared review')
    if ai['missing'] or ai['failed'] or len(ai['tracks'])!=40:
        raise ValueError('Incomplete editor check')
    for key,clip in clips.items():
        code,platform,name=key.split('/')
        sha=clip['sha256']
        if results[key]['sha256']!=sha:raise ValueError(('changed film',key))
        if code!='en' and pairs[key]['pair']!=[sha,clip['reference']]:
            raise ValueError(('changed reference',key))
        if name=='ai_compose' and ai['tracks'][code+'/'+platform.lower()]['sha256']!=sha:
            raise ValueError(('changed editor',key))
    for k,v in ios.items():
        if v['errors'] or v['sha256']!=clips[k]['sha256']:raise ValueError(('changed iOS scene',k))
    result=dict(edition=manifest['edition'],playlistSHA256=hashlib.sha256(inventory).hexdigest(),
                at=summary['timestamp'],fps=60,size=[780,1170],clips=len(clips),
                frames=summary['frames'],clipsPerLanguage=manifest['counts'],
                comparedWithEnglish=len(pairs),horizontalScans=summary['railsChecked'],
                horizontalCandidates={k:len(v) for k,v in extra.items()},
                aiEditorChecks=len(ai['tracks']),iOSSceneChecks=len(ios),
                revisionChecks=check_revision(reports,clips,manifest['counts']),
                movingEdgeChecks=check_edges(reports,clips,ios),
                androidControlChecks=check_controls(reports,clips,manifest['counts']),
                boundaryScans=summary['boundaryScans'],
                localizedLabelChecks=len(checked)+len(manifest['counts']),
                reviewedMotionCandidates=sorted(summary['flagged']),
                maxArticleScrollDeviation=max(v.get('scrollDeviation',0) for v in results.values()))
    if path.read_bytes()!=inventory:raise ValueError('Playlist changed')
    tmp=pack/'.verification.tmp'
    tmp.write_text(json.dumps(result,indent=2)+'\n')
    tmp.replace(pack/'verification.json')
    return result
