from paths import *
import csv
s=P/'pipeline/review5-ios/audit'
g=O/'Проверка.txt'
f=list(csv.DictReader(open('comparisons/summary.tsv'),delimiter='\t'))
results=[]
for x in f:
 a=float(x['v4_motion_distance']);b=float(x['v5_motion_distance'])
 name=x['platform']+'_'+x['feature']+'.tsv'
 z=list(csv.DictReader(open('comparisons/'+name),delimiter='\t'))
 def env(p):return np.convolve([float(v[p+'_speed']) for v in z],np.ones(5)/5,'same')
 base,new,ref=map(env,['base','new','ref'])
 delta=np.abs(new-ref)-np.abs(base-ref)
 span=(max(0,int(np.argmax(np.convolve(delta,np.ones(16)/16,'valid')))))
 if b>=a:results.append((b-a,x['platform'],x['feature'],a,b,span+1,span+16))
assert len(results)==16
tail="""ГДЕ СКОРОСТЬ ОТЛИЧАЕТСЯ ОТ ЭТАЛОНА

В этих 16 роликах среднее расхождение с эталоном осталось тем же
или увеличилось. В столбцах V4 и V5 указано расхождение в пунктах
за кадр. В каждом ролике выбран отрезок из 16 кадров, где разница
между двумя версиями по этому показателю самая заметная в пользу V4.
Номера можно ввести в плеере через G. Величины чувствительны к сложным
фонам, стикерам, повороту экранов и видео внутри чатов. Наличие строки
в таблице само по себе не означает, что на экране есть рывок.

"""
tail+=f'{"ОС":<9} {"Файл":<28} {"V4":>7} {"V5":>7} {"Кадры":>12}\n'
for _,pl,k,a,b,x,y in sorted(results,reverse=True):
 tail+=f'{pl:<9} {k:<28} {a:>7.3f} {b:>7.3f} {x:>7}–{y:<4}\n'.replace('.',',')
g.write_text(g.read_text().split('ГДЕ СКОРОСТЬ ОТЛИЧАЕТСЯ')[0].rstrip()+'\n\n'+tail)
shutil.copy2(g,s/g.name)
shutil.copy2(V/'reviewdetail.py',s.parent/'post/reviewdetail.py')
print(tail[-865:])
