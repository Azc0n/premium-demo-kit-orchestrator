"""One roster for display names, short mentions and native navigation targets."""
import json
from pathlib import Path
from functools import lru_cache
BASE=Path(__file__).resolve().parent
FULL=('Alex Carter|Martin Fleming|James Pond|Emily Parker|Emma Torreaux|Monica Dalton|'
      'Skye Simmons|Daniel Copper|Monica Woods|Sydney Parks|Brian Garner|Garth Yates|'
      'Peter Parker|Ron Walters|Jennifer Brown|Emma Watson|Marco Rossi|Monika Lockwood|'
      'Sarah Fox|Martin Copper|Alicia Torreaux|Alexis Cantrell|Max Callan|Melissa Chen|'
      'Lane Mccarthy|Monica Dolton|Martin Lee|Patrick Brown').split('|')
ALIASES={'uk':'Алісо','ru':'Алиса','be':'Аліса','kk':'Алиса','fa':'آلیس','ko':'앨리스','ar':'أليس','he':'אליס','uz':'Alisa'}
@lru_cache(maxsize=20)
def actors(lang):
    groups=json.loads((BASE/'cast_keys.json').read_text())
    if lang in ('ru','be','uk','kk'):
        h,*rows=(BASE/'cast_cyrillic.tsv').read_text().strip().splitlines()
        column=h.split('|').index(lang)
        names={r.split('|')[0]:r.split('|')[column] for r in rows}
    else:
        region='west' if lang in ('de','fr','it','es','pt-br','pl','nl') else 'east'
        names=json.loads((BASE/f'cast_{region}.json').read_text())[lang]
    if set(names)!=set(sum(groups.values(),[])):raise ValueError('incomplete cast '+lang)
    result={k:names[k] for k in groups['male']+groups['female']}
    for full in FULL:
        first,last=full.split()
        given=names[first]
        family=names['Dalton' if last=='Dolton' else last]
        if first in groups['female']:
            if lang in ('ru','kk') and last in ('Parker','Brown'):family+='а'
            if lang=='be' and last in ('Parker','Brown'):family=family[:-2]+'ава' if last=='Parker' else 'Лебедзева'
        result[full]=family+given if lang=='ko' else given+' '+family
    return result

def replace_greeting(code,text):
    token=ALIASES.get(code,'Alice')
    if token not in text and 'Alice' not in text:return text
    # Only address text. The peer reference itself is resolved separately.
    if any(t in text for t in ('://','@','/','_')):return text
    name=actors(code)['Alice'] if code!='uk' else 'Ганно'
    return text.replace(token,name).replace('Alice',name)
