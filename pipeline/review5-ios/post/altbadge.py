from paths import *
import normalize as nm
nm.FFMPEG=str(P/'pipeline/bin/ffmpeg');nm.FFPROBE=str(P/'pipeline/bin/ffprobe')
B='profile_badge'
exec((W/'motion5/badger.py').read_text().split('def readraw',1)[0].split("def xs(f):",1)[1].join(['def xs(f):','']))
def scores(pos):
 out=[]
 for start,end in [(30,58),(151,186)]:
  v=pos[start:end+1].astype(float)
  out += [round(float(x),2) for x in (np.sqrt(np.mean(np.diff(v,n=2)**2)),abs(np.diff(v,n=2)).max(),np.mean(abs(v-F[start:end+1])))]
 return out
F=xs(frames(video(B,'iOS','ref'),390)).astype(float)
print('reference',scores(F))
print('selected',scores(xs(frames(video(B,'iOS','test'),390))))
for m in sys.argv[1:]:
 d=V/m/'ios'/B
 X=xs(frames(d/'take.raw.mp4',390,crop='crop=1206:1809:0:0:exact=1')).astype(float)
 orig=np.array(json.load(open(d/'mapping.json')));idx=orig.copy()
 cmd=(W/'motion5/badgemap3.py').read_text()
 part=cmd[cmd.index('def choose'):cmd.index('choose(30,58)')]
 exec('\n'.join(l for l in part.splitlines()if not l.lstrip().startswith(('for pos','print('))))
 for i,j in [(30,58),(151,186)]:
  try:choose(i,j)
  except ValueError:pass
 print(m,len(X),scores(X[orig]),'becomes',scores(X[idx]))
 if os.getenv('APPLY'):
  (d/'trimmed.map.json').write_text(json.dumps(idx.tolist()))
  src=d/'take.raw.mp4';dest=d/'trimmed.mp4'
  assert nm.encode(str(src),nm.probe(str(src)),idx.tolist(),str(dest))==300
