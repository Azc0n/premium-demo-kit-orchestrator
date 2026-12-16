from folders import *
for ix in [0,1]:
 dest='clean%d.rgb'%ix;src=raw[ix] if not ix else A/'folder_tags.android.en.raw.webm';D=Path(dest)
 if D.exists()and D.stat().st_size==210*1206*1808*3:continue
 adj='bt709'if not ix else 'bt601'
 filt=f'crop=1206:1808:0:0,scale=in_color_matrix={adj}:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24,settb=1/60,setpts=N'
 if ix:
    picks=json.load(open(A/'folder_tags.android.en.picks.json'))['picks'][:210]
    assert len(set(picks))==210
    filt='select='+"+".join('eq(n\\,%d)'%x for x in picks)+','+filt
 args=['ffmpeg','-v','error','-y','-threads','2','-filter_threads','1','-i',str(src),'-vf',filt,'-fps_mode','passthrough','-frames:v','210','-an','-f','rawvideo',dest]
 subprocess.run(args,check=True)
 print(ix,D.stat().st_size)
