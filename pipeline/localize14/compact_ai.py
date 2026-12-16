"""Short chat copy with localized spelling errors for the AI correction sequence.

The marked spans encode what is typed first and the corrected result, in order.
Staging turns them into UTF-16 diff spans and a separate pair of emoji entities.
"""
import re
COPY={
'de':('Donnerstag kann ich nicht. Wie wäre es Freitagabend oder Samstag zum Mittagessen?',
      'Freitagabend 🌛 oder Samstagmittag 🌞?',
      'Ich [habbe|habe] auch am [sonntag|Sonntag] und [montag|Montag] frei. [Wo hin|Wohin] willst du [gehn|gehen]?'),
'nl':('Donderdag kan ik niet. Zullen we vrijdagavond eten of zaterdag samen lunchen?',
      'Vrijdagavond 🌛 of zaterdagmiddag 🌞?',
      'Ik [hep|heb] zondag en [maandg|maandag] ook [vrijj|vrij]. [waar|Waar] wil je [hen|heen]?'),
'es':('El jueves no puedo. ¿Cenamos el viernes o comemos juntos el sábado al mediodía?',
      '¿El viernes por la noche 🌛 o el sábado al mediodía 🌞?',
      'El [domigo|domingo] y el lunes [tambien|también] [estoi|estoy] libre. ¿[Donde|Dónde] quieres [hir|ir]?'),
'it':('Giovedì non posso. Ti va di cenare venerdì o di pranzare insieme sabato?',
      'Venerdì sera 🌛 o sabato a pranzo 🌞?',
      '[Anke|Anche] domenica e [lunedi|lunedì] non [lavvoro|lavoro]. [dove|Dove] [vuio|vuoi] andare?'),
'pt-br':('Quinta não dá. Que tal jantar na sexta ou almoçar juntos no sábado?',
      'Sexta à noite 🌛 ou sábado no almoço 🌞?',
      '[Tambem|Também] [to|estou] livre no domingo e na [segnda|segunda]. [aonde|Aonde] você [queri|quer] ir?'),
'fr':('Jeudi, je ne peux pas. On dîne vendredi soir ou on déjeune samedi midi ?',
      'Vendredi soir 🌛 ou samedi midi 🌞 ?',
      'Je [sui|suis] aussi libre [dimache|dimanche] et lundi. [tu|Tu] veux [allé|aller] [ou|où] ?'),
'ms':('Khamis saya sibuk. Kita makan malam Jumaat atau makan tengah hari Sabtu?',
      'Jumaat malam 🌛 atau Sabtu tengah hari 🌞?',
      'Saya [cutii|cuti] juga pada hari [ahad|Ahad] dan [isnin|Isnin]. [awak|Awak] nak pergi [kemana|ke mana]?'),
'id':('Kamis aku sibuk. Bagaimana kalau makan malam Jumat atau makan siang Sabtu?',
      'Jumat malam 🌛 atau Sabtu siang 🌞?',
      '[aku|Aku] juga libur hari [minggu|Minggu] dan [senin|Senin]. Kamu mau [pegi|pergi] [kemana|ke mana]?'),
'ru':('В четверг не могу. Может, поужинаем в пятницу или пообедаем в субботу?',
      'В пятницу вечером 🌛 или в субботу днём 🌞?',
      'В [воскрисенье|воскресенье] и [понеделник|понедельник] у меня [то же|тоже] выходные. [куда|Куда] [пойдёмм|пойдём]?'),
'uk':('У четвер не можу. Може, повечеряємо в п’ятницю чи пообідаємо в суботу?',
      'У п’ятницю ввечері 🌛 чи в суботу вдень 🌞?',
      'У [ниділю|неділю] й [понеділокк|понеділок] у мене [тежж|теж] вихідні. [куди|Куди] [підеммо|підемо]?'),
'be':('У чацвер не магу. Можа, павячэраем у пятніцу ці паабедаем у суботу?',
      'У пятніцу ўвечары 🌛 ці ў суботу ўдзень 🌞?',
      'У [нідзелю|нядзелю] і [панідзелак|панядзелак] у мяне [так сама|таксама] выхадныя. [куды|Куды] пойдзем?'),
'pl':('W czwartek nie mogę. Może kolacja w piątek albo wspólny obiad w sobotę?',
      'Piątek wieczorem 🌛 czy sobota w południe 🌞?',
      'W [niedziele|niedzielę] i [poniedzialek|poniedziałek] [tesz|też] mam wolne. [gdzie|Gdzie] chcesz [isc|iść]?'),
'tr':('Perşembe doluyum. Cuma akşamı ya da cumartesi öğlen birlikte yiyelim mi?',
      'Cuma akşamı 🌛 mı, cumartesi öğlen 🌞 mi?',
      'Pazar ve [pazartsi|pazartesi] de [bosum|boşum]. [nereye|Nereye] [gitmekk|gitmek] [istiyosun|istiyorsun]?'),
'uz':('Payshanba bandman. Juma kuni kechki ovqatga yoki shanba tushlikka nima deysan?',
      'Juma oqshomi 🌛 yoki shanba tushda 🌞?',
      '[Yakshamba|Yakshanba] va [dushamba|dushanba] ham [boʻshman|bo‘shman]. [qayerga|Qayerga] [boramz|boramiz]?'),
'kk':('Бейсенбіде бос емеспін. Жұма кеші не сенбі түскі асқа қалай қарайсың?',
      'Жұма кеші 🌛 әлде сенбі түсте 🌞?',
      '[Жексембі|Жексенбі] мен [дуйсенбіде|дүйсенбіде] де демаламын. [қайда|Қайда] [барамз|барамыз]?'),
'ko':('목요일은 바빠. 금요일 저녁에 같이 먹을까? 아니면 토요일 점심도 좋아.',
      '금요일 저녁 🌛 아니면 토요일 점심 🌞?',
      '나 [일요알|일요일]하고 [월요알|월요일]도 [쉬어어|쉬어]. [어디루|어디로] 갈까?'),
'he':('בחמישי אני לא יכול. נקבע לארוחת ערב בשישי או לצהריים בשבת?',
      'שישי בערב 🌛 או שבת בצהריים 🌞?',
      'גם ביום [ריאשון|ראשון] וביום [שיני|שני] אני [פנואי|פנוי]. [לאןן|לאן] בא לך ללכת?'),
'ar':('الخميس لا يناسبني. ما رأيك بالعشاء مساء الجمعة أو الغداء ظهر السبت؟',
      'مساء الجمعة 🌛 أم ظهر السبت 🌞؟',
      '[انا|أنا] في [اجازة|إجازة] يومي [الاحد|الأحد] والاثنين [ايضا|أيضًا]. [اين|أين] نذهب؟'),
'fa':('پنج‌شنبه نمی‌تونم. جمعه برای شام بریم بیرون یا شنبه برای ناهار؟',
      'جمعه شب 🌛 یا شنبه ظهر 🌞؟',
      '[یک شنبه|یکشنبه] و [دو شنبه|دوشنبه] هم [تعطیلمم|تعطیلم]. [کوجا|کجا] بریم؟')
}
INPUT="Thursday I'm busy, but Friday I'm free all evening – or we can do lunch on Saturday around noon instead."
SHORT="Thursday I can't, so either Friday evening or Saturday afternoon"
EMOJI="Thursday I can't, so either Friday evening 🌛 or Saturday afternoon 🌞"
WRONG="I should of said that im also available sunday and monday –there my days off. Wear do you want to go?"
RIGHT="I should have said that I'm also available Sunday and Monday – they're my days off. Where do you want to go?"
def pack(code):
    text,emoji,marked=COPY[code]
    tokens=re.compile(r'\[([^|\]]+)\|([^\]]+)\]')
    wrong=tokens.sub(lambda m:m[1],marked)
    right=tokens.sub(lambda m:m[2],marked)
    pairs=[[a,b] for a,b in tokens.findall(marked) if a!=b]
    assert emoji.count('🌛')==emoji.count('🌞')==1 and 3<=len(pairs)<=7
    assert len(text)<=95 and len(emoji)<=70 and len(right)<=90
    short=emoji.replace(' 🌛','').replace(' 🌞','')
    # Bind each symbol to its day even when a longer translation wraps.
    emoji=emoji.replace(' 🌛','\u00a0🌛').replace(' 🌞','\u00a0🌞')
    out={INPUT:text,SHORT:short,EMOJI:emoji,WRONG:wrong,RIGHT:right,
         '__ai_fix_pairs__':pairs,'Friday evening or Saturday at noon?':short}
    for key in list(out):
        out[key.replace('–there','– there')]=out[key]
        out[key.replace("'",'’')]=out[key]
    return out
