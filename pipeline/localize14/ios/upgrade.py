"""Render the three short strings hardcoded in GiftViewScreen's demo branch in UIKit."""
from native import *
import base64
labels={
 'ru':['Уникальная модель и номер.','Продайте подарок на площадке.','Установите подарок как статус.'],
 'ar':['احصل على طراز ورقم فريدين.','تداول هديتك في الأسواق.','ضع هديتك كحالة لملفك الشخصي.'],
 'de':['Ein einzigartiges Modell mit Nummer.','Handle auf Marktplätzen mit Geschenken.','Zeige es als Status in deinem Profil.'],
 'fr':['Un modèle et un numéro uniques.','Revendez votre cadeau sur le marché.','Affichez-le en statut sur votre profil.'],
 'ko':['고유한 모델과 번호를 받으세요.','마켓에서 선물을 거래하세요.','프로필 상태로 설정하세요.'],
 'es':['Recibe un modelo y un número únicos.','Vende tu regalo en el mercado.','Úsalo como estado en tu perfil.'],
 'uk':['Унікальна модель і номер.','Продайте подарунок на майданчику.','Установіть подарунок як статус.'],
 'id':['Dapatkan model dan nomor unik.','Jual hadiah Anda di pasar.','Gunakan sebagai status profil.'],
 'tr':['Benzersiz bir model ve numara al.','Hediyeni pazarda sat.','Profilinde durum olarak göster.'],
 'it':['Ricevi un modello e un numero unici.','Vendi il regalo sul mercato.','Usalo come stato del profilo.'],
 'nl':['Krijg een uniek model en nummer.','Verkoop je cadeau op de markt.','Stel het in als profielstatus.'],
 'pt-br':['Receba um modelo e um número únicos.','Negocie seu presente no mercado.','Use como status do seu perfil.'],
 'fa':['مدل و شمارهٔ منحصربه‌فرد بگیرید.','هدیه را در بازار معامله کنید.','آن را به‌عنوان وضعیت خود بگذارید.'],
 'pl':['Zyskaj unikalny model i numer.','Sprzedaj prezent na rynku.','Ustaw jako status w profilu.'],
 'ms':['Dapatkan model dan nombor unik.','Jual hadiah anda di pasaran.','Jadikan hadiah sebagai status profil.'],
 'uz':['Noyob model va raqam oling.','Sovgʻani bozorda soting.','Uni profil holati qilib belgilang.'],
 'kk':['Бірегей үлгі мен нөмір алыңыз.','Сыйлықты нарықта сатыңыз.','Оны профиль күйі етіп қойыңыз.'],
 'be':['Унікальная мадэль і нумар.','Прадайце падарунак на пляцоўцы.','Усталюйце падарунак як статус.'],
 'he':['קבלת דגם ומספר ייחודיים.','ניתן לסחור במתנה בשוק.','אפשר להציג אותה כסטטוס בפרופיל.'],
}
def build(device):
    helper=I/'UpgradeText'
    sdk=subprocess.check_output(['xcrun','--sdk','iphonesimulator','--show-sdk-path'],text=True).strip()
    subprocess.run(['xcrun','--sdk','iphonesimulator','swiftc','-target','arm64-apple-ios18.0-simulator','-sdk',sdk,P/'UpgradeText.swift','-o',helper],check=True)
    udid=(I/'dev'/device).read_text().strip()
    titles=[(lang,n,row) for lang,rows in labels.items() for n,row in enumerate(rows)]
    from rebuild import SIM
    raw=subprocess.check_output([*SIM,'spawn',udid,helper,*(row for _,_,row in titles)],text=True)
    plates=[base64.b64decode(line) for line in raw.splitlines() if line.startswith('iVBORw0')]
    if len(plates)!=len(titles):raise ValueError('Missing simulator title')
    for (lang,n,row),data in zip(titles,plates):
        dest=I/'upgrade'/lang;dest.mkdir(parents=True,exist_ok=True)
        (dest/f'{n}.png').write_bytes(data)
    print(len(plates),'captured UIKit texts')
if __name__=='__main__':build(sys.argv[1])
