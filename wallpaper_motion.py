"""Short, monotonic transitions on the native one-bit panel."""
from functools import lru_cache
from random import Random
from PIL import Image
from wallpaper import SIZE


@lru_cache(maxsize=1)
def grain():
    # A fixed order, not fresh noise every frame. Each pixel changes only once.
    return Image.frombytes('L', SIZE, Random(4591).randbytes(SIZE[0]*SIZE[1]))


class Transition:
    def __init__(self):
        self.last = self.old = self.scene = self.conditions = None
        self.direction = 1
        self.slide = False
        self.cut = None
        self.returning = False

    def settle(self, now):
        self.old, self.started = self.last, now
        self.slide, self.cut, self.returning = False, None, True

    def show(self, frame, scene, conditions, now, options=None, hud='full'):
        if self.last is not None and (self.scene != scene or
                (self.conditions != conditions and not (self.slide and self.old is not None))):
            self.returning = False
            self.slide = self.scene != scene
            self.cut = None
            if self.slide and options and options.scene_cuts:
                from scene_cuts import choose
                self.cut=choose(self.scene,scene,conditions,options)
            self.started = now
            self.old = self.last
            self.sign = self.direction
            self.direction = 1
        self.scene, self.conditions = scene, conditions
        if self.old is not None:
            duration = (.88 if self.cut in ('train','ocean') else .68) if self.cut else .38 if self.slide else 1.8
            p = max(0, (now-self.started)/(.16 if self.returning else duration))
            if p >= 1:
                self.old = None
            elif self.cut:
                from scene_cuts import render
                night=isinstance(conditions,tuple) and conditions[1] in ('twilight','night')
                # A selection must be acknowledged on its first presented frame.
                frame=render(self.old,frame,self.cut,max(.012,p),self.sign,night,hud)
            elif self.slide:
                x = max(2, round(400*(.22*p+.78*p*p*(3-2*p)))) * self.sign
                out = Image.new(frame.mode, SIZE)
                out.paste(self.old, (-x, 0))
                out.paste(frame, (400*self.sign-x,0))
                frame = out
            elif frame.mode=='L':
                frame=Image.blend(self.old,frame,p*p*(3-2*p))
            else:
                threshold = round(256 * p*p*(3-2*p))
                mask = grain().point([255]*threshold+[0]*(256-threshold),mode='1')
                frame = Image.composite(frame,self.old,mask)
        self.last = frame
        return frame
