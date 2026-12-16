from phase import *
from functools import lru_cache
p=W/json.load(open('edits/Android/rich_formatting/done.json'))['src']
@lru_cache(None)
def s():
 t=V/'richbank.npy'
 if not t.exists():
  a=frames(p,780,sel=[119,151,*(range(299,721))]);np.save(t,a)
 return dict(zip([119,151,*range(299,721)],np.load(t,mmap_mode='r')))
class Edit:
 ios=False
 def still(self,i):return s()[i]
if __name__=='__main__':
 q=s();print(q[340].shape)
 for i in [119,151,299,340,358,401,490,546,606,690]:
  Image.fromarray(q[i]).resize((390,585)).save('qa/rr'+str(i)+'.png')
