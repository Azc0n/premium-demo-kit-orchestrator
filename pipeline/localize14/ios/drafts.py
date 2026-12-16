"""Keep the localized draft at the three visible lines that expose the native AI button."""
def prepare_lines(drafts, profile, lang):
    # Place newlines at natural phrase boundaries in the narrow composer.
    # Each replaces a single space, so the UTF-16 correction runs stay exact.
    # First draft, erroneous second draft and corresponding corrected spelling.
    parts={
        'ar':(('ما رأيك','أو الغداء'),('الاحد','اين'),('الأحد','أين')),
        'he':(('נקבע','או לצהריים'),('וביום','לאןן'),('וביום','לאן')),
        'ko':(('금요일','아니면'),('월요알도','어디루'),('월요일도','어디로')),
        'fr':((),('dimache','tu veux'),('dimanche','Tu veux')),
        'es':((),('tambien','¿Donde'),('también','¿Dónde')),
        # The one-line preview otherwise shows half a glyph before «развернуть».
        'ru':((),('у меня','куда'),('у меня','Куда')),
        'uk':((),('у мене','куди'),('у мене','Куди')),
        'id':((),('minggu','Kamu'),('Minggu','Kamu')),
        'tr':((),('de bosum','nereye'),('de boşum','Nereye')),
        'it':((),('non lavvoro','dove'),('non lavoro','Dove')),
        'nl':((),('ook vrijj','waar'),('ook vrij','Waar')),
        'pt-br':((),('no domingo','aonde'),('no domingo','Aonde')),
        'fa':(('جمعه','یا شنبه'),('هم تعطیلمم','کوجا'),('هم تعطیلم','کجا')),
        'pl':((),('tesz','gdzie'),('też','Gdzie')),
        'ms':((),('hari ahad','awak'),('hari Ahad','Awak')),
        'uz':((),('ham boʻshman','qayerga'),('ham bo‘shman','Qayerga')),
        'kk':((),('де демаламын','қайда'),('де демаламын','Қайда')),
        'be':((),('у мяне','куды'),('у мяне','Куды')),
    }
    if lang not in parts:return
    correction=next(r for r in profile['aiEditor']['aiResponses'] if r['mode']=='fix')
    for node,breaks in zip([*drafts,correction],parts[lang]):
        for marker in breaks:
            assert ' '+marker in node['text'],(lang,marker,node['text'])
            node['text']=node['text'].replace(' '+marker,'\n'+marker,1)
