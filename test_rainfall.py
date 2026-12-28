"""Offline checks for the living rain field and physical light cues."""
from dataclasses import replace
from datetime import datetime
from unittest import TestCase
from PIL import Image
import bay_area_weather as app
from california import SF, Weather
from rainfall import Drop, RAIN_SAMPLES, SIZE_TEST, RainTrack, field, rate_for
from weather_effects import rain_lights
from living_bay import precipitate


class RainTests(TestCase):
    def test_same_shower_different_sizes_and_return_to_live(self):
        sizes = set()
        for n in range(800):
            a,b = (field(n/40,s) for s in SIZE_TEST)
            self.assertEqual((a.rate,a.tilt,a.wet,a.gain),(b.rate,b.tilt,b.wet,b.gain))
            self.assertEqual([(d.age,d.x,d.splash) for d in a.drops],
                             [(d.age,d.x,d.splash) for d in b.drops])
            self.assertTrue(all(d.size == 1 for d in a.drops))
            sizes.update(d.size for d in b.drops if 0 <= d.age < .025)
        self.assertEqual(sizes, {0,1,2})
        state = app.State(rain_preview=True, size_preview=True)
        for i,s in enumerate(SIZE_TEST):
            state.preview_step(i,i*20)
            self.assertEqual(state.step_count,2)
            self.assertIs(state.sample,s)
            self.assertEqual(state.effect(i*20+1),('rain',1))
        state.preview_step(2,40)
        self.assertFalse(state.rain_preview or state.size_preview)
        self.assertIsNone(state.demo)
        self.assertEqual(state.step_count,8)

    def test_mixed_sizes_default_for_live_rain_and_demos(self):
        for code in (51,61,63,65,80,95):
            w = Weather(52,code,True,datetime(2026,12,26,13,tzinfo=SF),{})
            self.assertTrue(RainTrack().update(w,0).varied)
        for profile in (*RAIN_SAMPLES, *app.DEMO_RAIN.values()):
            self.assertEqual({d.size for t in range(20) for d in field(t,profile).drops}, {0,1,2})

    def test_wind_waves_and_intensity(self):
        counts = []
        for s in RAIN_SAMPLES:
            frames = [field(i/40,s) for i in range(800)]
            counts.append(sum(0 <= d.age < .025 for f in frames for d in f.drops))
            self.assertTrue(all(f.tilt < 0 for f in frames))
            self.assertGreater(max(f.rate for f in frames),1.15*s.rate)
            self.assertLess(min(f.rate for f in frames),.85*s.rate)
        self.assertTrue(counts[0] < counts[1] < counts[2])
        self.assertEqual(field(1,s._replace(wind=0)).tilt,0)
        east,west = (field(0,s._replace(wind=w)) for w in (25,-25))
        self.assertGreater(east.tilt,0)
        self.assertTrue(all(a.x//50+b.x//50==7 for a,b in zip(east.drops,west.drops) if a.age<=0))

    def test_streaks_delayed_spray_and_fade(self):
        def pulse(size,age):
            f = field(0,SIZE_TEST[1])._replace(drops=(Drop(age,174,size,size==2),))
            return rain_lights(0,sample=f)
        peaks = [pulse(i,.15)[3][2] for i in range(3)]
        self.assertTrue(peaks[0] < peaks[1] < peaks[2] <= 171)
        self.assertEqual(pulse(0,.45)[3][2],21)
        self.assertGreater(pulse(2,.71)[3][2],21)
        self.assertEqual(pulse(2,.05)[2][2],21)
        self.assertTrue(21 < pulse(2,.225)[2][2] <= 41)
        self.assertEqual(pulse(2,.225)[1][2],21)
        frames=[]
        for size in range(3):
            image = Image.new('1',(400,240))
            f = field(0,SIZE_TEST[1])._replace(drops=(Drop(-.4,174,size,False),))
            precipitate(image,0,'rain','full',rate=f.rate,sample=f)
            frames.append(image.tobytes())
        self.assertEqual(len(set(frames)),3)

    def test_smoothing_wetness_and_station_reset(self):
        w = Weather(54,51,True,datetime(2026,12,26,13,tzinfo=SF),{},wind=1,rain=.15)
        track=RainTrack()
        p=track.update(w,100)
        self.assertTrue(p.varied)
        heavy=replace(w,code=65,rain=10,wind=-20)
        f=field(100,p,track.wet,track.arrivals)
        mid=track.update(heavy,100.1)
        self.assertTrue(.15 < mid.rate < 10)
        f2=field(100.1,mid,track.wet,track.arrivals)
        for d in f.drops:
            if -.8<d.age<0:
                self.assertTrue(any(abs(d.age+.1-e.age)<1e-6 and d.x==e.x for e in f2.drops))
        self.assertGreater(track.update(heavy,150).rate,9.9)
        self.assertGreater(track.wet,.65)
        wet=track.wet
        dry=replace(w,code=0,rain=0.)
        self.assertIsNone(track.update(dry,300))
        self.assertTrue(0 < track.wet < wet)
        track.update(replace(dry,station=10),301)
        self.assertEqual(track.wet,0)
        self.assertEqual(rate_for(replace(heavy,rain=None)),10.)
        self.assertIsNone(track.update(replace(heavy,code=71),310))

    def test_color_and_no_rapid_peaks(self):
        f=field(.1,SIZE_TEST[1])._replace(drops=(Drop(.15,130,2,True),))
        colors = {tuple(rain_lights(.1,sample=f,period=p)[2]) for p in
                  ('morning','afternoon','sunset','night')}
        self.assertEqual(len(colors),4)
        self.assertTrue(all(b>g>r for r,g,b in colors))
        for sample in SIZE_TEST:
            prev = rain_lights(-.025,sample=sample)
            for i in range(800):
                frame=rain_lights(i/40,sample=sample)
                self.assertLessEqual(max(abs(a[2]-b[2]) for a,b in zip(frame,prev)),38)
                prev=frame
