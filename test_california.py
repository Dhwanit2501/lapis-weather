import unittest
from datetime import datetime,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image

import bay_area_weather as app
import sky_time
from california import SF, Options, slot, parse_weather
from wallpaper_motion import Transition


class CaliforniaTests(unittest.TestCase):
    def test_solar_and_lunar(self):
        now=datetime(2026,12,21,12,tzinfo=SF)
        rise,setting=sky_time.solar(now)
        self.assertEqual((rise.hour,setting.hour),(7,16))
        self.assertEqual([sky_time.phase(now.replace(hour=h,minute=m),rise,setting)
                          for h,m in [(7,15),(10,0),(13,0),(16,20),(17,5),(22,0)]],
                         ['dawn','morning','afternoon','sunset','twilight','night'])
        # Total solar eclipse on 8 April 2024 was a new moon.
        f=sky_time.moon_fraction(datetime(2024,4,8,11,18,tzinfo=SF))
        self.assertLess(min(f,1-f),.01)
        self.assertAlmostEqual(sky_time.moon_fraction(datetime(2024,4,23,16,49,tzinfo=SF)),.5,delta=.01)
        colors={tuple(app.led_pixels('sun',0,v)[0]) for v in ('dawn','morning','afternoon','sunset','twilight','night')}
        self.assertEqual(len(colors),6)

    def test_sunny_daylight_is_gold(self):
        for period in ('morning','afternoon'):
            for r,g,b in app.led_pixels('sun',0,period):
                self.assertGreater(r,g)
                self.assertGreater(g,0)
                self.assertEqual(b,0)
            self.assertTrue(all(b>0 for r,g,b in app.led_pixels('partly',0,period)))

    def test_settings_and_rotation(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'settings.json'
            opt=Options.load(path)
            self.assertEqual(opt.values()[:4],(1440,False,True,True))
            for i in range(4): opt.toggle(i)
            opt.save(path)
            self.assertEqual(Options.load(path).values()[:4],(60,True,False,False))
            path.write_text('invalid')
            self.assertEqual(Options.load(path),Options())
        # The repeated 1 a.m. is two separate elapsed hours, one Pacific day.
        now=datetime(2026,11,1,1,5,tzinfo=SF)
        self.assertEqual(slot(now.replace(fold=1),True)-slot(now,True),1)
        self.assertEqual(slot(now.replace(fold=1),False),slot(now,False))
        self.assertEqual(slot(now.replace(hour=23)+timedelta(hours=1),False)-slot(now,False),1)

    def test_weather_source(self):
        when=datetime(2026,12,21,11,0,tzinfo=SF)
        hour=when.timestamp()
        data={'current':dict(temperature_2m=52.5,weather_code=63,is_day=1,precipitation=.8,
                             interval=900,wind_speed_10m=20,wind_direction_10m=270),
              'daily':dict(time=[hour],temperature_2m_max=[55],temperature_2m_min=[37],
                           sunrise=[hour-14400],sunset=[hour+21600]),
              'hourly':dict(time=[hour+3600],temperature_2m=[51],weather_code=[61],is_day=[1],
                            precipitation_probability=[85])}
        w=parse_weather(data,when,10)
        self.assertEqual(w.rain,3.2)
        self.assertAlmostEqual(w.wind,20)
        self.assertEqual(w.hourly[0],(when+timedelta(hours=1),51,'rain',85))
        self.assertEqual(w.sun[when.date()][0].hour,7)
        state=app.State(mountains={10:w},station=10)
        self.assertEqual(state.live(when),w)
        state.station=11
        self.assertIsNone(state.live(when))
        data['current']['wind_direction_10m']=90
        self.assertLess(parse_weather(data,when).wind,0)

    def test_transitions_and_seasons(self):
        black,white=(Image.new('1',(400,240),i) for i in (0,255))
        m=Transition()
        m.show(black,0,'sun',0)
        m.show(white,1,'sun',1)
        self.assertEqual(m.show(white,1,'sun',1.1).getextrema(),(0,255))
        self.assertEqual(m.show(white,1,'sun',1.4).getextrema(),(255,255))
        m.show(black,1,'rain',2)
        self.assertEqual(m.show(black,1,'rain',2.9).getextrema(),(0,255))
        self.assertEqual(m.show(black,1,'rain',4).getextrema(),(0,0))
        for month,day in [(12,25),(10,31),(1,1),(7,4),(6,15)]:
            date=datetime(2026,month,day,8,tzinfo=SF)
            def sample(flag):
                return app.render(date.date(),0,None,minute=date.time(),seasonal=flag).tobytes()
            self.assertEqual(sample(True)==sample(False),month==6)
