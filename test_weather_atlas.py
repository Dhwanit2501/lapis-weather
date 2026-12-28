"""Offline integration: selection, expiry, drawing, gestures and worker scope."""
import asyncio
from dataclasses import replace
from datetime import datetime,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PIL import Image
import atmosphere, marine, radar, sky_outlook, terrain
import bay_area_weather as app
import weather_atlas as atlas
from california import SF, Options, Weather, landscape_station
from desktop_controls import Controls

NOW=datetime(2026,12,22,14,tzinfo=SF)
STAMP=NOW.timestamp()
CLEAR=Weather(52,0,True,NOW,{})
SNOW=Weather(26,73,True,NOW,{},station=10)


class AtlasTests(unittest.TestCase):
    def setUp(self):
        self.s=app.State(weather=CLEAR)
        self.u=Controls(self.s,20,0.)
        self.a=self.s.atlas
        self.o=self.s.options

    def key(self,*codes):
        for n,code in enumerate(codes):
            self.u.handle(code,NOW,n+1.)

    def check(self):
        frame=app.panel_frame(self.u,NOW,self.s.live(NOW),0)
        self.assertEqual((frame.mode,frame.size,len(frame.tobytes())),('1',(400,240),12000))
        self.assertLessEqual(frame.getbbox()[3],215)
        return frame.tobytes()

    def test_navigation_and_offline_panels(self):
        self.key(9,4)
        self.assertEqual(self.u.page,'atlas')
        self.assertIsNone(self.s.demo)
        menu=set();pages=set()
        for i in range(8):
            self.assertEqual(self.u.section,i)
            menu.add(self.check());self.key(2)
            self.assertEqual(self.u.page,'detail')
            pages.add(self.check());self.key(2,7)
        self.assertEqual((len(menu),len(pages)),(8,8))
        self.key(6,2,6)
        self.assertEqual((self.u.section,self.u.offset),(2,1))
        self.key(7,5)
        self.assertEqual((self.u.section,self.u.offset),(3,19))
        self.key(9,9,6,7,7,7,7)
        self.assertEqual((self.u.page,self.u.activity),('golden',6));self.check()
        self.key(6);self.assertEqual(self.u.page,'trip')
        self.key(9,4);self.assertEqual(self.u.page,'preview');self.check()
        self.key(2);self.assertEqual(self.s.demo,0)

    def test_weather_modes_and_legacy_settings(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/'options.json'
            path.write_text('{"mountain":true,"weather_mode":"bad","shuffle":true}')
            o=Options.load(path)
            self.assertEqual((o.weather_mode,o.mountain,o.shuffle),('Home',True,True))
            self.assertEqual(atlas.stations(o,10),(10,10))
            for expected in ('Landscape','Hybrid','Redwood City','Auto IP','Home'):
                o.toggle(20);o.save(path)
                self.assertEqual(Options.load(path).weather_mode,expected)
        self.a.data['local',0]=(STAMP,{10:SNOW})
        self.o.weather_mode='Landscape';self.s.select_station(10)
        self.assertEqual(self.s.live(NOW),SNOW)
        self.s.select_station(11);self.assertIsNone(self.s.live(NOW))
        self.o.weather_mode='Hybrid';self.s.select_station(10)
        self.assertEqual(self.s.live(NOW),CLEAR)
        layers=atlas.layers(self.s,10,NOW,CLEAR)
        self.assertEqual(layers.weather,SNOW)
        self.assertIsNone(atlas.layers(self.s,10,NOW+timedelta(minutes=90),CLEAR).weather)
        # Hybrid's artwork is the station's, not the home overlay or LED reading.
        def frame(w,l,mode='photo',demo=None):
            return app.render(NOW.date(),10,w,minute=NOW.time(),options=self.o,
                              phase=.45,layers=l,mode=mode,demo=demo).tobytes()
        self.assertEqual(frame(CLEAR,layers),frame(SNOW,None))
        self.assertNotEqual(frame(CLEAR,layers),frame(CLEAR,None))
        self.assertNotEqual(frame(CLEAR,layers,'idle'),frame(SNOW,layers,'idle'))
        self.assertEqual(frame(CLEAR,layers,demo=5),frame(CLEAR,None,demo=5))

    def test_redwood_city_is_fixed_across_scenes(self):
        from california import REDWOOD, LOCATIONS
        self.o.weather_mode='Redwood City'
        self.o.mountain=True
        self.s.mountains[REDWOOD]=replace(CLEAR,station=REDWOOD,temperature=49)
        self.assertEqual(LOCATIONS[REDWOOD][0],'Redwood City')
        for i in range(20):
            self.s.select_station(i)
            self.assertEqual(self.s.station,REDWOOD)
            self.assertEqual(self.s.live(NOW).temperature,49)
            self.assertFalse(self.s.locating())
        self.u.page='forecast';self.check()

    def test_feed_scope_and_radar_replay(self):
        self.assertFalse(self.a.wanted())
        self.a.select(True,self.u,10)
        self.assertEqual(set(self.a.wanted()),{('terrain',10),('metar',0)})
        self.key(9,4,2);self.a.select(True,self.u,10)
        self.assertIn(('radar',0),self.a.wanted())
        frames=tuple(radar.Scan(NOW-timedelta(minutes=m),Image.new('L',radar._MAP)) for m in (6,1))
        self.a.data['radar',0]=(STAMP,radar.Radar(frames,NOW))
        with patch('weather_atlas.time.monotonic',return_value=0): first=self.check()
        with patch('weather_atlas.time.monotonic',return_value=.55): self.assertNotEqual(self.check(),first)
        self.assertIsNone(self.a.get('radar',0,NOW+timedelta(minutes=15)))
        self.key(7);self.a.select(True,self.u,10)
        self.assertNotIn(('radar',0),self.a.wanted())
        self.assertIn(('local',0),self.a.wanted())
        self.a.select(False,self.u,10);self.assertFalse(self.a.wanted())
        self.key(9);self.o.memory=self.o.observed=False
        self.a.select(True,self.u,0);self.assertFalse(self.a.wanted())
        self.assertEqual(set(atlas.COAST),marine.SCENES)
        self.assertEqual({atlas.target(10,'terrain',n) for n in range(20)},set(range(20)))
        self.assertEqual({atlas.target(11,'marine',n) for n in range(9)},marine.SCENES)

    def test_layer_attribution_and_fog(self):
        self.a.data['metar',0]=(STAMP,{'KHAF':atmosphere.Observation(NOW,150,190,'FG')})
        self.a.data['terrain',0]=(STAMP,terrain.Terrain(0,NOW,wet=.5))
        self.s.skies[0]=sky_outlook.Snapshot(0,NOW,air=(sky_outlook.Air(STAMP,75,31,68,70),))
        layers=atlas.layers(self.s,0,NOW,CLEAR)
        self.assertGreater(layers.weather.fog,.7);self.assertGreater(layers.haze,.1)
        self.assertEqual(layers.weather.code,0);self.assertEqual(layers.terrain.index,0)
        self.assertIsNone(atlas.layers(self.s,1,NOW,CLEAR).terrain)
        self.assertEqual(app.led_pixels('sun',1,'afternoon')[3],[173,93,0])
        with patch('sky_outlook.sunset_score',return_value=90):
            pixels=app.led_pixels('sun',1,'sunset')
            self.assertNotEqual(atlas.sunset(pixels,None,NOW),pixels)
        self.o.effects=False
        self.assertEqual(atlas.layers(self.s,0,NOW,CLEAR),atlas.Layers(CLEAR))

    def test_nws_backup_checks_site_units_and_age(self):
        report=dict(stationId='KSFO',timestamp=NOW.isoformat(),
                    visibility=dict(unitCode='wmoUnit:m',value=470),
                    cloudLayers=[dict(amount='BKN',base=dict(unitCode='wmoUnit:m',value=152.4))])
        with patch('outlook._request',return_value={'properties':report}), \
                patch('atmosphere._batch',side_effect=TimeoutError), \
                patch('atmosphere.datetime',wraps=datetime) as dt:
            dt.now.return_value=NOW
            obs=atmosphere.fetch_metar()
            self.assertEqual(set(obs),{'KSFO'})
            self.assertEqual(obs['KSFO'].visibility,470)
            self.assertAlmostEqual(obs['KSFO'].ceiling,500.)
            report['visibility']['qualityControl']='X'
            self.assertIsNone(atmosphere._nws_report('KSFO',NOW).visibility)
            self.assertIsNone(atmosphere._nws_report('KSFO',NOW+timedelta(minutes=90)))

    def test_gust_dew_and_exposed_sites(self):
        t=int(NOW.replace(hour=5).timestamp())
        data=dict(hourly=dict(time=[t],temperature_2m=[8],dew_point_2m=[7.8],wind_gusts_10m=[60]))
        estimated=terrain._memory(terrain._history(data,t),t,None)
        self.assertGreater(estimated['litter'],.5);self.assertGreater(estimated['dew'],.5)
        for i in range(20):
            self.assertEqual(atlas.stations(Options(weather_mode='Hybrid'),i),(0,landscape_station(i)))
            layers=atlas.Layers(replace(CLEAR,fog=.85),terrain=terrain.Terrain(i,NOW,**estimated))
            frame=app.render(NOW.date(),i,CLEAR,minute=NOW.time(),layers=layers)
            self.assertEqual(len(frame.tobytes()),12000)


class WorkerTests(unittest.IsolatedAsyncioTestCase):
    async def test_pending_refresh_only_visible(self):
        s=app.State(options=Options(memory=False,observed=False))
        ui=Controls(s,20,0);changed=asyncio.Event();ui.page='detail';ui.section=1
        with patch.object(s.atlas,'fetch',return_value={10:SNOW}) as fetch:
            work=asyncio.create_task(s.atlas.run(s,changed))
            try:
                s.atlas.select(True,ui,0)
                await asyncio.wait_for(changed.wait(),2)
                self.assertGreater(s.revision,0)
                s.atlas.select(False,ui,0)
                fetch.assert_called_once_with('local',0)
            finally:
                work.cancel();await asyncio.gather(work,return_exceptions=True)
