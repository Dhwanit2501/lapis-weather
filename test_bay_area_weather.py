import asyncio
import socket
import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import bay_area_weather as app


class PostcardTests(unittest.TestCase):
    def test_each_scene_renders_and_rotation_repeats(self):
        for illustrations, style, expected in ((False, 'living', 20), (True, 'living', 7), (False, 'photos', 7)):
            frames = set()
            count = app.scene_count(illustrations, style)
            self.assertEqual(count, expected)
            for i in range(count):
                day = app.EPOCH + timedelta(days=i)
                self.assertEqual(app.daily_index(day, count), i)
                frame = app.render(day, i, None, illustrations, style=style)
                self.assertEqual(len(frame.tobytes()), 12000)
                self.assertEqual(frame.size, app.SIZE)
                self.assertEqual(frame.mode, '1')
                frames.add(frame.crop((0, 0, 400, 215)).tobytes())
            self.assertEqual(len(frames), count)
            self.assertEqual(app.daily_index(app.EPOCH + timedelta(days=count), count), 0)
            self.assertEqual(app.daily_index(app.EPOCH - timedelta(days=1), count), count - 1)

    def test_photos_differ_from_illustrations(self):
        for i, (name, _) in enumerate(app.ORIGINAL_SCENES):
            with self.subTest(scene=name):
                photo = app.photo_scene(i)
                self.assertEqual(photo.size, app.SIZE)
                self.assertEqual(photo.getextrema(), (0, 255))
                self.assertNotEqual(photo.tobytes(), app.draw_scene(i).tobytes())

    def test_desktop_overlays_and_clean_wallpaper(self):
        now = datetime(2026, 12, 21, 21, 59, tzinfo=app.SF)
        weather = app.Weather(44, 0, False, now, {now.date(): (56, 41)})
        frames = [app.render(now.date(), 0, weather, minute=now.time(), mode=mode).tobytes()
                  for mode in app.MODES]
        self.assertEqual(len(set(frames)), 3)
        self.assertEqual(frames[2], app.render(now.date(), 0, weather, minute=now.time(), mode='photo').tobytes())
        original = app.render(now.date(), 0, weather, mode='photo', style='photos')
        self.assertNotEqual(frames[2], original.tobytes())
        self.assertEqual(original.tobytes(), app.render(now.date(), 0, None, mode='photo', style='photos').tobytes())
        later = app.render(now.date(), 0, weather, minute=(now + timedelta(minutes=1)).time())
        self.assertNotEqual(later.tobytes(), frames[0])

    def test_animation_and_lightning(self):
        from weather_effects import strike_at
        now = datetime(2026, 12, 21, 21, 59, tzinfo=app.SF)
        def frame(demo, phase):
            return app.render(now.date(), 0, None, minute=now.time(), demo=demo, phase=phase).tobytes()
        for demo in range(8):
            self.assertNotEqual(frame(demo, 0), frame(demo, .9))
            self.assertEqual(frame(demo, .9), frame(demo, .9))
        self.assertNotEqual(frame(0, 0), frame(1, 0))
        self.assertIsNone(strike_at(1.35))
        self.assertIsNotNone(strike_at(1.65))
        self.assertIsNone(strike_at(2.3))
        from weather_effects import STRIKES
        for start, x in STRIKES:
            red, green, blue = app.led_pixels('storm', start + .05)[round(x*7)]
            self.assertGreater(red, 200)
            self.assertTrue(red > green > 115 and blue < 25)
        self.assertLess(max(p[0] for p in app.led_pixels('storm', 2.3)), 55)
        self.assertNotEqual(app.led_pixels('rain', 1.65), app.led_pixels('storm', 1.65))

    def test_new_landscapes_have_motion(self):
        now = datetime(2026, 12, 21, 22, 5, tzinfo=app.SF)
        for index in range(7, len(app.SCENES)):
            with self.subTest(scene=app.SCENES[index][0]):
                for daylight in (True, False):
                    weather = app.Weather(49, 0, daylight, now, {})
                    def sample(t):
                        return app.render(now.date(), index, weather, minute=now.time(),
                                          phase=t, mode='photo', seasonal=False).crop((0,0,400,215)).tobytes()
                    first = sample(.5)
                    self.assertNotEqual(first, sample(2.75))
                    self.assertEqual(first, sample(.5))

    def test_all_living_seasons_and_native_bounds(self):
        now = datetime(2026, 12, 21, 22, 5, tzinfo=app.SF)
        for scene in range(len(app.SCENES)):
            variants = set()
            for demo in range(8):
                result = app.render(now.date(), scene, None, minute=now.time(), demo=demo, phase=1.69)
                self.assertEqual((result.size, result.mode), ((400, 240), '1'))
                mid = result.crop((0, 82, 400, 178))
                self.assertEqual(mid.getextrema(), (0, 255))
                variants.add(result.crop((135, 13, 262, 177)).tobytes())
            self.assertEqual(len(variants), 8, app.SCENES[scene][0])

    def test_weather_and_led_patterns(self):
        codes = {0: 'sun', 2: 'partly', 3: 'cloud', 45: 'fog', 53: 'rain', 61: 'rain',
                 80: 'rain', 73: 'snow', 95: 'storm', 99: 'storm', 222: 'unknown'}
        for code, expected in codes.items():
            self.assertEqual(app.conditions(code, True)[1], expected)
            for step in range(100):
                pixels = app.led_pixels(expected, step / 10)
                self.assertEqual(len(pixels), 8)
                self.assertTrue(all(len(p) == 3 and all(0 <= c <= 255 for c in p) for p in pixels))
        self.assertEqual(app.conditions(0, False)[1], 'moon')
        self.assertNotEqual(app.led_pixels('rain', 0.5), app.led_pixels('rain', 1.0))
        self.assertNotEqual(app.led_pixels('storm', 0.5), app.led_pixels('storm', 1.0))
        now = datetime(2026, 12, 21, 21, 0, tzinfo=app.SF)
        weather = app.Weather(48, 0, False, now, {})
        self.assertIs(app.current_weather(weather, now), weather)
        self.assertIsNone(app.current_weather(weather, now + timedelta(hours=2)))


class DisplayTests(unittest.IsolatedAsyncioTestCase):
    async def test_frame_and_led_follow_visibility(self):
        loop = asyncio.get_running_loop()
        client, remote = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        server = remote.dup()
        manager = SimpleNamespace(
            call_get_capabilities=AsyncMock(return_value=(1, 400, 240, 50, 'MONO_1BPP_MSB_FIRST', 40)),
            call_create_window=AsyncMock(return_value='/test'),
            call_get_input_capabilities=AsyncMock(return_value=3),
        )
        led = SimpleNamespace(**{
            'call_' + name: AsyncMock(return_value=123)
            for name in ('acquire', 'set_brightness', 'renew', 'release', 'set_pixels')
        })

        async def control(kind, flags=0, vis=31, seq=0, token=77):
            await loop.sock_sendall(server, app.HEADER.pack(b'LPFW', 1, kind, app.HEADER.size,
                                                            flags, 11, 21, vis, seq, token, 0, 0, 0))

        async def receive_frame():
            packet = await asyncio.wait_for(loop.sock_recv(server, 12057), 2)
            header = app.HEADER.unpack_from(packet)
            self.assertEqual(header[2], app.CLIENT_FRAME)
            return header, packet[app.HEADER.size:]

        calibrated, released = asyncio.Event(), asyncio.Event()

        async def sensor(bus, callback):
            try:
                callback(False, (0.,0.))
                calibrated.set()
                await asyncio.Future()
            finally:
                released.set()

        with client, remote, server, patch.object(app, 'get_interface', side_effect=[manager, led]), \
                patch('glance.run', side_effect=sensor):
            client.setblocking(False)
            server.setblocking(False)
            state = app.State(app.Weather(48, 95, False, datetime.now(app.SF), {}))
            task = asyncio.create_task(app.window_loop(object(), client, remote, state, asyncio.Event()))
            try:
                await control(app.VISIBILITY, flags=257)
                await control(app.REQUEST, seq=1)
                header, first = await receive_frame()
                self.assertEqual(len(first), 12000)
                self.assertEqual(header[4:8], (1 | 4 | 8, 11, 21, 31))
                led.call_acquire.assert_not_awaited()
                await asyncio.wait_for(calibrated.wait(), 1)
                await control(app.PRESENTED, seq=header[8])
                # A prepared frame must wait for a request. An input between
                # requests must discard the queued scene rather than lag a frame.
                with self.assertRaises(asyncio.TimeoutError):
                    await asyncio.wait_for(loop.sock_recv(server, 12057), .04)
                await control(app.INPUT, flags=2, seq=1)
                await control(app.REQUEST, seq=2)
                _, next_image = await receive_frame()
                self.assertNotEqual(first, next_image)
                await control(app.INPUT, flags=5, seq=2)
                await control(app.REQUEST, seq=3)
                _, minimal = await receive_frame()
                await control(app.INPUT, flags=5, seq=3)
                await control(app.REQUEST, seq=4)
                _, photo = await receive_frame()
                self.assertEqual(len({next_image, minimal, photo}), 3)
                led.call_acquire.assert_awaited_once_with(11, 21, 30_000)
                led.call_set_pixels.assert_awaited()
                await control(app.REQUEST, seq=5)
                header, _ = await receive_frame()
                self.assertEqual(header[8], 5)
                await control(app.INPUT, flags=9, seq=4)
                await control(app.REQUEST, seq=6)
                _, forecast = await receive_frame()
                self.assertEqual(forecast, app.weather_panels.forecast(None,datetime.now(app.SF),
                                                                      state.weather,'San Francisco').tobytes())
                await control(app.INPUT, flags=2, seq=5)
                await control(app.REQUEST, seq=7)
                _, settings = await receive_frame()
                self.assertEqual(settings,app.weather_panels.settings(None,state.options.values(),0).tobytes())
                with patch.object(app.Options,'save') as save:
                    await control(app.INPUT, flags=6, seq=6)
                    await control(app.INPUT, flags=2, seq=7)
                    await control(app.REQUEST, seq=8)
                    await receive_frame()
                    self.assertTrue(state.options.mountain)
                    save.assert_called_once()
                await control(app.INPUT, flags=9, seq=8)
                await control(app.REQUEST, seq=9)
                _, closed = await receive_frame()
                self.assertNotIn(closed, (forecast,settings))
                for seq, code, page in ((10,9,'forecast'), (11,6,'golden'), (12,6,'trip'), (13,2,'edit_trip')):
                    await control(app.INPUT, flags=code, seq=seq)
                    await control(app.REQUEST, seq=seq)
                    _, data=await receive_frame()
                    self.assertEqual(len(data),12000,page)
                    self.assertFalse(any(data[215*50:]),page)
                await control(app.VISIBILITY, flags=512, vis=32, token=0)
                await asyncio.wait_for(released.wait(),1)
                await control(app.REQUEST, seq=6)  # stale request from the last selection
                with self.assertRaises(asyncio.TimeoutError):
                    await asyncio.wait_for(loop.sock_recv(server, 12057), .05)
                await control(app.CLOSING, flags=6, vis=0, token=0)
                await asyncio.wait_for(task, 2)
                led.call_release.assert_awaited_once_with(123)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)


if __name__ == '__main__':
    unittest.main()
