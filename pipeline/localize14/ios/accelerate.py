"""Decode and downsample via Apple's media engine, honoring the same per-take time map."""
import subprocess,os,numpy as np

def select(indices):
    spans=[]
    for n in sorted(set(indices)):
        if spans and n==spans[-1][1]+1:spans[-1][1]=n
        else:spans.append([n,n])
    chunks=[f'between(n,{a},{b})' if a!=b else f'eq(n,{a})' for a,b in spans]
    while len(chunks)>1:chunks=['('+'+'.join(chunks[i:i+22])+')' for i in range(0,len(chunks),22)]
    return chunks[0]
def decode(source,plan,region):
    h=1696 if region=='gift' else 1298 if region=='upload' else 1170
    crop=0 if region=='top' else 1696-h
    rule=select(plan)
    filters=(f"select='{rule}',scale_vt=w=780:h=1696:color_matrix=bt709,hwdownload,format=nv12,"
             f"crop=780:{h}:0:{crop},scale=in_color_matrix=bt709:out_range=full,format=rgb24,settb=1/60,setpts=N")
    cmd=['ffmpeg','-v','error','-threads','1','-hwaccel','videotoolbox','-hwaccel_output_format','videotoolbox_vld','-i',str(source),'-an','-filter_threads','1','-vf',filters,'-r','60','-fps_mode','cfr','-pix_fmt','rgb24','-f','rawvideo','-threads','1','-']
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,bufsize=780*h*6)
    previous=-1
    try:
        for n in plan:
            if n!=previous:
                buf=proc.stdout.read(780*h*3)
                if len(buf)!=780*h*3:raise RuntimeError(('Missing native sample',n,len(buf)))
                a=np.frombuffer(buf,'u1').reshape(h,780,3);previous=n
            yield a.copy()
        if proc.stdout.read(1) or proc.wait():raise RuntimeError('Unexpected decoded timestamp')
    finally:
        if proc.poll() is None:proc.terminate()
        proc.stdout.close()
        proc.wait()
