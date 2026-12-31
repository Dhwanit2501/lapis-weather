"""Lift-to-reveal and two-axis parallax for the Lapis IMU."""
import asyncio
from contextlib import suppress
import logging
import math


_SERVICE = 'ai.pamir.Lapis1'
_PATH = '/ai/pamir/Lapis1/Imu'
_INTERVAL_MS = 40  # ~26 Hz; other holders can make the stream faster.
_TIMEOUT = 3.
_MAX_SHIFT = 22.  # horizontal pixels either side of center
_MAX_PITCH = 14.  # vertical travel scaled for the shorter screen axis
_TILT_START = math.radians(5)
_TILT_REST = math.radians(3)
_SPRING = 33.  # radians/s; about 140 ms to travel 95% of a new target
_LOG = logging.getLogger('bay-weather')


def _settle(position, velocity, target, dt, limit):
    """Exact critically damped spring; no frame-rate dependent integration."""
    delta=position-target
    impulse=velocity+_SPRING*delta
    damp=math.exp(-_SPRING*dt)
    pos=target+(delta+dt*impulse)*damp
    if abs(pos)>=limit:
        return math.copysign(limit,pos),0.
    return pos,(velocity-_SPRING*impulse*dt)*damp


def _mount(value):
    # Empty is the daemon's documented "no mount attribute" value.
    rows = value.strip() or '1,0,0;0,1,0;0,0,1'
    matrix = [tuple(map(float, row.split(','))) for row in rows.split(';')]
    if len(matrix) != 3 or any(len(row) != 3 for row in matrix):
        raise ValueError('Invalid IMU mount matrix')
    return lambda vector: tuple(math.sumprod(row, vector) for row in matrix)


class _Motion:
    """Process ordered samples in device axes. Distances near 1 g approximate radians."""

    def __init__(self):
        self.last = self.desk = self.still = None
        self.active = False
        self.shift = self.pitch = 0.
        self.vx = self.vy = 0.
        self.sent = None
        self._reset_gesture()

    def _reset_gesture(self):
        self.tilt = self.up = self.brake = self.elapsed = 0.
        self.turning = 0.

    def _resting(self, now, accel, gyro):
        # Average a continuous still window, not the first frame or a moving hand.
        # The chip's stationary gyro bias can be several degrees per second.
        if not .92 < math.hypot(*accel) < 1.08 or math.hypot(*gyro) > 6:
            self.still = None
            return 0.
        if (self.still is None or math.dist(accel, self.mean) > .018 or
                math.dist(gyro, self.bias) > .7):
            self.still, self.mean, self.bias, self.count = now, accel, gyro, 1
        else:
            self.count += 1
            self.mean = tuple(a+(b-a)/self.count for a,b in zip(self.mean, accel))
            self.bias = tuple(a+(b-a)/self.count for a,b in zip(self.bias, gyro))
        return now - self.still

    def _lift(self, vertical, dt):
        # A flat pickup accelerates up and then brakes. Require appreciable
        # impulse in BOTH directions, not just an impact or a desk vibration.
        if abs(vertical) > .6 or self.elapsed > .85:
            self.up = self.brake = self.elapsed = 0.
            return False
        if vertical > .055:
            if self.brake:
                self.up = self.brake = self.elapsed = 0.
            self.up += min(.25, vertical)*dt
        elif self.up < .016 or self.elapsed < .10:
            self.up = self.elapsed = 0.
        elif vertical < -.055:
            self.brake += min(.25, -vertical)*dt
        if self.up:
            self.elapsed += dt
        return self.brake >= .014 and self.elapsed >= .20

    def feed(self, ns, accel, gyro):
        """Return a new (active, (x, y)) pair, or None if unchanged."""
        if self.last is not None and ns <= self.last:
            return None
        gap = (ns-self.last)*1e-9 if self.last is not None else 0.
        self.last = ns
        length = math.hypot(*accel)
        if gap > .25 or not .25 < length < 2 or not math.isfinite(math.hypot(*gyro)):
            self.still = None
            self.vx=self.vy=0.
            self._reset_gesture()
            return None
        # Sample times are estimates. Don't credit a long delay to a single pulse.
        dt = min(gap, .05)
        quiet = self._resting(ns*1e-9, accel, gyro)
        if self.desk is None:
            if quiet < .5:
                return None
            self.desk = self.mean

        gravity = math.hypot(*self.desk)
        vertical = math.sumprod(accel, self.desk)/gravity - gravity
        distance = math.dist(accel, self.desk)
        if not self.active:
            # A real turn can lead the gravity reading. Give it a short fast
            # path; a sideways slide or a single shock must not wake the UI.
            if math.dist(gyro,self.bias)>5:
                self.turning=.15
            else:
                self.turning=max(0.,self.turning-dt)
            tilted = (distance > _TILT_START and abs(length-gravity) < .065
                      and (vertical < -.0025 or self.turning > 0))
            self.tilt = self.tilt + dt if tilted else 0.
            if self.tilt >= (.065 if self.turning else .17) or self._lift(vertical, dt):
                self.active = True
                self.still = None
                self._reset_gesture()

        # Hysteresis: settle near the old desk, then accept small changes in
        # resting angle. A perfectly still level hand is indistinguishable from
        # a desk, so allow a longer pause after a level pickup.
        if distance < _TILT_REST and quiet >= (1.25 if self.active else .75):
            self.desk = self.mean
            self.active = False
            self._reset_gesture()
        if self.active:
            # Normalize out pickup acceleration. Near level, 1 degree of
            # sideways lean moves the foreground by about one native pixel.
            x = accel[0]/length - self.desk[0]/gravity
            target = math.copysign(min(_MAX_SHIFT, max(0., abs(x)-.032)*60.), x)
            self.shift,self.vx=_settle(self.shift,self.vx,target,dt,_MAX_SHIFT)
            # Measure pitch relative to the calibrated Y/Z plane, including
            # on an inclined stand. Device +Y points up; screen rows go down.
            _, y, z = accel
            _, y0, z0 = self.desk
            scale = math.hypot(y,z)*math.hypot(y0,z0)
            if scale > .2:
                lean = (y0*z-z0*y)/scale
                dy = math.copysign(min(_MAX_PITCH, max(0.,abs(lean)-.032)*40.),lean)
                self.pitch,self.vy=_settle(self.pitch,self.vy,dy,dt,_MAX_PITCH)
        else:
            self.shift = self.pitch = self.vx = self.vy = 0.
        state = self.active, (round(self.shift, 1),round(self.pitch, 1))
        if self.sent != state:
            self.sent = state
            return state
        return None


async def _release(imu, claim):
    # Cancellation can arrive after the daemon took the claim but before
    # dbus_fast delivered its token. Never cancel the in-flight method call.
    try:
        token = await claim
    except Exception:
        return  # no claim
    try:
        async with asyncio.timeout(_TIMEOUT):
            await imu.call_release_sensor(token)
    except Exception as exc:
        _LOG.warning('Failed to release IMU: %s', exc)


async def run(bus, callback):
    """Watch on the caller's system bus until cancelled or the IMU fails.

    The first synchronous callback(False, (0., 0.)) means still calibration succeeded.
    Thereafter report changes only. The owner resets UI readiness on exit.
    """
    motion = _Motion()
    batches = asyncio.Queue(maxsize=16)

    def receive(batch):
        if batch:
            if batches.full():
                batches.get_nowait()  # don't replay stale motion after a UI stall
            batches.put_nowait(batch)

    try:
        async with asyncio.timeout(_TIMEOUT):
            node = await bus.introspect(_SERVICE, _PATH)
            imu = bus.get_proxy_object(_SERVICE, _PATH, node).get_interface(_SERVICE+'.Imu')
            device = _mount(await imu.get_mount_matrix())
        claim = None
        imu.on_samples(receive)
        try:
            claim = asyncio.create_task(imu.call_claim_sensor(_INTERVAL_MS))
            async with asyncio.timeout(_TIMEOUT):
                await asyncio.shield(claim)
            while True:
                async with asyncio.timeout(_TIMEOUT):
                    batch = await batches.get()
                for ns, accel, gyro, _ in batch:
                    state = motion.feed(ns, device(accel), device(gyro))
                    if state is not None:
                        callback(*state)
        finally:
            try:
                imu.off_samples(receive)
            finally:
                # Bound UI teardown even if the daemon hangs. A late reply can
                # still be released by the shielded cleanup coroutine.
                if claim is not None:
                    with suppress(TimeoutError):
                        async with asyncio.timeout(1.):
                            await asyncio.shield(_release(imu, claim))
    except Exception as exc:
        _LOG.warning('Lift to reveal unavailable: %s', exc)
