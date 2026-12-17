"""Local-only screenshot transport for a dedicated Android Emulator."""
import os,sys,time,threading
from pathlib import Path
from stage import WORK, read
sys.path.insert(0,str(WORK/'lib'))
import grpc
import emulator_controller_pb2 as wire
from emulator_controller_pb2_grpc import EmulatorControllerStub

class Stream:
    def __init__(self,port,seconds,receive):
        self.seconds=seconds
        self.receive=receive
        self.exit=False
        self.err=None
        self.frames=0
        pid=read(WORK/'workers'/f'{port}.pid')
        desc=Path.home()/f'Library/Caches/TemporaryItems/avd/running/pid_{pid}.ini'
        cfg=dict(s.split('=',1) for s in desc.read_text().splitlines() if '=' in s)
        assert int(cfg['grpc.port'])==3000+port
        self.channel=grpc.insecure_channel('127.0.0.1:'+cfg['grpc.port'],options=[('grpc.max_receive_message_length',20<<20)])
        self.stub=EmulatorControllerStub(self.channel)
        self.auth=(('authorization','Bearer '+cfg['grpc.token']),)
        self.req=wire.ImageFormat(format=wire.ImageFormat.RGB888,width=804,height=1748)
        self.buffer=None
        if (WORK/'workers'/f'{port}.mmap').exists():
            import mmap,tempfile
            self.memfile=tempfile.NamedTemporaryFile(prefix='premium-avd-',suffix='.rgb')
            self.memfile.truncate(804*1748*3)
            self.buffer=mmap.mmap(self.memfile.fileno(),804*1748*3,access=mmap.ACCESS_READ)
            self.req.transport.CopyFrom(wire.ImageTransport(channel=wire.ImageTransport.MMAP,handle=Path(self.memfile.name).as_uri()))
        self.thread=threading.Thread(target=self.run,daemon=True)
        self.thread.start()

    def run(self):
        try:
            for item in self.stub.streamScreenshot(self.req,timeout=self.seconds,metadata=self.auth):
                if self.exit:break
                if self.buffer is not None:
                    # Never submit a surface changed during readout. A second
                    # identical snapshot proves that the source is coherent.
                    import types
                    raw=self.buffer[:]
                    if self.buffer[:]!=raw:continue
                    item=types.SimpleNamespace(image=raw,seq=item.seq,timestampUs=item.timestampUs,format=item.format)
                self.receive(item)
                self.frames+=1
        except Exception as exc:
            if not self.exit:self.err=exc
    def finish(self):
        self.exit=True
        self.channel.close()
        self.thread.join(timeout=5)
        if self.buffer is not None:
            self.buffer.close()
            self.memfile.close()
        if self.err:raise self.err
if __name__=='__main__':
    import numpy as np
    import cv2 as cv
    when=[]
    def receive(item):
        if not when:
            print(item.format.width,item.format.height,len(item.image),flush=True)
            a=np.frombuffer(item.image,np.uint8).reshape(item.format.height,item.format.width,3)
            cv.imwrite(str(WORK/'first-stream.jpg'),cv.resize(a[:,:,::-1],(260,565),interpolation=cv.INTER_AREA))
        when.append([item.seq,item.timestampUs,time.monotonic()])
    s=Stream(int(sys.argv[1]),12,receive)
    time.sleep(7.)
    s.finish()
    if len(when)>1:
        a=np.array(when)
        print(a.shape,when[-1][0],len(when)/np.ptp(a[:,2]),np.percentile(np.diff(a[:,1])*.001,[50,95,99,100]))

class Take:
    """One native frame per 1/60s on the client clock. Keep actual display timestamps.

    streamScreenshot sends damage events, not a constant-rate video stream. On an
    unchanged screen the last buffer remains the displayed image until a new
    buffer arrives. Sample that buffer, preserving all legitimately static holds.
    """
    def __init__(self,port,sc,stem,ts,name):
        import subprocess,queue
        import numpy as np
        self.np=np
        self.stem=stem
        self.port=port
        self.rows=[]
        self.flash=None
        self.count=round(60*(sc['duration']+sc.get('tail',.5)))
        self.lead=sc['lead']
        self.ts=ts
        self.displayed=None
        self.origin=0
        self.exposures=[]
        self.head=sc.get("idleFrames",0)
        self.rewind={'more_upload':32,'no_ads':40}.get(name,0)
        self.rewind_frames=[]
        self.count+=self.head
        self.skip=sc.get('skipFrames',[0,0])
        self.total_height=1696 if name=='pm_noforwards' else 1170
        self.y=542 if sc.get('region')=='bottom' else 246 if name in ('todo','wallpapers') else 120 if name=='effects' and sc.get('usefulHeight')==467 else 0
        if name=='last_seen' and sc.get('fitSettings'):self.y=186
        crop=1748 if self.total_height!=1170 else 1206
        import importlib,present14
        importlib.reload(present14)
        from scroll_grid import windows
        self.sampler=present14.Picker(self.y,crop,name,windows(sc))
        self.dest=Path(str(stem)+'.cut.mov')
        if self.dest.exists():raise RuntimeError('would replace an existing recording')
        self.tmp=self.dest.with_suffix('.part.mov')
        cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size','804x1748','-framerate','60','-i','-',
            '-filter_threads','1','-vf',f'crop=804:{crop}:0:{self.y},scale=780:{self.total_height}:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24',
            '-c:v','libx264rgb','-crf','0','-threads','2','-preset','ultrafast','-g','30','-enc_time_base','1:60','-video_track_timescale','60000',self.tmp]
        self.proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        self.q=queue.Queue(maxsize=160)
        self.worker=threading.Thread(target=self.encode,daemon=True)
        self.worker.start()
        self.stream=Stream(port,int((sc['duration']+self.lead+1)*ts+46),self.receive)
    def encode(self):
        try:
            while True:
                image=self.q.get()
                if image is None:break
                content,repeats=image
                for _ in range(repeats):self.proc.stdin.write(content)
        finally:self.proc.stdin.close()
    def emit(self,n):
        if n<=0:return
        seq,stamp,image=self.displayed
        a=len(self.exposures)
        first,count=self.skip
        self.exposures.extend([[seq,stamp]]*n)
        n-=max(0,min(a+n,first+count)-max(a,first))
        if n>0:self.q.put((image,n),timeout=9)
    def receive(self,item):
        stamp=item.timestampUs
        seq=item.seq
        image=item.image
        if not image:return
        if (item.format.width,item.format.height)!=(804,1748):
            raise RuntimeError(f'bad stream extent {item.format.width}x{item.format.height}')
        if self.flash is None:
            rgb=self.np.frombuffer(image,self.np.uint8).reshape(1748,804,3)
            body=rgb[377:1370:28,88:732:34]
            if body.mean()>=24 or body.std()>=8:return
            self.flash=stamp
            self.origin=stamp+(self.lead-self.head/60)*self.ts*1000000
            self.step=self.ts*1000000/60.
        self.rows.append([seq,stamp])
        t=(stamp-self.origin)/self.step
        if t<self.head-.88-self.rewind:
            self.pre_roll=t,(seq,stamp,image)
            return
        if not self.sampler.samples and hasattr(self,'pre_roll'):
            self.sampler.push(*self.pre_roll)
            del self.pre_roll
        if not self.exposures and self.head:
            self.displayed=self.sampler.samples[-1][2] if self.sampler.samples else (seq,stamp,image)
            self.emit(self.head)
        if len(self.exposures)<self.count:
            self.sampler.push(t,(seq,stamp,image))
            self.drain(t-3.72)
    def drain(self,upto):
        # For the 4 GB loop, preserve the actual Android player and sticker
        # before the marker. Their final native clip frame leads into slot 0.
        while len(self.rewind_frames)-self.rewind<min(0,upto):
            index=len(self.rewind_frames)-self.rewind
            self.rewind_frames.append(self.sampler.choose(index,self.count-index))
        while len(self.exposures)<min(upto,self.count):
            slot=len(self.exposures)
            self.displayed=self.sampler.choose(slot,self.count-slot)
            self.emit(1)
    def close(self):
        from stage import save
        ok=False
        try:
            self.stream.finish()
            if not self.flash:raise RuntimeError('no AVD presentation marker')
            if len(self.rows)<2:raise RuntimeError('no live presentation frames')
            if not self.sampler.samples:raise RuntimeError('no SDK frame after lead')
            self.drain(self.count)
            ok=True
        finally:
            self.q.put(None,timeout=4)
            self.worker.join(90)
            rc=self.proc.wait(timeout=30)
        if not ok or rc:raise RuntimeError('incomplete stream')
        if self.rewind:
            import subprocess
            if len(self.rewind_frames)!=self.rewind:raise RuntimeError('missing player frames')
            dest=self.stem.parent/'rewind.mov'
            command=['ffmpeg','-v','error','-y','-f','rawvideo','-video_size','804x1748','-pixel_format','rgb24','-framerate','60','-i','-',
              '-filter_threads','1','-vf','crop=804:1206:0:542,scale=780:1170:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24',
              '-threads','2','-c:v','libx264rgb','-crf','0','-preset','ultrafast','-g','30',str(dest)]
            rec=subprocess.Popen(command,stdin=subprocess.PIPE)
            for index,stamp,image in self.rewind_frames:rec.stdin.write(image)
            rec.stdin.close()
            if rec.wait(timeout=35):raise RuntimeError('rewind encode')
            save(self.stem.parent/'rewind.json',self.sampler.log[:self.rewind])
            self.sampler.log=self.sampler.log[self.rewind:]
            self.rewind_frames=[]
        self.tmp.replace(self.dest)
        first,count=self.skip
        if count:
            del self.exposures[first:first+count]
            self.count-=count
        points=[t for _,t in self.rows]
        gaps=self.np.diff(points)
        ids=[n for n,t in self.exposures]
        duration=(points[-1]-points[0])/1e6
        unique=len(set(ids))
        maxgap=round(max(gaps)/1000,1)
        print('SDK display stream',self.port,'presented',len(points),'slots',self.count,'unique',unique,'longest display hold ms',maxgap,flush=True)
        save(Path(str(self.stem)+'.picks.json'),dict(source='AVD streamScreenshot',timeScale=self.ts,flash=self.flash,
            start=self.origin,skipFrames=self.skip,selection=self.sampler.log,count=self.count,samples=self.exposures,picks=ids,raw_frames=len(points),unique=unique,events=self.rows))
