"""Build an offline, self-contained player beside the export tree."""
from deliver import *
from datetime import datetime
def build():
    names=dict(zip(DIRS,'Английский|Персидский|Немецкий|Нидерландский|Испанский|Арабский|Итальянский|Португальский (Бразилия)|Корейский|Малайский|Русский|Французский|Индонезийский|Украинский|Узбекский|Польский|Турецкий|Белорусский|Иврит|Казахский'.split('|')))
    list13=json.loads(CATALOG.read_text())['shows']
    titles=[(s['id'],s['title'],s['tracks']['iOS']['new']['frames']) for s in list13]
    live={}
    versions={}
    for code in DIRS:
        maps=[]
        for key in SCENES:
            platforms=[]
            for plat in PLAT:
                job=code,plat,key
                f=target(*job)
                if receipt(*job).exists() and f.is_file() and source(*job).is_file():
                    rec=json.loads(receipt(*job).read_text())
                    if rec['bytes']==f.stat().st_size:
                        platforms.append(plat)
                        versions[code+'/'+PLAT[plat]+'/'+key]=rec['sha256'][:12]
            maps.append(sum(1 if v=='iOS' else 2 for v in platforms))
        live[code]=maps
    count=sum(int(v==3)+int(v!=0) for flags in live.values() for v in flags)
    data=dict(names=names,dirs=DIRS,features=titles,live=live,versions=versions,count=count,stamp=datetime.now().strftime('%d.%m · %H:%M'))
    live_file=WORK/'live.js.stage'
    live_file.write_text('window.premiumUpdate('+json.dumps(data,ensure_ascii=False)+');')
    live_file.replace(HOME/'.premium-review-live.js')
    html=(HERE/'preview.html').read_text().replace('__STATE__',json.dumps(data,ensure_ascii=False))
    tmp=WORK/'player.html.stage'
    tmp.write_text(html)
    tmp.replace(HOME/'premium-review.html')
    print(data['stamp'],count,flush=True)
    return count
if __name__=='__main__':
    last=None
    while True:
        sig=(WORK/'progress.json').stat().st_mtime_ns,(HERE/'preview.html').stat().st_mtime_ns
        if sig!=last:
            current=build()
            last=sig
            if current==1280:break
        if '--watch' not in sys.argv or (WORK/'pause-export').exists():break
        if (WORK/'reload-preview').exists():
            (WORK/'reload-preview').rename(WORK/('preview-reloaded-'+str(time.time_ns())))
            os.execv(sys.executable,[sys.executable,'-u',*sys.argv])
        time.sleep(20)
