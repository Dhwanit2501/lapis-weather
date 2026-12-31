from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

import bay_area_weather as app
from auto_location import City, MODE
from california import Options, REDWOOD, SF, Weather
from desktop_controls import Controls
import travel

NY=City('New York','US',40.71,-74.01,ZoneInfo('America/New_York'))
NOW=datetime(2026,5,22,10,0,tzinfo=SF)


class TravelTests(TestCase):
    def setUp(self):
        self.o=Options(weather_mode=MODE,favorites_only=True,favorites=(1,17))
        self.s=app.State(options=self.o)
        self.s.locator.city=NY
        self.s.locator.status=MODE
        self.s.select_station(0)
        self.u=Controls(self.s,20,0)

    def key(self,c):
        self.u.handle(c,NOW,1.)

    def test_opt_in_fallback_and_saved_settings(self):
        self.assertFalse(travel.deck(self.s))
        self.assertIn(self.u.schedule(NOW),self.o.favorites)
        self.o.collection='Local'
        self.assertEqual(travel.deck(self.s)[0].key,'nyc')
        self.u.schedule(NOW)
        self.assertIsNotNone(self.u.view)
        with TemporaryDirectory() as folder:
            path=Path(folder)/'prefs.json'; self.o.save(path)
            self.assertEqual(Options.load(path),self.o)
            for term in ('New York','40.71','nyc','America/'):
                self.assertNotIn(term,path.read_text())
            path.write_text('{"collection":"Bogus","shadows":1}')
            self.assertEqual(Options.load(path),Options())
        for city in (REDWOOD,None,replace(NY,lat=37.4,lon=-122.2)):
            self.s.locator.city=city;self.s.select_station(0)
            self.assertIn(self.u.schedule(NOW),self.o.favorites)
            self.assertIsNone(self.u.view)
        self.assertFalse(travel.collection('Local',0))
        self.assertEqual(len(travel.collection('Local',replace(NY,lat=43.1))),3)

    def test_landmarks_are_regional_not_just_names(self):
        for country,lat,lon,i in travel.NEAR:
            city=City('Example',country,lat,lon,SF)
            self.assertEqual(travel.collection('Local',city)[0].key,travel.WORLD[i][0])
            self.assertEqual(len(travel.collection('Local',replace(city,country='ZZ'))),3)

    def test_preview_cancel_apply_and_browse(self):
        with patch.object(self.u,'save') as save:
            self.key(9);self.key(5);self.key(6)
            self.assertEqual(self.u.gallery_mode,'Local')
            self.key(9);save.assert_not_called()
            self.assertEqual(self.o.collection,'California')
            self.key(9);self.key(5);self.key(6);self.key(6)
            self.key(8)
            self.assertEqual(self.u.cursor,len(travel.WORLD)-1)
            gallery=app.panel_frame(self.u,NOW,None,0)
            self.assertIsNone(gallery.crop((0,215,400,240)).getbbox())
            self.key(2);save.assert_called_once()
            self.assertEqual(self.o.collection,'World')
            self.assertEqual(self.u.schedule(NOW),len(travel.WORLD)-1)
            self.key(7);self.assertEqual(self.u.schedule(NOW),0)
            self.assertEqual(self.u.view.key,'nyc')
            self.assertEqual(self.o.favorites,(1,17))
            self.s.atlas.select(True,self.u,0)
            self.assertEqual(self.s.atlas.wanted(),())
            self.key(9);self.key(5)
            for mode in ('India','California+','Argentina','California'):
                self.key(6);self.assertEqual(self.u.gallery_mode,mode)
            self.key(2)
            self.assertEqual(self.o.collection,'California')
            self.u.schedule(NOW);self.assertIsNone(self.u.view)

    def test_new_views_render_without_weather_effects(self):
        self.o.collection='World'; self.o.effects=False
        w=Weather(64,63,True,NOW,{},rain=3.)
        for v in travel.deck(self.s)+travel.collection('Local',NY)[1:]:
            frame=app.render(NOW.date(),0,w,minute=NOW.timetz(),phase=2.,options=self.o,
                tilt=(-20,14),layers=app.atlas.Layers(w,travel=v))
            self.assertEqual((frame.mode,len(frame.tobytes())),('1',12000))
            self.assertEqual(travel.thumbnail(v).size,(220,118))
