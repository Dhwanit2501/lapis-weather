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

    def show(self, frame, scene, conditions, now):
        if self.last is not None and (self.scene != scene or self.conditions != conditions):
            self.slide = self.scene != scene
            self.started = now
            self.old = self.last
            self.sign = self.direction
            self.direction = 1
        self.scene, self.conditions = scene, conditions
        if self.old is not None:
            p = max(0, (now-self.started)/(.38 if self.slide else 1.8))
            if p >= 1:
                self.old = None
            elif self.slide:
                x = max(2, round(400 * (1 - (1 - p)**3))) * self.sign
                out = Image.new('1', SIZE)
                out.paste(self.old, (-x, 0))
                out.paste(frame, (400*self.sign-x,0))
                frame = out
            else:
                threshold = round(256 * p*p*(3-2*p))
                mask = grain().point([255]*threshold+[0]*(256-threshold),mode='1')
                frame = Image.composite(frame,self.old,mask)
        self.last = frame
        return frame
