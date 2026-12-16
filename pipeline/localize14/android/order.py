"""Interleave expensive captures across AVDs without delaying the first review set."""
from stage import *
import collections,time
# Mix workloads in capture order. A long picker warm-up should overlap
# short profile takes on other devices, never four simultaneous pickers.
NATIVE='ai_compose business_hours folder_tags last_seen quick_replies effects business_intro away_message profile_badge rich_formatting voice_to_text greeting_message business_links gifts advanced_chat_management faster_download emoji_status business_location animated_userpics pm_noforwards more_upload message_privacy_legacy saved_tags business_bots translations infinite_reactions no_ads peer_colors todo wallpapers animated_emoji message_privacy'.split()
def group(langs):
    slots=[]
    for idx,_ in enumerate(langs):
        for j,name in enumerate(NATIVE):
            slots.append((langs[(idx+j)%len(langs)],name))
    return slots
def order():
    assert set(NATIVE)==set(NAMES) and len(NATIVE)==len(set(NATIVE))
    first='de ar ru he'.split()
    rest=[l for l in LANGS if l not in first]
    stages=[first,rest[:5],rest[5:10],rest[10:]]
    return [item for block in stages for item in group(block)]
if __name__=='__main__':
    p=WORK/'priority.json';old=read(p)
    save(WORK/'workers'/('before-order-'+str(round(time.time()))+'.json'),old)
    focus=[('ar','effects'),('ru','translations'),('de','more_upload'),('he','folder_tags'),('ru','animated_userpics'),('he','effects'),('de','emoji_status'),('ru','todo'),('de','ai_compose'),('he','profile_badge'),('ar','peer_colors'),('he','animated_userpics'),('ar','ai_compose')]
    seen=set()
    new=[]
    for row in focus+order():
        if row in seen:continue
        seen.add(row)
        new.append(list(row))
    assert len(new)==len(NAMES)*len(LANGS)
    save(p,new)
