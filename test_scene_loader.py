"""Cold-swipe, pre-HUD and panorama integration checks, without a display."""
import asyncio
from datetime import datetime
import sys
from threading import Event
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw

import bay_area_weather as app
from california import Options, SF, Weather
import cloud_volume
import living_bay
import panorama
from rainfall import RAIN_SAMPLES, field
from scene_loader import SceneLoader
from wallpaper_motion import Transition
from weather_atlas import Layers
from weather_story import Passage


class Loading(IsolatedAsyncioTestCase):
    def setUp(self):
        self.loader = SceneLoader()
        self.stop = Event()
        self.entered = Event()
        self.calls = []
        self.base = Image.new('L',(400,240),20)
        ImageDraw.Draw(self.base).rectangle((66,13,279,233),248)
        self.cut = Transition()
        self.sky = ('cloud','morning',0)
        self.cut.show(self.base,0,self.sky,0)
        self.options = Options()
        self.addAsyncCleanup(self.loader.close)
        self.addCleanup(self.stop.set)

    def build(self,render,args,previous,target,sign,conditions):
        self.calls.append((target,args[10]))
        self.entered.set()
        if not self.stop.wait(3):
            raise TimeoutError('worker was not released')

    def request(self,target,when):
        return self.loader.waiting(self.cut,target,self.sky,when,None,(None,)*10+(self.options,))

    async def test_cold_build_does_not_block_motion_or_queue_swipes(self):
        with patch('scene_loader._warm',side_effect=self.build):
            quantum=sys.getswitchinterval()
            self.assertTrue(self.request(7,1.))
            self.assertTrue(await asyncio.to_thread(self.entered.wait,1))
            self.assertNotEqual(self.base,self.cut.last)
            first=self.cut.last
            self.options.traffic=False
            self.assertTrue(self.request(8,1.05))
            self.assertNotEqual(first,self.cut.last)
            self.assertTrue(self.request(9,1.1))
            self.assertEqual(self.cut.scene,0)
            self.assertEqual(len(self.calls),1)
            self.assertTrue(self.calls[0][1].traffic)
            self.stop.set()
            await self.loader.job
            self.assertTrue(self.request(9,1.15))
            await self.loader.job
            self.assertFalse(self.request(9,1.2))
            self.assertEqual([i for i,_ in self.calls],[7,9])
            self.assertAlmostEqual(sys.getswitchinterval(),quantum,places=5)
            self.assertIsNone(self.loader.job)

    async def test_reverse_before_reveal_eases_home(self):
        with patch('scene_loader._warm',side_effect=self.build):
            self.request(5,1.)
            self.request(5,1.06)
            pushed=self.cut.last
            self.cut.direction=-1
            self.assertFalse(self.request(0,1.1))
            self.assertEqual(self.cut.show(self.base,0,self.sky,1.1),pushed)
            self.assertEqual(self.cut.show(self.base,0,self.sky,1.3),self.base)
            self.stop.set()
            await self.loader.close()
            self.assertIsNone(self.loader.job)

    async def test_visibility_reset_discards_inflight_result(self):
        with patch('scene_loader._warm',side_effect=self.build):
            self.request(7,2.)
            self.assertTrue(await asyncio.to_thread(self.entered.wait,1))
            self.loader.reset()
            self.stop.set()
            await self.loader.job
            self.assertIsNone(self.loader.key)
            self.assertTrue(self.request(7,3.))
            await self.loader.job
            self.assertEqual(len(self.calls),2)


class Composite(TestCase):
    def test_screen_once_after_cut_and_keep_rain_and_hud_stationary(self):
        at=datetime(2026,12,15,13,5,tzinfo=SF)
        w=Weather(56,63,True,at,{},rain=2.,wind=8.)
        drops=field(4.,RAIN_SAMPLES[1])
        for mode in ('full','minimal','idle','photo'):
            opts=dict(minute=at.timetz(),mode=mode,phase=4.,options=Options(),tilt=(-19,6),
                      layers=Layers(w,wall=at),exposure=drops)
            plane=app.render(at.date(),0,w,split=True,**opts)
            original=plane.art.copy()
            self.assertEqual(plane.art.mode,'L')
            frame=plane.finish(plane.art,4.,drops)
            self.assertEqual(frame,app.render(at.date(),0,w,**opts))
            self.assertEqual((frame.mode,len(frame.tobytes())),('1',12000))
            newer=field(4.08,RAIN_SAMPLES[1])
            with patch('living_bay.precipitate',wraps=living_bay.precipitate) as rain:
                mid=plane.finish(ImageChops.invert(plane.art),4.08,newer)
                self.assertIs(rain.call_args.args[6],newer)
                self.assertEqual(rain.call_count,1)
            self.assertEqual(original,plane.art)
            if mode!='photo':
                _,edge=living_bay.text_layers(plane.hud_time,plane.reading,plane.name,0,20,mode,None)
                self.assertIsNone(ImageChops.logical_and(edge.convert('1'),ImageChops.logical_xor(mid,frame)).getbbox())

    def test_both_sides_sample_identical_overlapping_clouds(self):
        for kind in ('partly','cloud','rain','sun'):
            for wind in (-1.,1.):
                def sample(offset):
                    im=Image.new('L',(400,240),120)
                    cloud_volume.sky(im,0,kind,False,13.786,None,'morning',wind,
                                     Passage(cloud=.55,arriving=.82),0,offset=offset)
                    return im
                a=sample(0)
                self.assertEqual(a.crop((0,0,226,240)),sample(-174).crop((174,0,400,240)))
                self.assertEqual(a.crop((174,0,400,240)),sample(174).crop((0,0,226,240)))

    def test_napa_winter_trellises_reach_both_edges(self):
        for right in (True,False):
            ink,mask=panorama._plantings('napa',right,False,12,3)
            self.assertGreater(mask.crop((2,142,158,215)).getextrema()[0],200)
            self.assertEqual(ink.crop((2,142,158,215)).getextrema()[0],0)
            self.assertNotEqual(mask,panorama._plantings('napa',right,False,6,1)[1])
