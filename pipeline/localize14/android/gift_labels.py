"""Short native labels for the two-line upgrade sheet in the portrait crop.

Apply to this demo sheet only. A missing slot keeps Telegram's original
translation from the local XML pack. Never truncate a benefit at runtime.
"""
import re
from xml.sax.saxutils import escape

FIELDS = ('Gift2UpgradeText', 'GiftsFeature1Text', 'GiftsFeature2Text', 'GiftsFeature3Text')
TEXT = {
    'ar': ('حوّل هديتك إلى تحفة فريدة يمكنك نقلها أو بيعها بالمزاد.',
           'احصل على رقم وتصميم وخلفية ورمز فريد لهديتك.',
           'بِع هديتك على تيليجرام أو في أسواق NFT أخرى.',
           'اعرض هداياك في ملفك الشخصي واجعلها غلافًا أو حالة.'),
    'fa': ('هدیه را به یک اثر کلکسیونی برای انتقال یا حراج تبدیل کنید.',
           'برای هدیه شماره، مدل، پس‌زمینه و نماد ویژه بگیرید.',
           'هدیه را در تلگرام یا بازارهای NFT بفروشید.',
           'هدیه را در پروفایل، روی جلد یا در وضعیت نمایش دهید.'),
    'he': ('הפכו מתנה לפריט אספנות שאפשר להעביר או למכור במכירה פומבית.',
           None, None, None),
    'de': ('Verschenke oder versteigere dein Geschenk als einzigartiges Sammlerstück.',
           'Erhalte eine eigene Nummer, ein Modell, einen Hintergrund und ein Symbol.',
           'Verkaufe Geschenke auf Telegram oder anderen NFT-Märkten.',
           'Zeige Geschenke im Profil, als Titelbild oder als Status.'),
    'fr': ('Transformez ce cadeau en objet de collection à offrir ou à vendre aux enchères.',
           'Obtenez un numéro, un modèle, un décor et un symbole uniques.',
           None,
           'Affichez vos cadeaux sur votre profil, en couverture ou en statut.'),
    'it': ('Trasforma il regalo in un pezzo da collezione da cedere o mettere all’asta.',
           'Ottieni un numero, un modello, uno sfondo e un simbolo unici.',
           None, None),
    'nl': (None, 'Krijg een uniek nummer, model, achtergrond en symbool.', None, None),
    'ms': ('Jadikan hadiah anda koleksi unik yang boleh dipindah milik atau dilelong.',
           'Dapatkan nombor, model, latar dan simbol unik untuk hadiah anda.',
           None, None),
    'pt-br': (None, 'Ganhe um número, modelo, fundo e símbolo únicos para seu presente.', None, None),
    'ru': ('Коллекционный подарок можно передать или продать на аукционе.',
           'У подарка появятся уникальный номер, модель, фон и узор.',
           None,
           'Покажите подарок в профиле, на обложке или в статусе.'),
    'uk': ('Колекційний подарунок можна передати або продати на аукціоні.',
           'Подарунок отримає унікальний номер, модель, фон і візерунок.',
           None,
           'Покажіть подарунок у профілі, на обкладинці або в статусі.'),
    'be': ('Калекцыйны падарунак можна перадаць або прадаць на аўкцыёне.',
           'Падарунак атрымае ўнікальны нумар, мадэль, фон і ўзор.',
           'Прадайце падарунак у Telegram або на іншых NFT-пляцоўках.',
           'Пакажыце падарунак у профілі, на вокладцы або ў статусе.'),
    'kk': ('Коллекциялық сыйлықты басқаға беруге не аукционда сатуға болады.',
           'Сыйлыққа бірегей нөмір, үлгі, фон және таңба беріледі.',
           None,
           'Сыйлықты профильде, мұқабада немесе статуста көрсетіңіз.'),
    'pl': ('Prezent kolekcjonerski możesz przekazać dalej lub wystawić na aukcję.',
           'Zyskaj niepowtarzalny numer, model, tło i symbol prezentu.',
           None,
           'Pokaż prezenty w profilu, na okładce lub w statusie.'),
    'tr': ('Koleksiyon hediyenizi devredebilir veya açık artırmada satabilirsiniz.',
           'Hediyenize özgü bir numara, model, arka plan ve sembol edinin.',
           None,
           'Hediyeleri profilinizde, kapakta veya durumunuzda gösterin.'),
    'uz': ('Kolleksion hadyani boshqa odamga berish yoki auksionga qoʻyish mumkin.',
           'Hadyaga oʻziga xos raqam, model, fon va naqsh beriladi.',
           'Hadyani Telegram yoki boshqa NFT bozorlarida soting.',
           'Hadyalarni profil, muqova yoki statusingizda koʻrsating.'),
}

RECEIVED={
    'ar':'رقِّ هذه الهدية مجانًا لتحويلها إلى تحفة فريدة.',
    'fa':'هدیه را رایگان به یک اثر کلکسیونی تبدیل کنید.',
    'be':'Палепшыце гэты падарунак бясплатна, каб зрабіць яго калекцыйным.',
    'de':'Werte dieses Geschenk kostenlos zu einem einzigartigen Sammlerstück auf.',
    'fr':'Faites gratuitement de ce cadeau un objet de collection unique.',
    'nl':'Maak van dit cadeau gratis een uniek verzamelobject.',
    'pt-br':'Transforme este presente em um colecionável único de graça.',
    'tr':'Bu hediyeyi ücretsiz yükselterek koleksiyon parçasına dönüştürün.',
    'uk':'Безплатно перетворіть цей подарунок на унікальний колекційний.',
    'uz':'Bu hadyani bepul yaxshilab, kolleksion hadyaga aylantiring.',
    'ms':'Jadikan hadiah ini koleksi unik secara percuma.',
}
def labels(xml, code):
    items=dict(zip(FIELDS,TEXT.get(code,())))
    items['Gift2InfoInFreeUpgrade']=RECEIVED.get(code)
    for key, value in items.items():
        if not value:
            continue
        tag = f'<string name="{key}">{escape(value)}</string>'
        xml, count = re.subn(f'<string name="{key}">.*?</string>', lambda m: tag, xml, flags=re.S)
        if not count:
            xml = xml.replace('</resources>', tag + '\n</resources>')
    return xml
