"""Offline regression tests for the California cameo layer and its clock."""
from datetime import datetime, timedelta
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops

from california import SF, Options, Weather
import rare_events as events


DAY = datetime(2026,7,4,tzinfo=SF)
# Scene, example progress, ink bounds (before camera), required preference.
CASES = {
    'whale': (17,.63,(300,145,400,186),'wildlife'),
    'dolphins': (3,.2,(0,140,151,181),'wildlife'),
    'meteor': (10,.49,(160,4,275,47),None),
    'rainbow': (11,.5,(243,99,355,153),'effects'),
    'flock': (13,.43,(50,0,300,153),'wildlife'),
    'balloon': (18,.4,(238,0,300,90),'traffic'),
    'helicopter': (0,.56,(145,20,254,87),'traffic'),
    'deer': (5,.33,(65,95,219,155),'wildlife'),
    'ship': (14,.5,(75,145,325,182),'traffic'),
    'fireworks': (16,.42,(171,12,284,94),'seasonal'),
}


def sample(name, age=None):
    index,default,_,_ = CASES[name]
    for offset in range(7):
        day = DAY+timedelta(days=offset)
        for s in events.schedule(index,day.date()):
            if s.name == name:
                return day+timedelta(seconds=s.start+s.duration*(default if age is None else age))
    raise AssertionError('missing '+name)


def frame(name, wall=None, *, t=7, weather=None, kind=None, night=None, tilt=(0,0), **prefs):
    index = CASES[name][0]
    wall = wall or sample(name)
    if night is None:
        night = name in ('fireworks','meteor')
    kind = kind or ('fog' if name == 'ship' else 'moon' if night else 'sun')
    im = Image.new('L',(400,240),80)
    base = im.copy()
    events.draw(im,index,wall.replace(second=0,microsecond=0),t,night,kind,weather,
                Options(**prefs),tilt,wall=wall)
    return ImageChops.difference(im,base)


class ScheduleTests(unittest.TestCase):
    def test_every_original_scene_sparse_varied_repeatable(self):
        for index in range(20):
            days = [events.schedule(index,DAY.date()+timedelta(days=i)) for i in range(8)]
            self.assertGreater(len(set(days)),5)
            events.schedule.cache_clear()
            self.assertEqual(days[0],events.schedule(index,DAY.date()))
            for shots in days:
                self.assertLess(sum(s.duration for s in shots),864)  # under 1% even before weather
                for shot in shots:
                    self.assertGreater(shot.start,0)
                    self.assertLess(shot.start+shot.duration,86400)
        for index in (-1,20,64):
            self.assertFalse(events.schedule(index,DAY.date()))

    def test_dates_and_local_windows(self):
        for day in (DAY,DAY.replace(month=12,day=31),DAY.replace(month=1,day=1)):
            bursts = [s.start/3600 for s in events.schedule(16,day.date()) if s.name=='fireworks']
            self.assertTrue(bursts)
            lo,hi = {7:(21.25,22),12:(23.75,24),1:(0,.25)}[day.month]
            self.assertTrue(all(lo < h < hi for h in bursts))
        for i in range(20):
            for s in events.schedule(i,DAY.replace(day=5).date()):
                self.assertNotEqual(s.name,'fireworks')
                h = s.start/3600
                if s.name == 'balloon':
                    self.assertTrue(6 < h < 11)
                if s.name == 'deer':
                    self.assertTrue(6 < h < 9 or 16 < h < 20)

    def test_seek_resume_and_clock_precision(self):
        for name in CASES:
            with self.subTest(name=name):
                wall = sample(name)
                first = frame(name,wall,t=0)
                later = frame(name,sample(name,.74),t=24)
                self.assertNotEqual(first.tobytes(),later.tobytes())
                self.assertEqual(first.tobytes(),frame(name,wall,t=14401).tobytes())
                self.assertIsNone(frame(name,wall.replace(fold=1)).getbbox())
                self.assertIsNone(frame(name,wall.replace(hour=11,minute=0,second=0,microsecond=0)).getbbox())
        now = sample('meteor')
        plate = Image.new('L',(400,240),80)
        events.draw(plate,10,now,15,True,'moon',None,Options(),(0,0))
        self.assertEqual(ImageChops.difference(plate,Image.new('L',plate.size,80)).tobytes(),
                         frame('meteor').tobytes())

    def test_gates(self):
        for name,(_,_,_,pref) in CASES.items():
            with self.subTest(name=name):
                self.assertIsNone(frame(name,rare_moments=False).getbbox())
                if pref:
                    self.assertIsNone(frame(name,**{pref:False}).getbbox())
                self.assertIsNone(frame(name,night=name not in ('fireworks','meteor')).getbbox())
                for kind in ('rain','storm','snow'):
                    self.assertIsNone(frame(name,kind=kind).getbbox())
                if name != 'ship':
                    self.assertIsNone(frame(name,kind='fog').getbbox())
        self.assertIsNone(frame('ship',kind='cloud').getbbox())
        self.assertIsNotNone(frame('ship',kind='cloud',weather=Weather(58,3,True,DAY,{},fog=.8)).getbbox())
        for name in ('balloon','rainbow','meteor'):
            self.assertIsNone(frame(name,kind='cloud').getbbox())
        self.assertIsNone(frame('balloon',weather=Weather(60,0,True,DAY,{},speed=24)).getbbox())


class ArtTests(unittest.TestCase):
    def test_small_localized_ink_no_whole_frame_pulse(self):
        for name,(_,_,bounds,_) in CASES.items():
            with self.subTest(name=name):
                diff = frame(name)
                self.assertIsNotNone(diff.getbbox())
                self.assertLess(sum(diff.histogram()[1:]),1500)
                diff.paste(0,bounds)
                self.assertIsNone(diff.getbbox())

    def test_behind_bridge_and_aligned_with_stars(self):
        from bridge_art import bridge
        wall = sample('helicopter',.39)
        diff = frame('helicopter',wall)
        self.assertTrue(diff.getbbox())
        self.assertFalse(ImageChops.multiply(diff,bridge()[1]).getbbox())
        a,b = frame('meteor'),frame('meteor',tilt=(10,-10))
        self.assertEqual(b.tobytes(),ImageChops.offset(a,-8,6).tobytes())

    def test_shot_on_screen_in_actual_compositor(self):
        for name in CASES:
            with self.subTest(name=name):
                preview = events.preview(name)
                self.assertEqual(preview.mode,'1')
                with patch.object(events,'draw'):
                    plain = events.preview(name)
                self.assertNotEqual(plain.tobytes(),preview.tobytes())


if __name__ == '__main__':
    unittest.main()
