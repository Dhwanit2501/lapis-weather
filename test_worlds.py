"""Cross-module tests for travel, historical playback and stationary overlay."""
from dataclasses import replace
from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image,ImageChops

import bay_area_weather as app
import day_replay, destinations, scene_cuts, travel, weather_atlas as atlas
from california import Options, SF, SETTINGS, Weather
from desktop_controls import Controls
from wallpaper import text_layers
from wallpaper_motion import Transition

NOW=datetime(2026,4,15,22,37,tzinfo=SF)
HOME=Weather(50,0,False,NOW,{},hourly=(('not in the replay',),))


class WorldTests(TestCase):
    def test_site_inventory_and_time_zones(self):
        self.assertEqual([len(travel.BOOKS[k]) for k in ('World','India','California+','Argentina')],[22,16,16,15])
        self.assertEqual(set(destinations.SITES),{k for scenes in travel.BOOKS.values() for k,_ in scenes})
        for key in destinations.SITES:
            station=destinations.station(key)
            self.assertIsNotNone(NOW.astimezone(station.zone).utcoffset())
            self.assertLess(abs(station.lat),90)
            self.assertLess(abs(station.lon),180)
        self.assertEqual(NOW.astimezone(destinations.station('taj').zone).day,16)

    def test_illustration_fetch_is_opt_in_and_never_uses_local_seed(self):
        state=app.State(weather=HOME,options=Options(collection='India'))
        u=Controls(state,20,0)
        source=state.atlas
        u.schedule(NOW)
        source.select(True,u,0)
        self.assertFalse(source.wanted())
        u.options.destination=True
        source.select(True,u,0,orbit=True)
        self.assertEqual(set(source.wanted()),{('landmark',u.view.key),('orbit',0)})
        u.page='gallery';source.select(True,u,0,orbit=True)
        self.assertFalse(source.wanted())
        u.page=None;u.view=travel.View('city:anonymous','Skyline',0,3)
        source.select(True,u,0)
        self.assertFalse(source.wanted())
        source.select(False,u,0,orbit=True);self.assertFalse(source.wanted())

    def test_same_clock_different_sky_and_freshness(self):
        state=app.State(weather=HOME,options=Options(collection='India',destination=True))
        v=travel.collection('India',None)[3]
        station=destinations.station(v.key)
        there=NOW.astimezone(station.zone)
        distant=Weather(96,0,True,NOW,{},station=station,sun={there.date():(there.replace(hour=6),there.replace(hour=19))})
        def layers(w,at=NOW):
            state.atlas.data['landmark',v.key]=(NOW.timestamp(),w)
            return atlas.travel_layers(state,v,at,HOME)
        self.assertFalse(layers(HOME).destination)
        self.assertFalse(layers(replace(distant,fetched=NOW+timedelta(minutes=2))).destination)
        self.assertFalse(layers(distant,NOW+timedelta(minutes=90)).destination)
        live=layers(distant)
        self.assertTrue(live.destination)
        with patch('place_weather.draw') as art:
            image=app.render(NOW.date(),0,HOME,minute=NOW.timetz(),options=state.options,layers=live)
        self.assertEqual(art.call_args.args[2].date(),there.date())
        self.assertEqual(art.call_args.args[4:6],(False,'sun'))
        ink,edge=text_layers(NOW,(50,'Clear','moon',None,'SF'),v.name,v.position,v.count,'full',None)
        # The upper clock and station keep their original white lettering.
        self.assertIsNone(ImageChops.subtract(ink,image.convert('L')).crop((0,0,400,90)).getbbox())
        self.assertIs(state.live(NOW),HOME)
        state.options.destination=False
        self.assertIs(layers(distant).weather,HOME)

    def test_controls_wipe_does_not_turn_page_or_rotate(self):
        state=app.State(weather=HOME)
        u=Controls(state,20,0.)
        start=u.schedule(NOW)
        for code in (1,7,2):u.input(code,NOW,2+code*.01)
        self.assertEqual(start,u.schedule(NOW))
        self.assertIsNone(u.page)
        self.assertEqual(u.wipe[1],-1)
        u.input(8,NOW,4.)
        self.assertEqual((start-1)%20,u.schedule(NOW))
        u.reset(5.);self.assertIsNone(u.wipe)
        u.input(1,NOW,7);u.input(2,NOW,7.8);self.assertEqual(u.page,'gallery')

    def test_switches_persist_and_default_private(self):
        o=Options()
        self.assertEqual(o.values()[41:50],(True,)*7+(False,False))
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'prefs.json'
            for i in range(41,len(SETTINGS)):
                o.toggle(i)
            o.save(p);self.assertEqual(Options.load(p),o)
        self.assertEqual(o.values()[41:50],(False,)*7+(True,True))


class DailyReplay(TestCase):
    def setUp(self):
        self.state=app.State(weather=HOME)
        self.j=self.state.journal
        self.u=Controls(self.state,20,0.)
        self.u.page='settings';self.u.selected=49

    def test_enable_collect_play_stop_erase(self):
        self.state.record(NOW)
        self.assertFalse(self.j.reports)
        with patch.object(self.u,'save'):
            self.u.input(2,NOW,1.)
            self.u.input(4,NOW,2.)
            self.assertIn('two readings',self.u.toast)
            self.assertEqual(len(self.j.reports),1)
            later=NOW+timedelta(minutes=10)
            self.state.weather=replace(HOME,fetched=later,code=63,rain=3.)
            self.u.input(4,later,7.)
            self.assertEqual(self.u.page,'replay')
            self.assertFalse(self.j.reports[0].hourly)
            self.assertIsNone(self.state.demo)
            for t in (7.,19.,26.,41.,42.9):
                frame=self.u.reel.frame(t,self.u.options,app.render)
                self.assertEqual((frame.mode,len(frame.tobytes())),('1',12000))
            self.u.input(9,later,15.);self.assertIsNone(self.u.page)
            self.assertIsNone(self.u.reel)
            self.u.page='settings';self.u.input(2,later,17.)
            self.assertFalse(self.j.reports)

    def test_no_gaps_future_forecasts_or_other_locations(self):
        for offset in (-3700,30):
            self.j.update(True,0,NOW,replace(HOME,fetched=NOW+timedelta(seconds=offset)))
        self.assertIsNone(self.j.start(1,0,None))
        for at in (NOW-timedelta(hours=4),NOW):
            self.j.update(True,0,at,replace(HOME,fetched=at))
        roll=self.j.start(1,0,None)
        self.assertEqual({roll.sample(n)[0] for n in range(37)},{NOW-timedelta(hours=4),NOW})
        self.j.update(True,0,NOW+timedelta(days=1),HOME)
        self.assertFalse(self.j.reports)
        self.j.update(True,0,NOW,HOME)
        self.j.update(True,10,NOW,HOME)
        self.assertFalse(self.j.reports)

    def test_repeated_hour_is_monotonic(self):
        for fold,minute in ((0,55),(1,5)):
            at=datetime(2026,11,1,1,minute,tzinfo=SF,fold=fold)
            self.j.update(True,0,at,replace(HOME,fetched=at))
        reel=self.j.start(0,1,None)
        self.assertEqual(reel.steps[-1],600)
        times=[reel.sample(t)[0].timestamp() for t in range(36)]
        self.assertEqual(times,sorted(times))


class Transitions(TestCase):
    def test_six_styles_both_directions_and_steady_corners(self):
        a=Image.new('1',(400,240));b=Image.new('1',a.size,255)
        for style in ('rain','flock','train','clouds','fog','ocean'):
            for sign in (1,-1):
                def frame(p):return scene_cuts.render(a,b,style,p,sign,False,'full')
                self.assertEqual(frame(0),a);self.assertEqual(frame(1),b)
                mid=frame(.48)
                self.assertEqual(mid.mode,'1');self.assertEqual(mid.getextrema(),(0,255))
                self.assertEqual(mid.getpixel((40,25)),255)
                self.assertEqual(mid,frame(.48));self.assertNotEqual(mid,frame(.61))
        self.assertEqual(a.getextrema(),(0,0));self.assertEqual(b.getextrema(),(255,255))

    def test_scene_change_preserves_original_option(self):
        o=Options();m=Transition();im=Image.new('1',(400,240))
        m.show(im,3,('sun','morning'),0,o)
        m.show(im,17,('sun','morning'),1,o);self.assertEqual(m.cut,'ocean')
        m.show(im,17,('cloud','morning'),2.3,o);self.assertIsNone(m.old)
        o.scene_cuts=False
        m.show(im,8,('cloud','morning'),2.5,o);self.assertIsNone(m.cut)
        o.traffic=False;o.wildlife=False
        self.assertNotIn(scene_cuts.choose(7,8,'sun',o),('train','flock'))
