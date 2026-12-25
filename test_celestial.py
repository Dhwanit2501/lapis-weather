"""Offline regression checks: python3 -m unittest test_celestial."""
from datetime import datetime, timezone
import unittest

import celestial as c
from california import SF
from sky_time import _plate, moon_fraction, phase, sky


def local(stamp):
    return datetime.fromisoformat(stamp).replace(tzinfo=SF)


def minute(stamp):
    return int(local(stamp).timestamp()//60)


def sample(stamp, station=0):
    return c.ephemeris(minute(stamp), station)


def render(when, **kwargs):
    return sky(0,(199,46),when,None,None,phase(when),False,2,**kwargs)


class CelestialTests(unittest.TestCase):
    def test_rise_set(self):
        # USNO /api/rstt/oneday, 37.7749,-122.4194, UTC-8: set 04:49,
        # rise 14:30; 93% illuminated at local noon. Flat horizon.
        self.assertTrue(sample('2026-12-21 04:47').moon_up)
        self.assertFalse(sample('2026-12-21 04:51').moon_up)
        self.assertFalse(sample('2026-12-21 14:28').moon_up)
        self.assertTrue(sample('2026-12-21 14:32').moon_up)
        self.assertAlmostEqual(sample('2026-12-21 12:00').lit,.93,delta=.01)
        before = render(local('2026-12-21 04:47'))
        after = render(local('2026-12-21 04:51'))
        self.assertGreater(before.histogram()[255]-after.histogram()[255],450)

    def test_local_eclipses(self):
        # NASA eclipse catalog dates. April 8 was partial, NOT total in SF.
        solar = sample('2024-04-08 11:13').solar
        self.assertAlmostEqual(solar.magnitude,.45,delta=.02)
        self.assertIsNone(sample('2024-04-08 10:10').solar)
        self.assertIsNone(sample('2024-04-08 12:20').solar)
        self.assertIsNone(sample('2026-08-12 10:46').solar)  # Iceland/Spain
        self.assertGreater(sample('2026-03-03 03:34').lunar.magnitude,1)
        self.assertAlmostEqual(sample('2026-08-27 21:12').lunar.magnitude,.93,delta=.03)
        self.assertIsNone(sample('2025-09-07 11:11').lunar)  # below SF horizon
        self.assertIsNone(sample('2026-12-23 17:28').lunar)

    def test_station_and_instant(self):
        when = local('2026-11-01 01:15')
        self.assertNotEqual(moon_fraction(when),moon_fraction(when.replace(fold=1)))
        self.assertEqual(moon_fraction(when),moon_fraction(when.astimezone(timezone.utc)))
        self.assertEqual(len({render(when,station=s).tobytes() for s in (0,10,11)}),3)

    def test_figures(self):
        t = minute('2026-12-21 22:45')
        def visible(at):
            return {hip:p for hip,p,_ in c.stars(at)}
        now = visible(t)
        self.assertAlmostEqual(now[11767].alt,37.8,delta=1)  # Polaris
        for hip in (26727,26311,25930):  # Orion's belt
            self.assertIn(hip,now)
            self.assertNotIn(hip,visible(t+720))
        self.assertNotEqual(c.project(15,now[26311]),c.project(15,visible(t+60)[26311]))

    def test_showers(self):
        self.assertEqual(sample('2026-08-12 03:40').shower[0],'Perseids')
        self.assertEqual(sample('2026-12-14 02:45').shower[0],'Geminids')
        self.assertIsNone(sample('2026-08-12 12:00').shower)
        self.assertIsNone(sample('2026-02-12 03:40').shower)

    def test_plate_cache_and_demo(self):
        when = local('2026-12-21 05:15')
        frame = render(when)
        expected = frame.tobytes()
        frame.paste(255,(0,0,400,240))
        hits = _plate.cache_info().hits
        self.assertEqual(render(when.replace(second=59)).tobytes(),expected)
        self.assertGreater(_plate.cache_info().hits,hits)
        self.assertNotEqual(render(when,demo=True).tobytes(),expected)
        self.assertEqual(render(when,demo=True).getpixel((199,46)),255)


if __name__ == '__main__':
    unittest.main()
