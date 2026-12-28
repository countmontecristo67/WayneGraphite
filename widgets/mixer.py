"""One loop per source. Open the output only on request."""
import ctypes as c, wave
from pathlib import Path
TRACKS={'rain':'Дождь','storm':'Гром','fire':'Камин','wind':'Ветер','city':'Ночной город'}
class Mixer:
    dev=ctx=None
    def start(self,volume):
        self.close()
        a=self.al=c.CDLL('libopenal.so.1')
        a.alcOpenDevice.restype=a.alcCreateContext.restype=c.c_void_p
        self.dev=c.c_void_p(a.alcOpenDevice(None))
        if not self.dev:raise OSError()
        self.ctx=c.c_void_p(a.alcCreateContext(self.dev,None))
        if not self.ctx or not a.alcMakeContextCurrent(self.ctx):self.close();raise OSError()
        self.channels={}
        try:
            for name in TRACKS:
                with wave.open(str(Path(__file__).parent/'audio'/(name+'.wav'))) as f:
                    data=f.readframes(f.getnframes())
                b=c.c_uint();s=c.c_uint()
                a.alGenBuffers(1,c.byref(b));a.alGenSources(1,c.byref(s))
                a.alBufferData(b,0x1103,data,len(data),48000)
                a.alSourcei(s,0x1009,b);a.alSourcei(s,0x1007,1)
                self.channels[name]=s
                self.set(name,volume[name]);a.alSourcePlay(s)
                if a.alGetError():raise OSError()
        except Exception:
            self.close()
            raise
    def set(self,name,value):
        if self.ctx:self.al.alSourcef(self.channels[name],0x100A,c.c_float(.42*value/100))
    def close(self):
        if self.ctx:
            for s in getattr(self,'channels',{}).values(): self.al.alSourceStop(s)
            self.al.alcMakeContextCurrent(None);self.al.alcDestroyContext(self.ctx);self.ctx=None
        if self.dev:self.al.alcCloseDevice(self.dev);self.dev=None
