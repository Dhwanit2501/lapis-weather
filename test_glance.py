import asyncio
import math
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import glance


REST = (0., 0., 1.)
GYRO = (.07, -2.65, 1.47)  # typical offset at rest, not perfectly zero


def tilt(degrees):
    radians = math.radians(degrees)
    return math.sin(radians), 0., math.cos(radians)


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.motion = glance._Motion()
        self.ns = 0
        self.events = []

    def send(self, n, accel=REST, gyro=GYRO, ms=40):
        for _ in range(n):
            self.ns += ms * 1_000_000
            event = self.motion.feed(self.ns, accel, gyro)
            if event is not None:
                self.events.append(event)

    def test_calibrate_only_when_still(self):
        self.send(32, (0.,0.,0.))
        self.send(32, gyro=(0.,15.,0.))
        for i in range(40):
            self.send(1, tilt(3*(-1)**i))
        self.send(10, tilt(-14))
        self.assertEqual(self.events, [])
        self.send(20, tilt(-14))
        for i in range(80):
            self.send(1, tilt(-14 + .25*(-1)**i))
        self.assertEqual(self.events, [(False, (0.,0.))])
        self.send(10, REST)
        self.assertGreater(self.events[-1][1][0], 0.)

    def test_bumps_sliding_vibration_and_desk_adjustment(self):
        self.send(20)
        for z in (1.5, .7, 1.04, .99, 1.):
            self.send(1, (0,0,z))
        self.send(8)
        self.send(4, tilt(35))
        self.send(20)
        for x in (.32, -.32, .05, 0.):
            self.send(15, (x,0,1))
        for i in range(60):
            self.send(1, (0,0,1 + .18*(-1)**i))
        for i in range(40):
            self.send(2, (0,0,1 + .25*(-1)**i))
        self.send(25, tilt(2))
        self.send(25, tilt(4))  # two small changes in resting angle
        self.assertEqual(self.events, [(False, (0.,0.))])

    def test_tilt_filter_hysteresis_and_set_down(self):
        self.send(20)
        self.send(6, tilt(40))
        self.assertTrue(self.events[-1][0])
        self.assertTrue(0. < self.events[-1][1][0] < 22.)
        self.send(45, tilt(40))
        self.assertEqual(self.events[-1], (True, (22.,0.)))
        self.send(45, tilt(-40))
        self.assertEqual(self.events[-1], (True, (-22.,0.)))
        self.send(60, (.03, .4, .916))  # pitch, horizontal inside deadzone
        self.assertEqual(self.events[-1], (True, (0.,-14.)))
        self.send(45, tilt(4))  # below entry, above exit
        self.send(20)
        self.send(1, (0,0,1.4))  # landing bounce restarts settling
        self.send(20)
        self.assertTrue(all(active and abs(shift[0]) <= 22 and abs(shift[1]) <= 14 for active, shift in self.events[1:]))
        self.send(20)
        self.assertEqual(self.events[-1], (False, (0.,0.)))

    def test_small_tilt_and_fast_turn(self):
        self.send(20)
        self.send(4, tilt(4))
        self.assertFalse(self.motion.active)
        self.send(2, tilt(6), gyro=(0.,22.,0.))
        self.assertTrue(self.motion.active)
        self.assertGreater(self.motion.shift,1.)
        self.send(5, tilt(12))
        self.assertGreater(self.motion.shift,9.)
        self.send(12, tilt(-12))
        self.assertAlmostEqual(self.motion.shift,-10.55,delta=.2)
        self.send(15, tilt(22))
        self.assertGreater(self.motion.shift,20.)
        self.send(40)
        self.assertEqual(self.events[-1], (False, (0.,0.)))

    def test_pitch_relative_to_stand_and_diagonal(self):
        def pitch(angle):
            y,_,z=tilt(angle)
            return 0.,y,z
        self.send(22,pitch(35))
        self.send(20,pitch(47))
        self.assertEqual(self.events[-1],(True,(0.,-7.)))
        self.send(20,pitch(23))
        self.assertEqual(self.events[-1],(True,(0.,7.)))
        self.send(24,(.25,.25,math.sqrt(.875)))
        active,(x,y)=self.events[-1]
        self.assertTrue(active and x>10 and y>10)
        self.send(45,pitch(35))
        self.assertEqual(self.events[-1],(False,(0.,0.)))

    def test_slow_lean_is_not_learned_as_rest(self):
        self.send(20)
        self.send(50, tilt(6))
        self.assertTrue(self.motion.active)
        self.assertAlmostEqual(self.motion.shift,4.35,delta=.1)

    def test_level_pickup_needs_acceleration_and_braking(self):
        self.send(20)
        self.send(5, (0,0,1.16))
        self.send(3)
        self.assertEqual(self.events, [(False, (0.,0.))])
        self.send(5, (0,0,.84))
        self.send(15)
        self.assertEqual(self.events[-1], (True, (0.,0.)))
        for i in range(60):  # moving, nearly level hand
            self.send(1, tilt(2*(-1)**i))
        self.assertTrue(self.events[-1][0])
        self.send(45)
        self.assertEqual(self.events[-1], (False, (0.,0.)))

    def test_shared_high_rate_and_gaps_do_not_shortcut_dwell(self):
        self.send(80, ms=10)
        self.send(15, tilt(24), ms=10)
        self.send(1, tilt(24), ms=1000)
        self.send(16, tilt(24), ms=10)
        for _ in range(100):
            self.assertIsNone(self.motion.feed(self.ns-1, tilt(30), GYRO))
        self.assertEqual(self.events, [(False, (0.,0.))])
        self.send(10, tilt(24), ms=10)
        self.assertTrue(self.events[-1][0])


class StreamTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.bus = MagicMock(introspect=AsyncMock())
        self.imu = self.bus.get_proxy_object.return_value.get_interface.return_value
        self.imu.get_mount_matrix = AsyncMock(return_value='0, 1, 0; 1, 0, 0; 0, 0, -1')
        self.imu.call_claim_sensor = AsyncMock(return_value=37)
        self.imu.call_release_sensor = AsyncMock()
        self.events = []

    def callback(self, active, shift):
        self.events.append((active, shift))

    def check_cleanup(self):
        self.imu.off_samples.assert_called_once_with(self.imu.on_samples.call_args.args[0])
        self.imu.call_release_sensor.assert_awaited_once_with(37)
        self.bus.disconnect.assert_not_called()

    async def test_batch_and_cancel(self):
        lifted = asyncio.Event()

        def callback(active, shift):
            self.callback(active, shift)
            if active:
                lifted.set()

        def samples(receive):
            # Before the token arrives. Chip Y -> device X; chip -Z -> device Z.
            receive([(i*40_000_000, (y,x,-z), GYRO, ())
                     for i,(x,y,z) in enumerate([REST]*20+[tilt(24)]*10)])

        self.imu.on_samples.side_effect = samples
        task = asyncio.create_task(glance.run(self.bus, callback))
        await asyncio.wait_for(lifted.wait(), 1.)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.events[0], (False, (0.,0.)))
        self.assertGreater(self.events[-1][1][0], 0.)
        self.imu.call_claim_sensor.assert_awaited_once_with(40)
        self.check_cleanup()

    async def test_cancel_during_claim(self):
        pending = asyncio.Event()
        reply = asyncio.Future()

        async def claim(interval):
            pending.set()
            return await reply

        self.imu.call_claim_sensor.side_effect = claim
        task = asyncio.create_task(glance.run(self.bus, self.callback))
        await asyncio.wait_for(pending.wait(), 1.)
        task.cancel()
        await asyncio.sleep(0)
        reply.set_result(37)
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.events, [])
        self.check_cleanup()

    async def test_no_ready_if_claim_denied_or_stream_lost(self):
        self.imu.call_claim_sensor.side_effect = OSError('claim denied')
        with self.assertLogs('bay-weather', 'WARNING'):
            await glance.run(self.bus, self.callback)
        self.imu.off_samples.assert_called_once()
        self.imu.call_release_sensor.assert_not_awaited()
        self.imu.reset_mock()
        self.imu.call_claim_sensor.side_effect = None
        with patch.object(glance, '_TIMEOUT', .05), self.assertLogs('bay-weather', 'WARNING'):
            await glance.run(self.bus, self.callback)
        self.assertEqual(self.events, [])
        self.check_cleanup()


if __name__ == '__main__':
    unittest.main()
