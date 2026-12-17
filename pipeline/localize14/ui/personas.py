"""Resolve display names and references to the same peer before native recording."""
from pathlib import Path
from functools import lru_cache
import json
import re
if __package__:
    from .casting import actors,replace_greeting
else:
    from casting import actors,replace_greeting
BASE=Path(__file__).resolve().parent
NON_LATIN={'ru','uk','be','kk','fa','ar','he','ko'}
ROLE={
    'de':('Ehefrau','Blumenbot','Geheime Ente','Gast'),
    'nl':('Mijn vrouw','Bloemenbot','Geheime eend','Gast'),
    'es':('Mi esposa','Bot de flores','Pato ninja','Invitado'),
    'it':('Mia moglie','Bot dei fiori','Papero ninja','Ospite'),
    'pt-br':('Minha esposa','Bot de flores','Pato ninja','Convidado'),
    'ms':('Isteri','Bot Bunga','Itik Ninja','Tetamu'),
    'fr':('Ma femme','Bot floral','Canard ninja','Invité'),
    'id':('Istri','Bot Bunga','Bebek Ninja','Tamu'),
    'uz':('Rafiqam','Gul boti','Yashirin oʻrdak','Mehmon'),
    'pl':('Żona','Bot kwiatowy','Kaczka ninja','Gość'),
    'tr':('Eşim','Çiçek Botu','Gizli Ördek','Misafir')}
GUEST={'ru':'Гость','be':'Госць','uk':'Гість','kk':'Қонақ','ko':'게스트','fa':'مهمان','ar':'ضيف','he':'אורח'}
MATCH={'target','burst','sourceTarget','destination','toTarget','fromTarget','from','to'}
SKIP={'username','userName','phone','id','peerId','fileName','file','url','link','asset','assetName','path','avatarPath','wallpaperPath','image','emoji','emoticon','sticker','filename','languageFile','token','script','botUsername'}
# The privacy owner keeps her original name in Russian.
SCENE_NAMES={
    ('ru','profile_badge'):{'Premium Пользователь':'Премиальный пользователь'},
    ('ru','message_privacy_legacy'):{'Alice':'Алиса'}}
@lru_cache(maxsize=None)
def names(code):
    if code=='en':return {}
    if code in NON_LATIN:
        if code in ('ru','uk','be','kk'):
            head,*rows=(BASE/'personal_cyrillic.tsv').read_text().splitlines()
            i=head.split('|').index(code)
            out={row.split('|')[0]:row.split('|')[i] for row in rows}
        else:out=json.loads((BASE/'personal_rtl.json').read_text())[code]
        if len(out)!=82:raise ValueError('incomplete personal names '+code)
        if code=='ru':out['Premium Пользователь']='Пользователь Premium'
        if code=='uk':out['Premium Користувач']='Користувач Premium'
    else:out=dict(zip(('Wife','Flower Bot','Stealth Duck'),ROLE[code][:3]))
    out.update(actors(code))
    # Group histories may use the local first name instead of the full
    # contact. Keep each short reference resolvable in the demo engine.
    if 'Wu Wei Qi' in out:out['Wu']=out['Wu Wei Qi'].split(' ',1)[0]
    if code=='ko':
        # These references use contact.firstName. The whole Korean name is
        # one token, so the resolver must receive that same exact string.
        for key in ('Martin Copper','Monica Woods','Melissa Chen','Sarah Fox'):
            out[key.split()[0]]=out[key]
    return out

def scene_names(code,scene):
    return {**names(code),**SCENE_NAMES.get((code,scene),{})}

def rename_people(code,scene,profile,script):
    if code=='en':return 0
    table=scene_names(code,scene)
    guest=GUEST[code] if code in GUEST else ROLE[code][3]
    def label(s):
        if s in table:return table[s]
        if re.fullmatch(r'Guest [0-9]+',s):return guest+s[5:]
        return s
    edits=[]
    def visit(obj,key=''):
        if isinstance(obj,list):
            for i,x in enumerate(obj):obj[i]=visit(x,key)
        elif isinstance(obj,dict):
            if isinstance(obj.get('firstName'),str):
                old=(obj['firstName']+' '+(obj.get('lastName') or '')).strip()
                new=label(old)
                if new!=old:
                    first,sep,last=new.partition(' ')
                    if obj.get('lastName'):
                        obj['firstName']=first
                        obj['lastName']=last
                    else:obj['firstName']=new
                    edits.append(old)
            for k in list(obj):
                if k in ('firstName','lastName') or k in SKIP or k.startswith('_'):continue
                obj[k]=visit(obj[k],k)
        elif isinstance(obj,str):
            new=label(obj)
            if ':' in obj and key in MATCH:
                kind,sep,value=obj.partition(':')
                new=kind+sep+label(value)
            if key in ('text','message','body','draft','value','title') and new==obj:
                new=replace_greeting(code,obj)
            if new!=obj:edits.append(obj)
            return new
        return obj
    visit(profile);visit(script)
    return len(edits)
