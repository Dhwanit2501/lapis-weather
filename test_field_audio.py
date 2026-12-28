"""Offline checks for recorded clips, weather transitions and the 60s picker."""
from array import array
from dataclasses import replace
import hashlib
import json
import unittest
from unittest.mock import patch

import bay_area_weather as app
import field_audio as library
from desktop_controls import Controls
from sound_player import Mixer, BLOCK
from sound_weather import rain_weights, WeatherFX
from sound_landscape import LandscapeFX
import soundscape as sc
from test_soundscape import BASE, NOW, packet, sound
from travel import View, collection
from weather_preview import CHOICES


class LibraryTests(unittest.TestCase):
    def test_format_credits_and_approved_files(self):
        self.assertEqual(library.check_library(),20)
        for name,digest in [('rain.wav','174a634a173faa2dcc51a0571060b10f3c8da76ee42ea6b730adde590a6002a9'),
                            ('drops.wav','4d834604a4020cd24dd5fa9e09c1b94d5328a1ae1ff3f67106b36b486b40f16a')]:
            self.assertEqual(hashlib.sha256((library.ROOT/name).read_bytes()).hexdigest(),digest)
        credits=' '.join(p.read_text() for p in library.ROOT.glob('*.md'))
        for path in library.ROOT.glob('*.wav'):
            with self.subTest(file=path.name):
                self.assertIn(path.name,credits)
                data=library.pcm(path.name)
                self.assertTrue(data.readonly)
                self.assertIs(data,library.pcm(path.name))
                if path.name.startswith(('nature_','rain')):
                    self.assertGreaterEqual(len(data),30*library.RATE)
                    # A seam should not exceed a typical short waveform change.
                    steps=[data[i+1]-data[i] for i in range(0,len(data)-1,50)]
                    typical=(sum(v*v for v in steps)/len(steps))**.5
                    self.assertLess(abs(data[0]-data[-1]),2*typical)
                elif path.name!='drops.wav':
                    self.assertLess(max(abs(data[0]),abs(data[-1])),5)
                    self.assertLess(max(map(abs,data)),16384)

    def test_no_adjacent_repeated_phrases(self):
        fx=LandscapeFX(16)
        for name in ('bird','gull'):
            last=None
            for _ in range(10):
                fx.render(BLOCK,{},[name])
                current=fx._events[0].name
                self.assertNotEqual(current,last)
                self.assertIn(current,library.family(name))
                last=current
                fx.stop_events()

    def test_constant_power_and_crossfade(self):
        for rate,file in ((.15,'rain_drizzle.wav'),(4,'rain.wav'),(10,'rain_heavy.wav')):
            self.assertEqual(rain_weights(rate,'urban'),{file:1.})
        for key in library.TEXTURE:
            for i in range(111):
                weights=rain_weights(i/10,key)
                self.assertAlmostEqual(sum(w*w for w in weights.values()),1.)
        rain=WeatherFX(32).rain
        rain.mix([0.]*BLOCK,4.)
        rain.profile='water'
        rain.mix([0.]*BLOCK,10.)
        self.assertGreater(rain.weights['rain.wav'],.90)
        self.assertLess(rain.weights['rain_water.wav'],.04)
        for _ in range(250):rain.mix([0.]*BLOCK,10.)
        self.assertNotIn('rain.wav',rain.weights)
        self.assertAlmostEqual(rain.weights['rain_water.wav'],.36,places=3)

    def test_four_profiles_and_anonymous_travel(self):
        mapped=[packet(replace(BASE,scene=i))['profile'] for i in range(20)]
        self.assertEqual(set(mapped),set(library.TEXTURE))
        self.assertEqual([mapped[i] for i in (8,5,10,18)],['urban','forest','water','open'])
        for v in collection('World',None)+(View('city:Private','Private',0,1),View('river:Private','Private',0,1)):
            cue=sc.frame(0,v,'rain','dawn',NOW,None,0,None)
            data=packet(replace(cue,source='Private'))
            self.assertIn(data['profile'],library.TEXTURE)
            self.assertNotIn('Private',json.dumps(data))


class PresentedRecovery(unittest.TestCase):
    def setUp(self):
        self.sync=sc.Conductor()
        self.seq=0

    def show(self,t,**fields):
        self.seq+=1
        self.sync.submit(self.seq,replace(BASE,phase=t,**fields))
        return self.sync.presented(self.seq,t,sound())

    def test_only_presented_showers_start_recovery(self):
        self.sync.submit(0,replace(BASE,kind='rain',rate=3))
        self.sync.dropped(0)
        self.assertFalse(self.show(0,wet=1)['dripping'])
        self.show(1,kind='storm',rate=8)
        a=self.show(2);b=self.show(15);c=self.show(26);d=self.show(32)
        self.assertTrue(a['dripping'] and b['dripping'])
        self.assertGreater(a['runoff'],b['runoff'])
        self.assertFalse(c['dripping'] or c['runoff'])
        levels=[p['levels']['surf'] for p in (a,b,c,d)]
        self.assertTrue(all(x<y for x,y in zip(levels,levels[1:])))
        self.assertFalse(d['calls'])
        self.assertIn('gull',self.show(38)['calls'])
        self.assertEqual(self.show(62)['levels'],packet()['levels'])

    def test_stability_restarts_without_new_drips(self):
        self.show(0,kind='rain',rate=.2)
        self.show(31,speed=33)
        self.assertFalse(self.show(41)['calls'])
        self.assertFalse(self.show(55)['dripping'])
        self.assertIn('gull',self.show(68)['calls'])
        self.show(69,kind='rain',rate=.5)
        self.assertTrue(self.show(70)['dripping'])
        night=dict(scene=18,period='night',kind='moon')
        self.assertNotIn('crickets',self.show(100,**night)['levels'])
        self.assertGreater(self.show(112,**night)['levels']['crickets'],0.)

    def test_preview_and_station_are_isolated(self):
        self.show(1,kind='rain',rate=5,demo=True)
        self.assertFalse(self.show(2)['dripping'])
        self.show(3,kind='rain',rate=5,source=2)
        self.assertIn('gull',self.show(4,source=4)['calls'])
        self.show(5,kind='rain',rate=5,source=4)
        self.show(6,kind='unknown',source=4)
        self.assertFalse(self.show(7,source=4)['dripping'])

    def test_time_of_day_and_real_silence(self):
        dawn=packet(replace(BASE,period='dawn'))
        self.assertLess(dawn['calls']['gull'],packet()['calls']['gull']/4)
        self.assertGreater(packet()['levels']['surf'],packet(replace(BASE,period='night',hour=1))['levels']['surf']*2)
        m=Mixer(7);m.update(packet(replace(BASE,speed=0,scene=18)),0)
        self.assertTrue(all(not any(m.render(i*.02)) for i in range(60)))
        self.assertGreater(m.next_call['bird'],10.)

    def test_foreground_spacing_and_thunder_duck(self):
        m=Mixer(14);m.update(packet(replace(BASE,scene=8),city_audio=True),0.)
        m.next_call.update(bird=0,car=0,bell=0)
        m.render(0.)
        self.assertEqual(len(m.land._events),1)
        m.update(packet(replace(BASE,kind='storm',rate=8),events=[('flash','near')],now=1.),1.)
        due=m.thunder[0][0]
        for i in range(12):m.render(due-.26+i*.02)
        self.assertLess(m.weather.duck,.65)
        self.assertFalse(m.land.busy or m.weather.thunder)
        m.render(due+.01)
        self.assertEqual(len(m.weather.thunder),1)
        m.update(packet(),due+.05)
        self.assertFalse(m.weather.thunder or m.thunder)

    def test_gain_and_headroom_at_device_setting(self):
        peaks=[]
        for volume in (0,5,100):
            m=Mixer(123)
            m.update(packet(replace(BASE,kind='storm',rate=9),events=[('flash','near')],
                            wallpaper_volume=volume,weather_volume=volume),0.)
            peaks.append(max(max(map(abs,array('h',m.render(i*.02)))) for i in range(140)))
        self.assertEqual(peaks[0],0)
        self.assertTrue(100<peaks[1]<1600)
        self.assertAlmostEqual(peaks[1]/peaks[2],.05,places=3)
        self.assertLess(peaks[2],30000)


class WeatherPicker(unittest.TestCase):
    def test_gestures_countdown_and_live_restore(self):
        live=app.Weather(62,3,True,NOW,{})
        state=app.State(live);ui=Controls(state,20,0.)
        with patch.object(app.Options,'save') as save:
            for i,code in enumerate((4,6,6,7,2)):
                ui.input(code,NOW,i+1)
            self.assertEqual(state.choice.label,'Thunderstorm')
            self.assertEqual(state.effect(6),('storm',1))
            ui.input(8,NOW,7)
            self.assertEqual(state.choice.label,'Heavy rain')
            self.assertEqual(state.sample.rate,10.)
            state.advance_preview(66.99)
            self.assertTrue(state.single_preview)
            state.advance_preview(67)
            self.assertIsNone(state.demo)
            self.assertIs(state.weather,live)
            self.assertFalse(state.single_preview)
            self.assertEqual(state.step_seconds,10)
            ui.input(4,NOW,68);ui.input(4,NOW,69);ui.input(9,NOW,70)
            self.assertIsNone(state.demo or ui.page)
            self.assertFalse(state.options.sound)
            save.assert_not_called()

    def test_choices_on_travel_and_california(self):
        state=app.State(single_preview=True)
        views=[None,app.atlas.Layers(None,travel=collection('World',None)[1])]
        for i,item in enumerate(CHOICES):
            panel=app.weather_panels.preview(i).tobytes()
            self.assertEqual(len(panel),12000)
            self.assertFalse(any(panel[211*50:]))
            state.preview_step(i,1)
            self.assertEqual(state.effect(7)[0],item.icon)
            self.assertEqual(state.visual_step,item.step)
            pictures=[app.render(NOW.date(),0,None,minute=NOW.timetz(),demo=item,
                                 phase=29.1,layers=v).tobytes() for v in views]
            self.assertNotEqual(*pictures)
            self.assertEqual(len(pictures[0]),12000)
