"""Offline orbit, local sky visibility and artwork regressions."""
from datetime import datetime, timedelta, timezone
import json
import subprocess
from unittest import TestCase, main
from unittest.mock import patch

from PIL import Image, ImageChops

from california import SF
import celestial as c
from living_bay import CELESTIAL
import sky_events as events
import sky_time


# Synthetic GP fixture: regression checks do not depend on a live orbit.
ROW = dict(NORAD_CAT_ID=25544, EPOCH='2026-08-12T00:00:00.000000', MEAN_MOTION=15.49,
           ECCENTRICITY=.0005, INCLINATION=51.64, RA_OF_ASC_NODE=132,
           ARG_OF_PERICENTER=47, MEAN_ANOMALY=91, MEAN_MOTION_DOT=.00012)
EPOCH = datetime(2026, 8, 12, tzinfo=timezone.utc)
PASS = EPOCH + timedelta(hours=4, minutes=34)


def local(stamp):
    return datetime.fromisoformat(stamp).replace(tzinfo=SF)


def plates(stamp, index=0, kind='moon', t=1):
    when = local(stamp)
    before = sky_time.sky(index, CELESTIAL[index], when, None, None,
                          sky_time.phase(when), False, t)
    after = before.copy()
    events.draw(after, index, when, t, kind != 'sun', kind, 0, None)
    return before, after


class OrbitTests(TestCase):
    def test_validation(self):
        orbit = events.parse([ROW], PASS)
        self.assertEqual(orbit.epoch, EPOCH)
        with self.assertRaises(AttributeError):
            orbit.motion = 16
        for invalid in ([], {}, [None], [ROW, ROW], [dict(ROW, NORAD_CAT_ID=123)],
                        [dict(ROW, ECCENTRICITY='nan')], [dict(ROW, MEAN_MOTION=100)],
                        [dict(ROW, EPOCH='bad')], [dict(ROW, MEAN_ANOMALY=None)]):
            with self.assertRaises(ValueError):
                events.parse(invalid, PASS)
        for dt in (timedelta(days=1), timedelta(hours=-3)):
            with self.assertRaises(ValueError):
                events.parse([ROW], EPOCH+dt)
            self.assertIsNone(events.iss(EPOCH+dt, 0, orbit))

    def test_bounded_fetch_and_group_fallback(self):
        # Use an epoch relative to the test clock only for worker validation.
        row = dict(ROW, EPOCH=datetime.now(timezone.utc).isoformat())
        old = dict(row, EPOCH='1999-01-01T00:00:00')
        other = dict(row, NORAD_CAT_ID=48274)
        def response(rows):
            return subprocess.CompletedProcess([], 0, json.dumps(rows).encode())
        with patch.object(subprocess, 'run', return_value=response([row])) as run:
            self.assertEqual(events.fetch().motion, 15.49)
            self.assertEqual(run.call_count, 1)
            args, kwargs = run.call_args
            self.assertEqual(args[0][-1], events._URL)
            self.assertIn('--max-filesize', args[0])
            self.assertLess(kwargs['timeout'], 15)
        with patch.object(subprocess, 'run', side_effect=[response([old]), response([other,row])]) as run:
            self.assertEqual(events.fetch().node, 132)
            self.assertEqual(run.call_args.args[0][-1], events._STATIONS)
        for group in ([other], [other, old], [other,dict(row, INCLINATION=90)], [row,row]):
            with patch.object(subprocess, 'run', side_effect=[OSError(), response(group)]):
                with self.assertRaises(ValueError):
                    events.fetch()

    def test_station_light_and_shadow(self):
        orbit = events.parse([ROW], PASS)
        pos = events.iss(PASS, 0, orbit)
        self.assertAlmostEqual(pos.az, 337.85, delta=.2)
        self.assertAlmostEqual(pos.alt, 30.21, delta=.2)
        self.assertEqual(pos, events.iss(PASS.astimezone(SF), 0, orbit))
        self.assertNotEqual(pos, events.iss(PASS, 11, orbit))
        # Below elevation cutoff; in Earth's shadow at 41°; daylight at 35°.
        for hour, minute in ((4,31), (4,36), (21,18)):
            self.assertIsNone(events.iss(EPOCH.replace(hour=hour, minute=minute), 0, orbit))
        self.assertIsNone(events.iss(PASS, 0, None))

    def test_projected_at_wall_seconds_no_render_io(self):
        orbit = events.parse([ROW], PASS)
        def frame(when, orbit, t=2):
            sky = Image.new('L', (400,240))
            events.draw(sky, 3, when, t, True, 'moon', 0, orbit)
            return sky
        with patch.object(subprocess, 'run', side_effect=AssertionError('render I/O')):
            target = c.project(3, events.iss(PASS, 0, orbit))
            im = frame(PASS, orbit)
            self.assertEqual(im.getpixel(target), 255)
            self.assertFalse(frame(PASS, None).getpixel(target))
            self.assertEqual(im.tobytes(), frame(PASS, orbit, t=88).tobytes())
            self.assertFalse(frame(PASS+timedelta(seconds=10), orbit).getpixel(target))


class SkyTests(TestCase):
    def test_great_conjunction(self):
        stamp = '2020-12-21 17:50'
        m = int(local(stamp).timestamp()//60)
        angle, a, b = events.conjunctions(m)[0]
        self.assertEqual((a,b), ('Jupiter','Saturn'))
        self.assertAlmostEqual(angle, .1, delta=.02)
        self.assertFalse(events.conjunctions(m-360))  # daylight
        before, after = plates(stamp, 3)
        x,y = c.project(3, c.planets(m)[3].position)
        self.assertEqual(before.getpixel((x,y)), 255)
        self.assertGreater(after.getpixel((x,y+3)), before.getpixel((x,y+3)))
        self.assertEqual(after.histogram()[255], before.histogram()[255])

    def test_milky_way(self):
        stamp = '2026-08-12 22:00'
        before, after = plates(stamp, 15)
        diff = ImageChops.subtract(after, before)
        x,y = c.project(15, c.milky_way(local(stamp).timestamp()/60))
        self.assertTrue(diff.crop((x-12,y-12,x+12,y+12)).getbbox())
        self.assertLessEqual(diff.getbbox()[3], 100)
        self.assertEqual(after.tobytes(), plates(stamp, 15)[1].tobytes())
        a,b = plates(stamp, 15, 'partly')
        self.assertLess(sum(ImageChops.subtract(b,a).tobytes()), sum(diff.tobytes()))
        for kind in ('storm','fog','rain','snow','cloud'):
            a,b = plates(stamp, 15, kind)
            self.assertEqual(a.tobytes(), b.tobytes())
        # High core but near-full Moon, and core below the horizon.
        for stamp in ('2026-07-29 23:00','2026-12-14 03:00'):
            self.assertIsNone(events._band(15, int(local(stamp).timestamp()//60), 0, False))

    def test_only_the_existing_meteor_gets_a_wake(self):
        stamp = '2026-12-14 03:00'
        m = int(local(stamp).timestamp()//60)
        self.assertEqual(c.ephemeris(m).shower[0], 'Geminids')
        path = Image.new('L',(400,240))
        sky_time._shower(path, 0, .5, c.ephemeris(m))
        before, after = plates(stamp)
        self.assertTrue(ImageChops.multiply(ImageChops.subtract(after,before),path).getbbox())
        before, after = plates(stamp, t=2)
        self.assertEqual(after.tobytes(), before.tobytes())
        before, after = plates('2026-12-10 03:00')
        self.assertEqual(after.tobytes(), before.tobytes())

    def test_perigee_and_local_eclipses(self):
        before, after = plates('2026-12-23 20:00')
        self.assertGreater(after.histogram()[255], before.histogram()[255])
        self.assertLess(after.histogram()[255]-before.histogram()[255], 145)
        before, after = plates('2026-03-03 03:34')  # total lunar eclipse
        self.assertTrue(ImageChops.subtract(before,after).getbbox())
        self.assertEqual(before.crop((208,53,228,68)).tobytes(), after.crop((208,53,228,68)).tobytes())
        before, after = plates('2024-04-08 11:13', kind='sun')  # partial in SF
        self.assertLess(after.getpixel((10,0)), before.getpixel((10,0)))
        for tone in (9,255):
            self.assertEqual(after.histogram()[tone], before.histogram()[tone])
        before, after = plates('2026-08-12 10:46', kind='sun')  # elsewhere
        self.assertEqual(before.tobytes(), after.tobytes())


if __name__ == '__main__':
    main()
