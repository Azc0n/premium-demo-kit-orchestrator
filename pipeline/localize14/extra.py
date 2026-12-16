"""Resolve new demo copy and emoji variants while preserving all custom entity names."""
import json, re, os
from pathlib import Path
P=Path(__file__).resolve().parent
D=P.parents[1]/'.local/locale14'
read=lambda f:json.loads(f.read_text())
def make(code):
    tr=read(D/'ui/translations'/f'{code}.json')
    more=P/'ui/more'/f'{code}.json'
    out=read(more) if more.exists() else {}
    for f in sorted((P/'translations').glob('*.tsv')):
        rows=f.read_text().strip().splitlines()
        keys=rows[0].split('|')[1:]
        vals=[line.split('|')[1:] for line in rows[1:] if line.split('|')[0]==code]
        assert len(vals)==1 and len(vals[0])==len(keys),(f,code)
        for k,v in zip(keys,vals[0]):
            out[k.replace('~','\n')]=v.replace('~','\n').replace('@',tr['Sweet Bakery'])
    def match(starts,contains=''):
        return next((k,v) for k,v in tr.items() if k.startswith(starts) and contains in k)
    def change(prefix,present,*pairs):
        en,t=match(prefix,present)
        for old,new in pairs:
            en=en.replace(old,new)
            t=t.replace(old,new)
        out[en]=t
    change('You coming to the party','name=skull',('[💀](tg://emoji?name=skull)','[✨](tg://emoji?name=sparkles)'))
    change('I still need to buy','name=ninny',('[🍒](tg://emoji?name=love)','[🎁](tg://emoji?name=gift)'))
    change('You should add some motion','',('😁','[😁](tg://emoji?name=grin)'))
    change('🎉 in the office','',('🎉','[🎉](tg://emoji?name=party)'))
    change('Weekend is coming','fox-grin',('[🦊](tg://emoji?name=fox-grin)','[😇](tg://emoji?name=apple-halo)'))
    out['Weekend is coming']=match('Weekend is coming','fox-grin')[1].replace('[🦊](tg://emoji?name=fox-grin)','').strip()
    en,t=match('Hi, I need a flower bouquet')
    for first,second in [('🌸','🌷'),('🌷','🌸')]:
        def flowers(s):return s.replace('[🪼](tg://emoji?name=jellyfish)','').replace('🪸',second).replace('\n\n',f' [{first}](tg://emoji?name=jellyfish)\n\n')
        out[flowers(en)]=flowers(t)
    out['Hello! Are there any seats available\nfor the next flight to Mars, and could\nyou provide the price details?']=match('Hello! Are there any seats')[1]
    out["Don't forget, the party\nis this Friday!"]=match("Don't forget, the party")[1]
    out["I'd recommend Beijing: it's a modern metropolis of high-rises, but it also has hutongs and parks to relax in."]=match("I'd recommend Beijing")[1]
    out['I’d love to visit China, but not a big city. Where can I go for a relaxing vacation?']=match('I’ve always wanted to go to China')[1]
    out['Yangshuo! Backpackers and nature lovers can enjoy a boat trip on the Li River among the hills and rocky peaks. [🐶](tg://emoji?name=shiba-wow)']=match('Yangshuo!')[1]
    out['Recital program.pdf']=tr['Recital program']+'.pdf'
    en,t=match('Bold Line Art,')
    for k in ['Bold Line Art, Vibrant Colors…','Bold Line Art, Vibrant Colors, Intricate Panel Layouts, Tiefling, Green Cape, Leather Armour…']:
        out[k]='‚'.join(re.split('[,،、]',t)[:k.count(',')+1]).replace('‚','،' if code in ['ar','fa'] else ',')+'…'
    for key,val in list(out.items()):
        if '’' in key:out[key.replace('’',"'")]=val
        if '...' in key:out[key.replace('...','…')]=val
    from compact_ai import pack
    out.update(pack(code))
    dest=D/'extra'/f'{code}.json'
    dest.parent.mkdir(exist_ok=True)
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(dest)
    return len(out)
if __name__=='__main__':
    for f in sorted((D/'ui/translations').glob('*.json')):
        if f.stem!='en':print(f.stem,make(f.stem))
