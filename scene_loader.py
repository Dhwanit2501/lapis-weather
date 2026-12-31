"""Warm one requested destination at a time, away from the display loop."""
import asyncio
import logging
import sys
from dataclasses import replace
from math import exp
from PIL import Image


def _build(*args):
    # A 5 ms interpreter quantum can block the display once for *each*
    # Pillow operation that releases the GIL. Yield sooner only while the
    # single cold builder is competing with the live compositor.
    interval = sys.getswitchinterval()
    try:
        sys.setswitchinterval(min(interval, .00045))
        return _warm(*args)
    finally:
        sys.setswitchinterval(interval)


def _warm(render, args, previous, target, sign, conditions):
    # No bus access, audio, LEDs, or network. Only immutable report snapshots
    # and a private copy of the options cross into this worker.
    plane = render(*args, split=True)
    plane.finish(plane.art, plane.t, plane.sample)
    if plane.options.scene_cuts:
        import scene_cuts
        style = scene_cuts.choose(previous, target, conditions, plane.options)
        scene_cuts.render(plane.art, plane.art, style, .37, sign, plane.night, 'photo')


class SceneLoader:
    """One in-flight build and no queue. A fast swipe supersedes any old request.

    The worker only primes the caches. The compositor uses a fresh
    time, tilt and rain sample for the real reveal, never a stale exposure.
    """
    def __init__(self):
        self.job = self.key = self.start = self.base = None

    def reset(self):
        # Never queue work on hide. A running native call can finish; even
        # then its result cannot cross into a different visibility generation.
        self.start = self.base = self.key = None
        if self.job is not None and self.job.done():
            if not self.job.cancelled():
                self.job.exception()
            self.job = None

    def waiting(self, transition, target, conditions, now, render, args):
        if transition.scene is None or transition.scene == target:
            if self.base is not None:
                # Reversing a swipe before the new view appears: ease back
                # from the currently shown push instead of snapping home.
                transition.settle(now)
            self.reset()
            return False
        if self.job is not None and self.job.done():
            job, self.job = self.job, None
            error = None if job.cancelled() else job.exception()
            if self.key == target and not job.cancelled():
                if error:
                    logging.getLogger('bay-weather').warning('Scene warm-up failed; retrying live: %s',error)
                self.reset()
                return False
        if self.job is None:
            self.key = target
            # Preserve immutable view/weather objects; don't copy user caches.
            snapshot = (*args[:10], replace(args[10]), *args[11:])
            self.job = asyncio.create_task(asyncio.to_thread(
                _build, render, snapshot, transition.scene, target, transition.direction, conditions))
        if self.start is None or transition.direction != self.sign:
            self.base = transition.last
            self.start, self.sign = now, transition.direction
        # Continuous camera lead-in. Use a single source exposure, not a
        # sequence of rescaled copies. No wraparound or duplicated borders.
        amount = 1 + 21*(1-exp(-max(0.,now-self.start)*4.2))
        scale = 1-amount/400
        x = amount*(.91 if self.sign>0 else .09)
        transition.last = self.base.transform(self.base.size, Image.Transform.AFFINE,
            (scale,0,x,0,scale,amount*.27), Image.Resampling.BILINEAR)
        return True

    async def close(self):
        self.reset()
        if self.job is not None:
            await asyncio.gather(self.job, return_exceptions=True)
            self.job = None
