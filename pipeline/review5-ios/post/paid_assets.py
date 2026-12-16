from paths import *
from noads import LottieAnimation
import gzip
T=P/'telegram-ios-master'
fn=sorted((T/'submodules/TelegramUI/Resources/Animations/star_up').glob('*.tgs'))+[T/'Telegram/Telegram-iOS/Resources/DemoStarEmoji.tgs',T/'tools/promo-demo/qr-studio/assets-example/star.tgs']
if __name__=='__main__':
 sheet=Image.new('RGB',(106*8,106*len(fn)),(57,82,91))
 for n,f in enumerate(fn):
  a=LottieAnimation.from_tgs(str(f));m=json.loads(gzip.decompress(f.read_bytes()))
  print(n,f.name,m['fr'],m['op'],m['w'],[v.get('nm','-')[:25] for v in m['layers'][:4]])
  for i,frame in enumerate(np.linspace(0,m['op']-1,8)):
   pic=a.render_pillow_frame(frame_num=int(frame),width=106,height=106)
   sheet.paste(pic,(106*i,106*n),pic)
 sheet.save('qa/m-stars.jpg',quality=93)
