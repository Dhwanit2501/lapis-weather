"""Offline travel, privacy, late replies, cancellation and local-calendar tests."""
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, IsolatedAsyncioTestCase
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo
import json
import subprocess
import threading

import auto_location as auto
import bay_area_weather as app
import california as ca
import celestial, golden_window, outlook, planetarium, sky_outlook
from desktop_controls import Controls

SF_DATA=dict(success=True,city='San Francisco',country_code='US',latitude=37.774926,
             longitude=-122.4194208,timezone={'id':'America/Los_Angeles'})
SF=auto.parse(SF_DATA)
NY=auto.City('New York','US',40.71,-74.01,ZoneInfo('America/New_York'))
TOKYO=auto.City('Tokyo','JP',35.68,139.69,ZoneInfo('Asia/Tokyo'))
NOW=datetime(2026,12,22,23,30,tzinfo=ca.SF)


class LocationTests(TestCase):
    def test_validation_and_privacy(self):
        with patch('auto_location.subprocess.run',return_value=subprocess.CompletedProcess(
                [],0,json.dumps(SF_DATA))) as run:
            self.assertEqual(auto.detect(),SF)
            self.assertTrue(run.call_args.args[0][-1].startswith('https://ipwho.is/?fields='))
            self.assertIn('ip,',run.call_args.args[0][-1]);self.assertLessEqual(run.call_args.kwargs['timeout'],10)
        self.assertEqual(SF.location,('San Francisco','SF',37.77,-122.42))
        for bad in [dict(success=False),dict(latitude=True),dict(city=' '),dict(longitude=181),
                    dict(city='Oops\nword'),dict(latitude=float('nan')),dict(timezone={}),
                    dict(timezone={'id':'../UTC'}),dict(timezone={'id':'Unlisted/Nowhere'})]:
            with self.assertRaises((KeyError,ValueError)):
                auto.parse({**SF_DATA,**bad})

    def test_home_override_matches_only_enrolled_address(self):
        with TemporaryDirectory() as folder, patch.object(auto,'HOME_FILE',Path(folder)/'home.json'):
            home=dict(SF_DATA,ip='8.8.8.8')
            away=dict(SF_DATA,ip='8.8.4.4',city='New York',latitude=40.71,longitude=-74.01,
                      timezone={'id':'America/New_York'})
            with patch.object(auto,'lookup',side_effect=[home,home,away,home,dict(home,ip='1.1.1.1')]):
                auto.remember_home()
                self.assertNotIn(home['ip'],auto.HOME_FILE.read_text())
                self.assertEqual(auto.HOME_FILE.stat().st_mode & 0o777,0o600)
                self.assertEqual(auto.detect(),ca.REDWOOD)
                self.assertEqual(auto.detect(),NY)
                self.assertEqual(auto.detect(),ca.REDWOOD)
                self.assertEqual(auto.detect(),SF)

    def test_source_switch(self):
        s=app.State(options=ca.Options(weather_mode=auto.MODE,mountain=True))
        s.locator.city=NY;s.locator.status=auto.MODE;s.select_station(10)
        self.assertEqual(s.station,NY);self.assertEqual(s.plan.station,0)
        self.assertIsNone(s.live(NOW))
        w=ca.Weather(45,1,False,NOW,{},station=NY)
        s.mountains[NY]=w;s.skies[NY]=object();s.outlooks[NY]=outlook.Outlook()
        self.assertEqual(s.live(NOW),w)
        s.locator.city=TOKYO;s.select_station(10)
        self.assertIsNone(s.live(NOW));self.assertNotIn(NY,s.skies);self.assertIsNone(s.outlook(NOW))
        self.assertEqual(ca.LOCATIONS[0][1],'SF')
        u=Controls(s,20,0);u.page='settings';u.selected=20
        with patch.object(u,'save'):
            u.handle(2,NOW,1)
        self.assertEqual(s.options.weather_mode,'Home');self.assertIsNone(s.locator.city)
        with TemporaryDirectory() as folder:
            p=Path(folder)/'prefs.json'
            s.options.weather_mode=auto.MODE;s.options.save(p)
            self.assertNotIn('Tokyo',p.read_text());self.assertEqual(ca.Options.load(p).weather_mode,auto.MODE)

    def test_local_date_and_feeds(self):
        stamp=NOW.timestamp()
        forecast={'current':dict(temperature_2m=41,weather_code=0,is_day=0,time=stamp),
                  'daily':dict(time=[stamp],temperature_2m_max=[46],temperature_2m_min=[31],
                               sunrise=[stamp+4*3600],sunset=[stamp+14*3600])}
        day=NOW.astimezone(NY.zone).date()
        self.assertNotEqual(day,NOW.date())
        w=ca.parse_weather(forecast,NOW,NY)
        self.assertEqual(w.extremes[day],(46,31));self.assertEqual(w.sun[day][0].hour,6)
        with patch('california.subprocess.run',return_value=subprocess.CompletedProcess([],0,'{}')) as run:
            ca._forecasts([NY]);q=parse_qs(urlsplit(run.call_args.args[0][-1]).query)
            self.assertEqual((q['latitude'],q['longitude'],q['timezone']),(['40.71'],['-74.01'],['America/New_York']))
        for module,call in ((outlook,lambda:outlook.fetch(TOKYO)),(sky_outlook,lambda:sky_outlook.fetch(TOKYO,NOW))):
            with patch.object(module,'_request',return_value=forecast) as req:
                call();self.assertEqual(req.call_count,2)
                for args in req.call_args_list:
                    self.assertEqual(parse_qs(urlsplit(args.args[0]).query)['timezone'],['Asia/Tokyo'])
        self.assertEqual(golden_window._clock(stamp,NY.zone),'2:30 AM')
        self.assertEqual(golden_window.hour_key({1800:1},4300),1800)
        self.assertEqual(planetarium._time(NOW.astimezone(TOKYO.zone)),'4:30 PM')
        self.assertEqual(celestial.moon_times(day,NY).rise.tzinfo,NY.zone)
        self.assertNotEqual(celestial.ephemeris(stamp/60,NY),celestial.ephemeris(stamp/60,0))

    def test_panels_and_high_latitude(self):
        s=app.State(options=ca.Options(weather_mode=auto.MODE));u=Controls(s,20,0)
        for city in (NY,TOKYO,auto.City('Tromsø','NO',69.65,18.96,ZoneInfo('Europe/Oslo'))):
            s.locator.city=city;s.locator.status=auto.MODE;s.select_station(0)
            w=ca.Weather(40,0,False,NOW,{},station=city)
            for page,section in [('forecast',0),('week',0),('golden',0),('detail',7),('detail',6)]:
                u.page=page;u.section=section
                frame=app.panel_frame(u,NOW,w,0)
                self.assertEqual(len(frame.tobytes()),12000)
                self.assertLessEqual(frame.getbbox()[3],215)
            self.assertEqual(app.lighting(NOW.astimezone(city.zone),w)[2],'night')


class AutomaticChecks(IsolatedAsyncioTestCase):
    async def test_travel_expiry_and_visibility(self):
        s=app.State(options=ca.Options(weather_mode=auto.MODE));loc=s.locator
        changed=asyncio.Event()
        async def check():
            changed.clear();loc.due=0;loc.show(True)
            await asyncio.wait_for(changed.wait(),2)
        with patch('auto_location.detect',side_effect=[NY,TOKYO,TimeoutError,TimeoutError]) as detect:
            task=asyncio.create_task(loc.run(s,changed))
            try:
                await asyncio.sleep(0);detect.assert_not_called()
                await check();self.assertEqual(s.station,NY)
                self.assertGreater(loc.due-asyncio.get_running_loop().time(),890)
                loc.show(False);await asyncio.sleep(0);loc.show(True);await asyncio.sleep(0)
                detect.assert_called_once()
                await check();self.assertEqual(s.station,TOKYO)
                with self.assertLogs('bay-weather',level='WARNING'):
                    await check();self.assertEqual((s.station,loc.status),(TOKYO,'Last city'))
                    loc.last_good-=auto.MAX_AGE
                    await check();self.assertEqual((s.station,loc.status),(0,'SF fallback'))
                s.options.weather_mode='Home';loc.reset();await asyncio.sleep(0)
                self.assertEqual(detect.call_count,4)
            finally:
                task.cancel();await asyncio.gather(task,return_exceptions=True)

    async def test_forecast_worker_ignores_a_late_city(self):
        s=app.State(options=ca.Options(weather_mode=auto.MODE));changed=asyncio.Event()
        loop=asyncio.get_running_loop();entered=asyncio.Event();resume=threading.Event()
        def forecast(city):
            if city==NY:
                loop.call_soon_threadsafe(entered.set);resume.wait(2)
            return ca.Weather(34,1,False,NOW,{},station=city)
        with patch('bay_area_weather.fetch_weather',side_effect=forecast) as fetch:
            task=asyncio.create_task(app.weather_loop(s,changed))
            try:
                await asyncio.sleep(0);fetch.assert_not_called()
                s.locator.city=NY;s.locator.status=auto.MODE;s.select_station(0)
                await asyncio.wait_for(entered.wait(),2)
                s.locator.city=TOKYO;s.select_station(0);resume.set()
                await asyncio.wait_for(changed.wait(),2)
                self.assertEqual(s.live(NOW).station,TOKYO);self.assertNotIn(NY,s.mountains)
            finally:
                resume.set();task.cancel();await asyncio.gather(task,return_exceptions=True)

    async def test_disabling_during_lookup(self):
        s=app.State(options=ca.Options(weather_mode=auto.MODE));changed=asyncio.Event()
        loc=s.locator;loc.show(True);loop=asyncio.get_running_loop()
        entered=asyncio.Event();resume=threading.Event();done=asyncio.Event()
        def detect():
            loop.call_soon_threadsafe(entered.set);resume.wait(2)
            loop.call_soon_threadsafe(done.set);return NY
        with patch('auto_location.detect',side_effect=detect):
            task=asyncio.create_task(loc.run(s,changed))
            try:
                await asyncio.wait_for(entered.wait(),2)
                s.options.weather_mode='Home';loc.reset();resume.set()
                await asyncio.wait_for(done.wait(),2);await asyncio.sleep(.02)
                self.assertIsNone(loc.city);self.assertFalse(changed.is_set())
            finally:
                resume.set();task.cancel();await asyncio.gather(task,return_exceptions=True)
