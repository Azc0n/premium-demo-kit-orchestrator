from pathlib import Path
import os,sys,subprocess,shutil,json,tempfile
base=Path(os.environ['ANDROID7_OUT'])
project=Path(os.environ['ANDROID7_PROJECT'])
post=project/'pipeline/review5-ios/post'
android=project/'pipeline/review5-android'
src=Path(os.environ['ANDROID7_MEDIA'])/'bench/r71m/clips/folder_tags/out'
g=next(j['folderTags']for j in json.loads((src/'folder_tags.android.en.take.json').read_text())['lines'] if j.get('tag')=='t0' and 'folderTags' in j)
original=json.loads((post/'folds/geo1.json').read_text())
for t in ('tabs','pills'):assert all(a['px']==b['px']for a,b in zip(g[t],original[t]))
target=base/'folder_tags.mp4'
with tempfile.TemporaryDirectory(dir=base) as tmp:
 d=Path(tmp)/'folds';shutil.copytree(post/'folds',d)
 (d/'geo1.json').write_text(json.dumps(g))
 r=d/'render.py'
 # Keep one clean elevation for all native tabs. Only the title sticker is
 # animated here, and it continues to play from the emulator stream.
 r.write_text(r.read_text().replace("""frame=raw[t].copy()
        k=min(1.,max(.29,ks[t]))""","""frame=cv.addWeighted(neutral,k,bg,1-k,0.)
        frame[:156]=raw[t,:156]
        frame[156:300,270:440]=raw[t,156:300,270:440]""").replace("-.01,-.025,-.019,-.009,-.002", ".018,.004,-.004,-.006,-.003"))
 f=d/'folders.py'
 f.write_text(f.read_text().replace('A=BASE/"android4/raw/clips/folder_tags/out"', 'A=Path('+repr(str(src))+')'))
 env=dict(os.environ,PYTHONPATH=str(post),PW=str(project),PATH=str(project/'pipeline/bin')+os.pathsep+os.environ['PATH'])
 def run(*args):subprocess.run([sys.executable,*map(str,args)],cwd=d,env=env,check=True)
 run('-c',(d/'pull.py').read_text().replace('for ix in [0,1]:','for ix in [1]:'))
 run('render.py',1)
 processor=project/'pipeline/tools/finish_clip.py'
 run(processor,'finish','--in',d/'Android/pulse.mov','--region','top','--out',target,'--frames','210','--seam','force','--allow-seam','--preset','fast','--crf','12')
 run(processor,'verify','--in',target,'--loop','--status-bar','android','--sheet',d/'test.png')
