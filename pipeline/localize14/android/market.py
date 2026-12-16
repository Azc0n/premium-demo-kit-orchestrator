"""Fill the three new Gift Market labels absent from older exports."""
from stage import *
from xml.sax.saxutils import escape
MARKET={
'ru':('Маркет подарков','%1$s в продаже','Поиск подарков'),
'de':('Geschenkemarkt','%1$s im Angebot','Sammlerstücke suchen'),
'ar':('سوق الهدايا','%1$s للبيع','بحث عن مقتنيات'),
'he':('שוק המתנות','%1$s למכירה','חיפוש פריטי אספנות'),
'fa':('بازار هدیه','%1$s برای فروش','جستجوی هدیه‌های کلکسیونی'),
'nl':('Cadeaumarkt','%1$s te koop','Verzamelobjecten zoeken'),
'es':('Mercado de regalos','%1$s a la venta','Buscar coleccionables'),
'it':('Mercato dei regali','%1$s in vendita','Cerca oggetti da collezione'),
'pt-br':('Mercado de presentes','%1$s à venda','Buscar colecionáveis'),
'ko':('선물 마켓','판매 중 %1$s개','수집품 검색'),
'ms':('Pasaran Hadiah','%1$s untuk dijual','Cari koleksi'),
'fr':('Marché des cadeaux','%1$s en vente','Rechercher des objets de collection'),
'id':('Pasar Hadiah','%1$s dijual','Cari koleksi'),
'uk':('Ринок подарунків','%1$s у продажу','Пошук подарунків'),
'uz':('Sovg‘alar bozori','%1$s ta sotuvda','Kolleksiya buyumlarini qidirish'),
'pl':('Rynek prezentów','%1$s w sprzedaży','Szukaj przedmiotów kolekcjonerskich'),
'tr':('Hediye Pazarı','%1$s satışta','Koleksiyon öğesi ara'),
'kk':('Сыйлықтар нарығы','%1$s сатылымда','Коллекциялық сыйлықтарды іздеу'),
'be':('Рынак падарункаў','%1$s у продажы','Пошук падарункаў')}
def labels(text,code):
    block=''
    for k,v in zip(('WalletOnchainGiftTitle','GiftMarketListed','GiftMarketSearchHint'),MARKET[code]):
        if f'name="{k}"' not in text:block+=f'    <string name="{k}">{escape(v)}</string>\n'
    return text.replace('</resources>',block+'</resources>')

def inject(pf,sc):
    ref=PIPE/'review9/droid13/profiles/gifts/collections'
    pf['contacts'][0]['giftCollections']=read(ref/'profile.android.json')['contacts'][0]['giftCollections']
    items=[b for b in sc['beats'] if not 11.4<=b['t']<14.8]
    page=read(ref/'script.android.json')['beats'][1:3]
    for beat,t in zip(page,[10.77,11.48]):beat['t']=round(t,5)
    items+=page
    sc['beats']=sorted(items,key=lambda b:b['t'])
    sc['lead']=4.
