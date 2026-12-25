"""Offline reference fixtures for the Pacific almanac and the artwork hook."""
from datetime import date, datetime, timezone
from unittest import TestCase, main
from unittest.mock import patch

from PIL import Image

import celestial as c
import planetarium
import sky_time
from california import LOCATIONS, SF


def local(stamp):
    return datetime.fromisoformat(stamp).replace(tzinfo=SF)


class PlanetariumTests(TestCase):
    def test_jpl_horizons(self):
        # JPL Horizons DE441 / observer, quantities=4,9 (airless), sea level,
        # 37.7749 N, 122.4194 W at 2026-12-23 06:00 UTC.
        expected = {
            'Mercury': (293.333, -63.945), 'Venus': (34.075, -61.746),
            'Mars': (73.942, -2.341), 'Jupiter': (79.331, 8.158),
            'Saturn': (244.352, 30.479), 'Uranus': (176.293, 72.732),
            'Neptune': (248.050, 24.844),
        }
        minute = int(local('2026-12-22 22:00').timestamp()/60)
        planets = c.planets(minute)
        self.assertEqual([p.name for p in planets], list(expected))
        for p in planets:
            az, alt = expected[p.name]
            self.assertAlmostEqual(p.position.az, az, delta=.12)
            self.assertAlmostEqual(p.position.alt, alt, delta=.12)
            self.assertFalse(p.visible(0))
        self.assertEqual([p.name for p in planets if p.visible(-18)], ['Jupiter', 'Saturn'])
        self.assertNotEqual(planets, c.planets(minute, 11))

    def test_usno(self):
        # USNO /api/rstt/oneday using station coordinates, tz=-8, dst=true.
        # Noon illumination and rounded times, including 23- and 25-hour days.
        for day, station, rise, setting, lit in (
            ('2026-03-08', 0, None, '09:49', .74),
            ('2026-11-01', 0, '23:44', '13:18', .50),
            ('2026-07-01', 11, '21:59', '07:00', .97),
            ('2026-12-21', 10, '14:17', '04:43', .93),
            ('2026-08-12', 0, '06:14', '20:17', 0),
        ):
            events = c.moon_times(date.fromisoformat(day), station)
            for event, expected in zip(events, (rise, setting)):
                if expected is None:
                    self.assertIsNone(event)
                else:
                    self.assertLess(abs((event-local(day+' '+expected)).total_seconds()), 90)
            noon = local(day+' 12:00').timestamp()/60
            self.assertAlmostEqual(c.ephemeris(noon, station).lit, lit, delta=.01)
        self.assertIsNone(c.moon_times(date(2026, 1, 25)).set)

    def test_meteor_calendar(self):
        # IMO 2027 calendar: Quadrantids Jan 4 03:25 UT, Lyrids Apr 23 01:40 UT.
        peaks = c.meteor_calendar(date(2026, 12, 31))
        self.assertEqual(len({e.name for e in peaks}), 9)
        for event, ref in zip(peaks, ('2027-01-04 03:25', '2027-04-23 01:40')):
            utc = datetime.fromisoformat(ref).replace(tzinfo=timezone.utc)
            self.assertLess(abs((event.peak-utc).total_seconds()), 1800)
        self.assertEqual(peaks[0].peak.date(), date(2027, 1, 3))
        self.assertEqual(peaks[0].zhr, 80)
        self.assertEqual(c.meteor_calendar(date(2026, 8, 12))[0].name, 'Perseids')
        leap = c.meteor_calendar(date(2024, 2, 29))
        self.assertEqual(leap[0].name, 'Lyrids')
        self.assertEqual(leap[-1].peak.year, 2025)
        self.assertTrue(all(a.peak < b.peak for a, b in zip(leap, leap[1:])))

    def test_galactic_center(self):
        # At upper transit Sgr A* is due south, ~90 - 37.77 - 29 degrees high.
        start = local('2026-08-12 21:00').timestamp()/60
        transit = max((c.milky_way(start+i) for i in range(120)), key=lambda p: p.alt)
        self.assertAlmostEqual(transit.az, 180, delta=.2)
        self.assertAlmostEqual(transit.alt, 23.22, delta=.1)
        self.assertIsNone(c.core_window(date(2026, 12, 21)))
        for day in (date(2026, 3, 7), date(2026, 6, 21), date(2026, 8, 12)):
            window = c.core_window(day)
            self.assertLess(window.start, window.end)
            for stamp, sign in ((window.start, 1), (window.end, -1)):
                for step in (-1, 1):
                    m = stamp.timestamp()/60 + sign*step
                    inside = c.milky_way(m).alt >= 10 and c.ephemeris(m).sun.alt < -18
                    self.assertEqual(inside, step > 0)

    def test_artwork_hook(self):
        # Venus, low in the west. No labels or added graphic in daylight.
        minute = int(local('2025-02-01 20:00').timestamp()/60)
        venus = c.planets(minute)[1]
        x, y = c.project(3, venus.position)
        im = Image.new('L', (400, 240))
        sky_time._stars(im, 3, minute, 0, 5)
        self.assertIsNone(im.getbbox())
        sky_time._stars(im, 3, minute, 0, -18)
        self.assertEqual(im.getpixel((x,y)), 255)
        self.assertGreater(im.getpixel((x+2,y)), 165)

    def test_panel(self):
        when = local('2026-07-28 12:35')
        for station in LOCATIONS:
            im = planetarium.render(when, station)
            self.assertEqual((im.mode, im.size), ('L', (400, 240)))
            self.assertIsNone(im.crop((0,185,400,240)).getbbox())
        self.assertEqual(im.tobytes(), planetarium.render(when.astimezone(timezone.utc), station).tobytes())
        # Both banks must fit even with a long station and shower name.
        with patch.object(planetarium, 'label', wraps=planetarium.label) as label:
            planetarium.render(when, 20)
            for call in label.call_args_list:
                draw, (x, y), text, size, weight, anchor = call.args
                left, top, right, bottom = draw.textbbox((x, y), text, font=planetarium.font(size, weight), anchor=anchor)
                self.assertTrue(0 <= left < right <= 400 and 0 <= top < bottom <= 185)
                if y > 35:
                    self.assertFalse(left < 198 < right, text)


if __name__ == '__main__':
    main()
