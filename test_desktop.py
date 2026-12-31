import json
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import ambient
import bay_area_weather as app
import daily_motion
import gallery
import outlook
from california import Options, SF, SETTINGS, Weather
from desktop_controls import Controls


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,8,0,tzinfo=SF)
        self.state=app.State()
        self.ui=Controls(self.state,20,0)
        self.opt=self.state.options

    def key(self,code,t=1.):
        self.ui.handle(code,self.now,t)

    def test_migration_and_validation(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'settings.json'
            path.write_text(json.dumps(dict(hourly=True,mountain=True,seasonal=False,dim=False,
                                             bed=-1,wake=True,interval=77,traffic='no',
                                             favorites=[2,1,1,False,20,None])))
            o=Options.load(path)
            self.assertEqual(o.values()[:4],(60,True,False,False))
            self.assertEqual((o.favorites,o.bed,o.wake,o.traffic),((1,2),22,7,True))
            o.save(path)
            self.assertEqual(Options.load(path),o)
            path.write_text('[]')
            self.assertEqual(Options.load(path),Options())

    def test_rotation_and_manual_reset(self):
        self.assertEqual(self.ui.schedule(self.now),0)
        self.key(8)
        self.assertEqual(self.ui.schedule(self.now),19)
        self.assertEqual(self.ui.schedule(self.now+timedelta(days=1)),1)
        for step in (1440,60,15,5):
            o=Options(interval=step,shuffle=True,favorites=(2,5,7),favorites_only=True)
            start=self.now.replace(hour=0)
            tick=o.scheduled(start,20)[0]
            start-=timedelta(minutes=step*(tick%3))
            run=[o.scheduled(start+timedelta(minutes=i*step),20)[1] for i in range(3)]
            self.assertEqual(sorted(run),[2,5,7])
            self.assertEqual(o.scheduled(start,20)[1],run[0])
        self.assertIn(Options(favorites_only=True,favorites=(17,)).scheduled(self.now,7)[1],range(7))

    def test_gallery_gestures(self):
        self.key(1,0); self.key(2,.8)
        self.assertEqual(self.ui.page,'gallery')
        self.key(8)
        with patch.object(Options,'save') as persist:
            self.key(5)
            persist.assert_called_once()
        self.assertEqual(self.opt.favorites,(19,))
        self.key(2)
        self.assertIsNone(self.ui.page)
        self.assertEqual(self.ui.schedule(self.now),19)
        self.key(10); self.key(9); self.key(5)
        self.assertEqual((self.ui.page,self.ui.cursor),('gallery',0))
        self.key(9)
        self.opt.favorites_only=True
        self.opt.star(19)
        self.assertFalse(self.opt.favorites_only)

    def test_native_pages_and_atlas_immutability(self):
        for i in range(20):
            im=gallery.render(i,(i,),app.NAMES)
            before=im.tobytes()
            im.paste(0,(0,0,400,240))
            self.assertEqual(gallery.render(i,(i,),app.NAMES).tobytes(),before)
        for page in ('week','forecast','gallery','settings'):
            self.ui.page=page
            for index in range(len(SETTINGS) if page=='settings' else 1):
                self.ui.selected=index
                frame=app.panel_frame(self.ui,self.now,None,0)
                self.assertEqual((frame.size,frame.mode),((400,240),'1'))
                self.assertIsNone(frame.crop((0,215,400,240)).getbbox())

    def test_alert_expiry_and_air_data(self):
        notice=outlook.Notice('Wind','Wind','Minor',None,self.now+timedelta(minutes=5),'')
        self.state.outlooks[0]=outlook.Outlook(aqi=89,notices=(notice,))
        self.state.outlook_times[0]=self.now.timestamp()
        self.state.weather=Weather(51,61,True,self.now,{})
        self.assertEqual(self.state.live(self.now).aqi,89)
        self.assertIsNone(self.state.weather.aqi)
        self.key(9);self.key(8)
        self.assertEqual(self.ui.page,'alerts')
        self.key(8)
        self.assertEqual(self.ui.page,'week')
        self.assertFalse(self.state.outlook(self.now+timedelta(minutes=6)).alerts)
        self.assertIsNone(self.state.live(self.now+timedelta(minutes=31)).aqi)
        self.assertIsNone(self.state.live(self.now+timedelta(minutes=91)))

    def test_demo_and_immersive(self):
        self.opt.immersive=True
        self.assertEqual(self.ui.fade(30.5),15)
        self.key(9,32)
        self.assertIsNone(self.ui.page)
        self.key(4,33)
        self.assertEqual(self.ui.page,'preview')
        self.key(2,33.3); self.key(8,34)
        self.assertEqual(self.state.demo,7)
        self.assertEqual(self.ui.fade(70),0)
        self.key(7,35)
        self.assertEqual(self.state.demo,0)
        self.key(4,36)
        self.assertIsNone(self.state.demo)
        self.key(4,37); self.key(9,38)
        self.assertIsNone(self.state.demo)
        self.assertIsNone(self.ui.page)
        self.assertEqual(self.ui.fade(70),30)

    def test_idle_hides_only_scene_counter(self):
        from wallpaper import text_layers
        from PIL import ImageChops
        self.ui.motion(False,(0,0),1)
        self.assertEqual(self.ui.fade(32),30)
        when=self.now
        w=Weather(53,0,True,when,{when.date():(56,43)})
        ink,edge=text_layers(when,(53,'Sunny','sun',(56,43),'SF'),app.NAMES[1],1,20,'idle',None)
        self.assertTrue(ink.crop((0,0,160,55)).getbbox())
        self.assertTrue(ink.crop((270,0,400,80)).getbbox())
        self.assertTrue(ink.crop((0,58,160,80)).getbbox())
        self.assertTrue(ink.crop((35,180,245,210)).getbbox())
        self.assertIsNone(ink.crop((260,180,400,210)).getbbox())
        full,_=text_layers(when,(53,'Sunny','sun',(56,43),'SF'),app.NAMES[1],1,20,'full',None)
        changed=ImageChops.difference(full,ink).getbbox()
        self.assertGreaterEqual(changed[0],260)
        self.assertGreaterEqual(changed[1],180)
        for step in (0,15,30):
            frame=app.render(when.date(),1,w,minute=when.time(),phase=3,
                             mode='idle' if step==30 else 'full',fade=step)
            self.assertIsNone(ImageChops.subtract(ink,frame.convert('L')).getbbox())
        self.ui.motion(True,(2,1),33)
        self.assertEqual(self.ui.fade(33),0)

    def test_conditions_and_layers(self):
        self.assertGreater(daily_motion.flow(self.now),daily_motion.flow(self.now.replace(hour=3)))
        w=Weather(30,61,True,self.now,{},wind=-28,speed=44,rain=3,visibility=900,aqi=120,wet=1.)
        def render(i,**kw):
            return app.render(self.now.date(),i,w,minute=self.now.time(),phase=16.75,**kw).tobytes()
        self.assertNotEqual(render(0,tide=1.),render(0,tide=-1.))
        self.assertNotEqual(render(7),render(7,options=Options(effects=False)))
        self.assertNotEqual(render(7),render(7,fade=14))
        opts=Options(cinematic=True,wildlife=False,traffic=False)
        for i in range(20):
            self.assertEqual(len(render(i,options=opts)),12000)

    def test_vertical_and_diagonal_camera(self):
        from PIL import Image
        flat = Image.new('L',(400,240),177)
        for dy in (-14,14):
            self.assertEqual(ambient.pitch_camera(flat,dy).getextrema(),(177,177))
        self.ui.motion(True,(5.2,-8.1),32)
        self.assertEqual(self.ui.shift,(5,-8))
        self.opt.tilt=False
        self.ui.motion(True,(-7,8),33)
        self.assertEqual(self.ui.shift,(0,0))
        self.opt.tilt=True
        w=Weather(60,0,True,self.now,{})
        for i in range(20):
            def view(shift):
                f=app.render(self.now.date(),i,w,minute=self.now.time(),phase=5,tilt=shift)
                self.assertEqual(len(f.tobytes()),12000)
                return f.crop((0,0,400,215)).tobytes()
            self.assertEqual(view(0),view((0,0)))
            self.assertEqual(len({view((0,14)),view((0,-14)),view((22,14)),view((-22,-14))}),4)

    def test_bedtime_and_external_room(self):
        self.assertTrue(self.opt.bedtime(22) and self.opt.bedtime(6))
        self.assertFalse(self.opt.bedtime(7))
        self.assertEqual(ambient.light_level(self.opt,self.now,self.now,True),20)
        self.state.battery_low=True
        self.assertTrue(self.state.low_power)
        self.opt.saver=False
        self.assertFalse(self.state.low_power)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'room.json'
            self.assertEqual(ambient.read_room(self.now,path),'')
            path.write_text(json.dumps(dict(timestamp=self.now.isoformat(),fahrenheit=68.4)))
            self.assertEqual(ambient.read_room(self.now,path),'Room 68°F')
            self.assertEqual(ambient.read_room(self.now+timedelta(minutes=16),path),'')
