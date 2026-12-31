"""Offline HUD, timetable, parallax and cross-collection checks."""
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from PIL import Image, ImageChops

import bay_area_weather as app
import glance, living_bay, scene_choice, soundscape, travel
from california import SF, Options, Weather, TRAVEL_COLLECTIONS
from desktop_controls import Controls
from golden_window import Snapshot, Hour
from outlook import Outlook
from rainfall import Drop, RAIN_SAMPLES, field
from weather_hint import describe

NOW=datetime(2026,3,2,15,0,tzinfo=SF)
LATER=NOW+timedelta(hours=1)
FAIR=Weather(66,0,True,NOW,{NOW.date():(71,52)},
             {NOW.date():(NOW.replace(hour=7),NOW.replace(hour=18))})


def outlook(*rates):
    return Outlook(periods=tuple((NOW.timestamp()+i*900,v,False)
                                 for i,v in enumerate(rates,1)))


class Hints(TestCase):
    def test_quarter_hours_and_gaps(self):
        data=outlook(0,0,.5,.8,.2)
        for minutes,label in ((0,'in 30 min'),(10,'in 20 min'),(25,'in 5 min'),
                              (28,'in 5 min'),(30,'within 15 min'),(44,'within 5 min')):
            self.assertEqual(describe(NOW+timedelta(minutes=minutes),FAIR,data),'Rain '+label)
        self.assertEqual(describe(NOW,FAIR,replace(data,periods=data.periods[1:])),'')
        for slots,label in ((4,'1 hour'),(6,'1 hr 30 min'),(8,'2 hours')):
            self.assertEqual(describe(NOW,FAIR,outlook(*([0]*slots+[2]))),'Rain in '+label)
        self.assertEqual(describe(NOW,replace(FAIR,code=63),outlook(2,0,0)),'May ease in ~15 min')
        self.assertEqual(describe(NOW,replace(FAIR,code=63),outlook(2,0,1)),'')
        self.assertEqual(describe(NOW,FAIR,outlook(0,0,0,0)),'')

    def test_arrival_uses_station_clock_and_expires_on_the_boundary(self):
        data=outlook(.5,0,0,0)
        local=NOW.astimezone(ZoneInfo('Asia/Kolkata'))
        self.assertEqual(describe(local,FAIR,data),'Rain within 15 min')
        self.assertEqual(describe(NOW+timedelta(minutes=15),FAIR,data),'')
        late=NOW.replace(hour=23,minute=58)
        midnight=late.replace(hour=0,minute=0)+timedelta(days=1)
        snow=Outlook(periods=((midnight.timestamp(),0,True),))
        self.assertEqual(describe(late,replace(FAIR,fetched=late),snow),'Snow within 5 min')

    def test_later_rain_local_clock_and_fine_forecast_priority(self):
        rows=tuple((NOW+timedelta(hours=h),66,'rain',chance) for h,chance in ((1,35),(6,80)))
        w=replace(FAIR,hourly=rows)
        self.assertEqual(describe(NOW,w),'Rain at 9 PM')
        self.assertEqual(describe(NOW.astimezone(ZoneInfo('Asia/Kolkata')),w),'Rain at 10:30 AM')
        self.assertEqual(describe(NOW,w,outlook(0,1)),'Rain in 15 min')
        self.assertEqual(describe(NOW,w,outlook(*([0]*9+[1]))),'Rain at 5:15 PM')
        near=replace(w,hourly=((LATER,66,'rain',90),)+rows[1:])
        self.assertEqual(describe(NOW,near,outlook(0,0,0,0)),'Rain at 9 PM')
        self.assertEqual(describe(NOW,replace(w,code=63)),'')
        self.assertEqual(describe(NOW,replace(w,hourly=((NOW+timedelta(hours=13),66,'rain',90),))),'')
        self.assertEqual(describe(NOW,replace(w,hourly=((LATER+timedelta(hours=1),66,'snow',80),))),
                         'Snow in 2 hours')
        self.assertEqual(describe(NOW+timedelta(minutes=55),near),'Rain at 4 PM')

    def test_hourly_fallback_and_forecast_age(self):
        rain=replace(FAIR,hourly=((LATER,65,'rain',75),))
        self.assertNotIn('min',describe(NOW,rain))
        self.assertEqual(describe(NOW,rain),'Rain in 1 hour')
        self.assertEqual(describe(NOW,replace(rain,fetched=NOW-timedelta(minutes=90))),'')
        cloud=replace(FAIR,code=3,hourly=((LATER,66,'partly',0),))
        self.assertIn('Clearing',describe(NOW,cloud))
        falling=replace(FAIR,hourly=((LATER,58,'sun',0),))
        self.assertIn('8°',describe(NOW,falling))
        data=outlook(0,.5,1)
        s=app.State(weather=rain,outlooks={0:data},outlook_times={0:NOW.timestamp()-1800})
        self.assertEqual(s.weather_hint(NOW,rain),describe(NOW,rain))
        self.assertEqual(s.weather_hint(NOW,replace(FAIR,station=10)),'')
        s.options.weather_hints=False
        self.assertEqual(s.weather_hint(NOW,rain),'')

    def test_station_local_sunset_and_window(self):
        when=NOW.astimezone(ZoneInfo('Asia/Kolkata'))
        w=replace(FAIR,sun={when.date():(when-timedelta(hours=10),when+timedelta(minutes=12))})
        self.assertEqual(describe(when,w),'Sunset in 12 min')
        hour=Hour(NOW.timestamp(),66,8,38,12,0,5,0,44)
        forecast=Snapshot((hour,))
        self.assertIn('gusts',describe(NOW,FAIR,window=forecast))
        self.assertEqual(describe(NOW,FAIR,window=replace(forecast,station=10)),'')
        clear=tuple(replace(hour,start=hour.start+i*3600,gust=10) for i in range(3))
        damp=replace(FAIR,wet=.8)
        self.assertIn('dry',describe(NOW,damp,window=Snapshot(clear)))
        self.assertEqual(describe(NOW,damp,window=Snapshot(clear[::2])),'')

    def test_hint_only_touches_weather_corner_and_not_demos(self):
        def render(hint,demo=None):
            return app.render(NOW.date(),3,FAIR,minute=NOW.timetz(),phase=5.,demo=demo,
                              layers=app.atlas.Layers(FAIR,hint=hint))
        a,b=render(''),render('Strong gusts likely')
        box=ImageChops.logical_xor(a,b).getbbox()
        self.assertGreater(box[0],175); self.assertLess(box[3],155)
        self.assertEqual(render('',5),render('Strong gusts likely',5))


class Rotation(TestCase):
    def test_stable_decision_and_manual_override(self):
        s=app.State(weather=replace(FAIR,code=45),options=Options(interval=60,smart_rotation=True))
        u=Controls(s,20,0.)
        pos=u.schedule(NOW)
        self.assertIn(pos,scene_choice.CALIFORNIA['fog'])
        s.weather=replace(FAIR,code=95)
        self.assertEqual(pos,u.schedule(NOW+timedelta(minutes=15)))
        u.handle(7,NOW,2.); self.assertEqual(u.schedule(NOW),(pos+1)%20)
        u.handle(10,NOW,3.); self.assertEqual(u.schedule(NOW),pos)
        self.assertIn(u.schedule(LATER),scene_choice.CALIFORNIA['storm'])
        s.options.smart_rotation=False
        self.assertEqual(u.schedule(NOW),s.options.scheduled(NOW,20)[1])

    def test_moods_favorites_and_no_data(self):
        o=Options(smart_rotation=True,shuffle=True,favorites=(2,18),favorites_only=True)
        self.assertEqual(scene_choice.choose(o,(),replace(FAIR,code=45),NOW,5,18),2)
        self.assertEqual(scene_choice.choose(o,(),FAIR,NOW,5,18),18)
        self.assertEqual(scene_choice.choose(o,(),None,NOW,5,18),18)
        self.assertEqual(scene_choice.mood(FAIR,NOW.replace(hour=17,minute=22)),'sunset')
        self.assertEqual(scene_choice.mood(replace(FAIR,is_day=False),NOW.replace(hour=22)),'night')
        for book in TRAVEL_COLLECTIONS:
            deck=travel.collection(book,None)
            for code in (0,3,45,61,73,95):
                w=replace(FAIR,code=code)
                pick=scene_choice.choose(o,deck,w,NOW,66,0)
                group=scene_choice.TRAVEL[scene_choice.mood(w,NOW)]
                if any(v.key in group for v in deck):
                    self.assertIn(deck[pick].key,group)
                else:
                    self.assertEqual(pick,0)

    def test_options_and_audio_shortcut_isolation(self):
        u=Controls(app.State(),20,0.)
        o=u.options
        u.page='settings'
        before=o.values()[28:37]
        with patch.object(u,'save'), TemporaryDirectory() as folder:
            for i in range(37,41):
                u.selected=i
                u.handle(4,NOW,3.);self.assertEqual(u.page,'settings');self.assertFalse(u.state.sound_preview)
                u.handle(2,NOW,4.)
                frame=app.panel_frame(u,NOW,None,0)
                self.assertLessEqual(frame.getbbox()[3],215)
            self.assertEqual(o.values()[37:41],(True,False,False,False))
            self.assertEqual(o.values()[28:37],before)
            path=Path(folder)/'settings.json'
            for book in TRAVEL_COLLECTIONS:
                o.collection=book;o.save(path);self.assertEqual(o,Options.load(path))
                self.assertEqual(app.atlas.stations(replace(o,weather_mode='Landscape'),10),(0,0))

    def test_all_new_destinations_in_host(self):
        keys=set()
        for book in TRAVEL_COLLECTIONS:
            for v in travel.collection(book,None):
                self.assertIn(v.key,soundscape._DEST)
                self.assertNotIn(v.key,keys);keys.add(v.key)
                if v.key not in travel.ARTISTS:
                    continue
                self.assertLessEqual(travel.gallery(v,book).getbbox()[3],215)
                for code,angle in ((0,(-22,14)),(45,(22,-14)),(65,(-22,-14)),(73,(22,14)),(95,(0,0))):
                    w=replace(FAIR,code=code,is_day=code!=0)
                    frame=app.render(NOW.date(),0,w,minute=NOW.timetz(),phase=1.75,
                                     layers=app.atlas.Layers(w,travel=v),tilt=angle)
                    self.assertEqual((frame.mode,frame.size,len(frame.tobytes())),('1',(400,240),12000))
        self.assertEqual(len(keys),54)


class Motion(TestCase):
    def test_near_street_details_above_windows_below_rain(self):
        from contextlib import ExitStack
        order=[]
        when=NOW.replace(hour=21)
        rainy=replace(FAIR,code=63,rain=4.,is_day=False,sun={},fetched=when)
        with ExitStack() as stack:
            for module in ('night_life','city_life','rain_surfaces'):
                stack.enter_context(patch(module+'.draw',side_effect=lambda *args,name=module:order.append(name)))
            app.render(when.date(),15,rainy,minute=when.timetz(),phase=4.)
        self.assertEqual(order,['night_life','city_life','rain_surfaces'])

    def test_night_catalog_and_weekend_hours(self):
        import daily_motion, sky_time
        night=NOW.replace(hour=23)
        saturday=night+timedelta(days=5)
        self.assertGreater(daily_motion.lights_out(night,True),daily_motion.lights_out(saturday,True))
        self.assertGreater(daily_motion.flow(NOW.replace(hour=8)),daily_motion.flow(saturday.replace(hour=8)))
        sky=sky_time.overhead(10,int(night.timestamp()//60),0)
        self.assertEqual(sky.size,(480,24))
        self.assertEqual(sky.getextrema()[1],255)

    def test_exact_spring_and_fixed_contact(self):
        a,b=glance._settle(0,0,20,.15,22)
        x=v=0
        for _ in range(15):
            x,v=glance._settle(x,v,20,.01,22)
        self.assertAlmostEqual(x,a);self.assertAlmostEqual(v,b)
        self.assertTrue(19<x<20)
        def rain(age,shift):
            im=Image.new('1',(400,240))
            sample=field(2,RAIN_SAMPLES[2])._replace(drops=(Drop(age,200,2,True),))
            with patch.object(living_bay,'drops',return_value=()):
                living_bay.precipitate(im,2,'rain','full',sample=sample,camera=shift)
            return im
        self.assertNotEqual(rain(-.4,(0,0)),rain(-.4,(22,-14)))
        self.assertEqual(rain(.08,(0,0)),rain(.08,(22,-14)))
