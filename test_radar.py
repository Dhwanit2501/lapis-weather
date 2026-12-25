"""Offline checks for WMS playback and the native Bay Area radar map."""
from datetime import datetime, timedelta
from io import BytesIO
import pickle
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from PIL import Image, ImageDraw

from california import UTC
import radar


NOW = datetime(2026, 12, 22, 8, 4, tzinfo=UTC)


def listing(*times):
    return f"""<WMS_Capabilities xmlns="http://www.opengis.net/wms"><Capability><Layer>
      <Layer><Name>kmux_sr_bvel</Name><Dimension name="time">2026-12-22T08:03:40Z</Dimension></Layer>
      <Layer><Name>kmux_sr_bref</Name><Dimension name="time">{','.join(times)}</Dimension></Layer>
    </Layer></Capability></WMS_Capabilities>""".encode()


def png(im):
    buf = BytesIO()
    im.save(buf, 'PNG')
    return buf.getvalue()


def loop():
    frames = []
    for i in range(2):
        im = Image.new('L', radar._MAP)
        x = 12 + i*36
        ImageDraw.Draw(im).rectangle((x,60,x+23,89), fill=4)
        frames.append(radar.Scan(NOW - timedelta(minutes=6-4*i), im))
    return radar.Radar(tuple(frames), NOW)


class RadarFeed(unittest.TestCase):
    def test_only_recent_timestamped_reflectivity(self):
        times = [f'2026-12-22T07:{i:02}:00.000Z' for i in range(0,60,4)]
        stamps = radar._times(listing(times[0], *reversed(times), times[0]))
        self.assertEqual(stamps, [datetime.fromisoformat(s) for s in times[-10:]])
        self.assertEqual(radar._times(listing('2026-12-22T04:00:00Z', times[0])),
                         [datetime.fromisoformat(times[0])])
        for bad in (listing(), listing('2026-12-22T07:00:00'), listing('bad')):
            with self.assertRaises(ValueError):
                radar._times(bad)

    def test_curl_partial_outage_and_reuse(self):
        radar._scan.cache_clear()
        self.addCleanup(radar._scan.cache_clear)
        xml = listing('2026-12-22T08:02:07.000Z', '2026-12-22T07:58:13Z')
        blank = png(Image.new('RGBA', radar._SOURCE))
        requests = []

        def curl(args, **kwargs):
            self.assertEqual(args[0], 'curl')
            self.assertTrue(kwargs['check'])
            self.assertGreater(kwargs['timeout'], 0)
            query = parse_qs(urlsplit(args[-1]).query)
            if query['request'] == ['GetCapabilities']:
                return SimpleNamespace(stdout=xml)
            self.assertEqual(query['layers'], ['kmux_sr_bref'])
            self.assertEqual(query['srs'], ['EPSG:4326'])
            self.assertEqual(query['transparent'], ['true'])
            stamp = query['time'][0]
            requests.append(stamp)
            if stamp.endswith('07:58:13Z') and len(requests) <= 2:
                raise subprocess.TimeoutExpired(args, 10)
            return SimpleNamespace(stdout=blank)

        with patch('radar.subprocess.run', side_effect=curl):
            with self.assertLogs('radar', 'WARNING'):
                partial = radar.fetch()
            self.assertEqual(len(partial.frames), 1)
            restored = radar.fetch()
        self.assertEqual(requests.count('2026-12-22T08:02:07Z'), 1)
        self.assertEqual([s.time.second for s in restored.frames], [13,7])
        self.assertFalse(restored.frames[0].echoes.getbbox())
        self.assertTrue(all(s.echoes.mode == 'L' for s in restored.frames))
        radar.panel(restored, NOW, 0)

    def test_color_ramp_and_transparency(self):
        # Representative NWS RGBA values, including transparent white and
        # background clutter. Red is dimmer than cyan but more intense.
        colors = [(255,255,255,0), (196,200,180,255), (67,94,159,255),
                  (14,214,20,255), (11,136,15,255), (255,0,0,255)]
        im = Image.new('RGBA', radar._SOURCE)
        for i, color in enumerate(colors):
            im.paste(color, (i*40,0,i*40+40,40))
        decoded = radar._decode(png(im))
        self.assertEqual(decoded.size, radar._MAP)
        self.assertEqual(decoded.mode, 'L')
        self.assertIsNone(decoded.palette)
        self.assertEqual(pickle.loads(pickle.dumps(decoded)).mode, 'L')
        self.assertEqual([decoded.getpixel((i*20+10,10)) for i in range(6)], [0,0,1,2,3,4])
        with self.assertRaises(ValueError):
            radar._decode(png(Image.new('RGBA', (8,8))))
        with self.assertRaises(OSError):
            radar._decode(b'<ServiceException/>')


class RadarPanel(unittest.TestCase):
    def test_native_reserved_space_and_offline(self):
        data = loop()
        offline = radar.panel(None, NOW, 0)
        expired = radar.panel(data, NOW+timedelta(hours=2), 0)
        self.assertEqual(offline.tobytes(), expired.tobytes())
        for im in (offline, radar.panel(data, NOW, 0)):
            self.assertEqual((im.mode, im.size), ('L', (400,240)))
            self.assertEqual(set(im.tobytes()), {0,255})
            self.assertIsNone(im.crop((0,185,400,240)).getbbox())

    def test_real_frames_local_date_and_latest_hold(self):
        data = loop()
        with patch('radar.label', wraps=radar.label) as label:
            first, last, hold, wrap = (radar.panel(data, NOW, t) for t in (0,.4,1.6,1.8))
        text = [call.args[2] for call in label.call_args_list]
        for value in ('11:58 PM', 'Dec 21  ·  PST', '12:02 AM', 'Dec 22  ·  PST'):
            self.assertIn(value, text)
        self.assertEqual(first.tobytes(), wrap.tobytes())
        self.assertEqual(last.tobytes(), hold.tobytes())
        self.assertEqual(first.getpixel((22,70)),255)
        self.assertEqual(last.getpixel((22,70)),0)
        self.assertEqual(last.getpixel((58,70)),255)
        first.paste(0,(0,0,400,240))
        self.assertEqual(radar.panel(data,NOW,0).tobytes(), wrap.tobytes())

    def test_persistent_patterns_increase_in_density(self):
        pattern = radar._thresholds().crop((0,0,16,16))
        counts = [sum(v < level for v in pattern.tobytes()) for level in range(5)]
        self.assertEqual(counts, [0,32,64,128,256])
        self.assertLess(radar._xy(-122.42,37.77)[0], radar._xy(-122.27,37.80)[0])
        self.assertLess(radar._xy(-122.42,37.77)[1], radar._xy(-121.89,37.34)[1])


if __name__ == '__main__':
    unittest.main()
