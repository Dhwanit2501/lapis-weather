"""Local PCM library. Map read-only so unused samples take no heap space.

Accessed by the audio worker or offline tests only. No FFmpeg, downloading or
unpacking at playback time. Each voice retains its own playback position.
"""
from array import array
from functools import lru_cache
from mmap import mmap, ACCESS_READ
from pathlib import Path
import sys
import wave

RATE=22050
ROOT=Path(__file__).with_name('sounds')
LOOPS=('surf','creek','falls','leaves','crickets')
RAIN=('rain_drizzle.wav','rain.wav','rain_heavy.wav')
TEXTURE={'urban':None,'forest':'rain_leaves.wav','water':'rain_water.wav','open':'rain_open.wav'}


@lru_cache(maxsize=32)
def pcm(name):
    with (ROOT / name).open('rb') as f, wave.open(f,'rb') as src:
        frames=src.getnframes()
        if (src.getframerate(),src.getnchannels(),src.getsampwidth())!=(RATE,1,2):
            raise ValueError(f'Invalid format: {name}')
        # wave has parsed all optional RIFF chunks. Verify the data offset
        # with a real read rather than assuming a 44-byte WAV header.
        if not frames or len(src.readframes(1))!=2:
            raise ValueError(f'Empty audio: {name}')
        start=f.tell()-2
        view=memoryview(mmap(f.fileno(),0,access=ACCESS_READ))[start:start+2*frames]
        if len(view)!=2*frames:
            raise ValueError(f'Incomplete audio: {name}')
        if sys.byteorder=='little':
            return view.cast('h')
        data=array('h',view.tobytes());data.byteswap()
        return memoryview(data).toreadonly()


@lru_cache(maxsize=8)
def family(prefix):
    names=tuple(sorted(p.name for p in ROOT.glob(prefix+'_*.wav')))
    if not names:
        raise ValueError(f'Missing recordings for {prefix}')
    return names


def check_library():
    names=['drops.wav',*RAIN,*(v for v in TEXTURE.values() if v),
           *(f'nature_{key}.wav' for key in LOOPS)]
    for key,count in (('bird',3),('gull',2)):
        variants=family(key)
        if len(variants)<count:
            raise ValueError(f'Incomplete {key} library')
        names.extend(variants)
    names.extend(f'thunder_{role}.wav' for role in ('near','middle','far'))
    for name in names:
        pcm(name)
    for credit in ('CREDITS','BIRDS','THUNDER','NATURE','RAIN'):
        if not (ROOT / (credit+'.md')).is_file():
            raise ValueError(f'Missing recording credits: {credit}')
    return len(names)


class Loop:
    """Seamless recording with a random entry point and interpolated gain."""
    def __init__(self,name,rng):
        self.name=name
        self.rng=rng
        self.pos=None
        self.gain=None

    def mix(self,out,level):
        data=pcm(self.name)
        pos=self.pos if self.pos is not None else self.rng.randrange(len(data))
        target=level/32768
        g=target if self.gain is None else self.gain
        step=(target-g)/max(1,len(out))
        for i in range(len(out)):
            g+=step
            out[i]+=data[pos]*g
            pos+=1
            if pos==len(data):pos=0
        self.pos,self.gain=pos,target


class Clip:
    def __init__(self,name,level=1.,cutoff=1.):
        self.name=name
        self.data=pcm(name)
        self.gain=level/32768
        self.cutoff=cutoff
        self.body=0.
        self.age=0
        self.length=len(self.data)

    def mix(self,out):
        count=min(len(out),self.length-self.age)
        body=self.body
        for i in range(count):
            body+=self.cutoff*(self.data[self.age+i]-body)
            out[i]+=self.gain*body
        self.body=body
        self.age+=count
        return self.age<self.length
