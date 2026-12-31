import json
from datetime import datetime,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import ambient
import bay_area_weather as app
import departure
import golden_window
import units
from california import SETTINGS, SF, Options, Weather
from desktop_controls import Controls
from weather_hint import describe

KEYS=[key for key,_ in SETTINGS]
CELSIUS,CLOCK=KEYS.index('celsius'),KEYS.index('clock24')


class UnitsTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(units.use,Options())
        units.use(Options())
        self.now=datetime(2026,12,21,15,5,tzinfo=SF)

    def test_formats(self):
        midnight,noon=(self.now.replace(hour=h) for h in (0,12))
        self.assertEqual([units.clock(t) for t in (midnight,noon,self.now)],['12:05 AM','12:05 PM','3:05 PM'])
        self.assertEqual((units.degrees(68.7),units.degrees(32,unit=True),units.hour(0)),('69°','32°F','12 AM'))
        units.use(Options(celsius=True,clock24=True))
        self.assertEqual([units.clock(t) for t in (midnight,noon,self.now)],['00:05','12:05','15:05'])
        self.assertEqual((units.degrees(68.7),units.degrees(32,unit=True),units.degrees(31.5)),('20°','0°C','0°'))
        self.assertEqual((units.hour(0),units.hour(15)),('00:00','15:00'))

    def test_saved_settings(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'settings.json'
            path.write_text(json.dumps(dict(interval=15,celsius='yes')))
            opt=Options.load(path)
            self.assertEqual((opt.interval,opt.celsius,opt.clock24),(15,False,False))
            opt.toggle(CELSIUS);opt.toggle(CLOCK,-1)
            opt.save(path)
            opt=Options.load(path)
            self.assertEqual((opt.celsius,opt.clock24),(True,True))

    def test_menu_edits_apply_to_cached_pages(self):
        state=app.State(weather=Weather(68.7,0,True,self.now,{self.now.date():(70,50)},
                                        hourly=((self.now+timedelta(hours=1),66,'sun',5),)))
        ui=Controls(state,20,0)
        def frame(page):
            ui.page=page
            return app.panel_frame(ui,self.now,state.weather,0).tobytes()
        def wallpaper():
            return app.render(self.now.date(),0,state.weather,minute=self.now.timetz(),options=state.options).tobytes()
        before=frame('forecast'),wallpaper()
        for index in (CELSIUS,CLOCK):
            ui.page,ui.selected='settings',index
            menu=frame('settings')
            with patch.object(Options,'save') as save:
                revision=state.revision
                ui.handle(2,self.now,1.)
                save.assert_called_once()
            # The arrival hint is cached by revision and contains a temperature.
            self.assertGreater(state.revision,revision)
            self.assertNotEqual(frame('settings'),menu)
            after=frame('forecast'),wallpaper()
            self.assertTrue(all(a!=b for a,b in zip(before,after)))
            before=after

    def test_hints_use_display_units_not_weather_thresholds(self):
        from dataclasses import replace
        from outlook import Outlook
        at=self.now.replace(minute=0)
        w=Weather(68,0,True,at,{},hourly=((at+timedelta(hours=1),59,'sun',0),))
        state=app.State(weather=w)
        self.assertEqual(state.weather_hint(at,w),'Falling ~9° by 4 PM')
        state.options.celsius=state.options.clock24=True
        self.assertEqual(state.weather_hint(at,w),'Falling ~5° by 16:00')
        later=replace(w,hourly=((at+timedelta(hours=6),68,'rain',90),))
        self.assertEqual(describe(at,later),'Rain at 21:00')
        rain=Outlook(periods=((at.timestamp()+900,0,False),(at.timestamp()+1800,1,False)))
        self.assertEqual(describe(at,w,rain),'Rain in 15 min')

    def test_parallel_scene_warmup_does_not_change_live_text_or_shading(self):
        from concurrent.futures import ThreadPoolExecutor
        from wallpaper import text_layers, text_transmission
        from living_bay import ink_masks
        args=(self.now,(68,'Sunny','sun',(75,46),'SF'),'Pacifica',3,20,'full',None)
        def masks():
            ink=text_layers(*args)[0]
            self.assertIsNone(ink.crop((0,0,400,18)).getbbox())
            return ink.tobytes(),text_transmission(*args).tobytes(),ink_masks(*args)[0].tobytes()
        def warm():
            units.use(Options(celsius=True,clock24=True))
            return masks()
        before=masks()
        with ThreadPoolExecutor(max_workers=1) as pool:
            metric=pool.submit(warm).result()
        self.assertTrue(all(a!=b for a,b in zip(before,metric)))
        self.assertEqual(masks(),before)
        self.assertEqual(warm(),metric)
        units.use(None)
        self.assertEqual(masks(),before)

    def test_replay_and_destination_caption(self):
        import day_replay, destinations, travel
        from dataclasses import replace
        from PIL import Image
        w=Weather(68,0,True,self.now,{})
        options=Options(celsius=True,clock24=True,destination=True,collection='India')
        later=replace(w,fetched=self.now+timedelta(minutes=10))
        reel=day_replay.Reel(0,0,None,(w,later),(0.,600.))
        with patch.object(day_replay,'_caption',wraps=day_replay._caption) as caption:
            reel.frame(0,options,lambda *a,**k:Image.new('1',(400,240)))
            self.assertEqual(caption.call_args.args[:2],('15:05','20°'))
        v=travel.collection('India',None)[3]
        there=replace(w,station=destinations.station(v.key),temperature=86)
        layers=app.atlas.Layers(there,travel=v,destination=True)
        plane=app.render(self.now.date(),0,w,minute=self.now.timetz(),options=options,
                         layers=layers,split=True)
        self.assertTrue(plane.name.endswith(' 30°'))
        self.assertEqual((plane.hud_time,plane.reading[0]),(self.now,68))

    def test_replay_hint_is_independent_of_last_setting(self):
        ui=Controls(app.State(),20,0)
        ui.page,ui.selected='settings',KEYS.index('day_replay')
        def footer():
            return app.panel_frame(ui,self.now,None,0).crop((110,185,298,210))
        off=footer()
        ui.options.clock24=True
        self.assertEqual(off,footer())
        ui.options.day_replay=True
        self.assertNotEqual(off,footer())

    def test_sound_demo_stays_on_sound_pages(self):
        ui=Controls(app.State(),20,0)
        ui.page,ui.selected='settings',CELSIUS
        ui.handle(4,self.now,1.)
        self.assertEqual((ui.page,ui.toast),('settings',None))

    def test_text_in_other_pages(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'room.json'
            path.write_text(json.dumps(dict(timestamp=self.now.isoformat(),fahrenheit=70)))
            self.assertEqual(ambient.read_room(self.now,path),'Room 70°F')
            units.use(Options(celsius=True,clock24=True))
            self.assertEqual(ambient.read_room(self.now,path),'Room 21°C')
        self.assertEqual(golden_window._clock(self.now.replace(minute=0).timestamp()),'15:00')
        rising=Weather(50,0,True,self.now,{},hourly=((self.now+timedelta(hours=1),59,'sun',0),))
        units.use(Options())
        self.assertRegex(describe(self.now,rising),r'^Rising ~9° by \d+ [AP]M$')
        units.use(Options(celsius=True,clock24=True))
        self.assertRegex(describe(self.now,rising),r'^Rising ~5° by \d\d:00$')
        frames=[]
        for clock24 in (False,True):
            units.use(Options(clock24=clock24))
            frames.append(departure.editor(departure.Plan(hour=17,rule=2),self.now,0).tobytes())
        self.assertNotEqual(*frames)


if __name__ == '__main__':
    unittest.main()
