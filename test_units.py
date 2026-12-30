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
