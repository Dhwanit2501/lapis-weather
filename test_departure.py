from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import bay_area_weather as app
from california import SF, Options
import departure as dep
from desktop_controls import Controls


class DepartureTests(TestCase):
    def setUp(self):
        self.now=datetime(2026,12,22,8,0,tzinfo=SF)
        self.state=app.State()
        self.ui=Controls(self.state,20,0)

    def keys(self,*codes):
        for code in codes:
            self.ui.handle(code,self.now,5)

    def test_local_plan_navigation(self):
        self.keys(9,6,8)
        self.assertEqual((self.ui.page,self.ui.activity),('golden',5))
        self.keys(7,6,2,7,6,7)
        self.assertEqual(self.ui.page,'edit_trip')
        self.assertEqual((self.ui.draft.hour,self.ui.draft.minute),(10,5))
        self.keys(9)
        self.assertEqual(self.state.plan,dep.Plan())
        self.keys(2,6,6,7,6,8,6,7,6,7)
        with patch.object(dep.Plan,'save') as save:
            self.keys(2)
            save.assert_called_once()
        self.assertEqual(self.state.plan,dep.Plan(rule=2,travel=35,buffer=5,station=10))
        self.assertTrue(self.state.trip_refresh.is_set())
        self.assertEqual(self.ui.page,'trip')
        self.keys(5,5,9)
        self.assertIsNone(self.ui.page)

    def test_one_shot_and_storage(self):
        p=dep.Plan(rule=1).committed(self.now)
        trip=p.next_trip(self.now)
        self.assertEqual(trip.leave,self.now.replace(minute=20))
        self.assertEqual(trip.minutes(self.now),20)
        self.assertTrue(trip.cue(self.now))
        self.assertFalse(trip.cue(self.now,15))
        self.assertIsNone(p.next_trip(self.now.replace(minute=25)))
        self.assertIsNone(p.next_trip(self.now+timedelta(days=1)))
        with TemporaryDirectory() as d:
            file=Path(d)/'p.json'
            p.save(file)
            self.assertEqual(dep.Plan.load(file),p)
            for bad in ('[]','{}','{"rule":1}','{"rule":2,"station":99}','{"travel":true}','{"rule":4}'):
                file.write_text(bad)
                self.assertEqual(dep.Plan.load(file),dep.Plan())

    def test_weekend_and_overnight(self):
        fri=self.now.replace(day=25,hour=15)
        p=dep.Plan(rule=2,hour=0,minute=15)
        trip=p.next_trip(fri)
        self.assertEqual(trip.arrive.weekday(),0)
        self.assertEqual(trip.leave.strftime('%a %H:%M'),'Sun 23:35')
        self.assertEqual(trip, p.next_trip(trip.leave+timedelta(minutes=2)))
        self.assertEqual(dep.Plan(rule=1).committed(fri).once,'2026-12-26')

    def test_dst_and_elapsed_time(self):
        p=dep.Plan(rule=3,hour=2,minute=30)
        for m,d in ((3,8),(11,1)):
            trip=p.next_trip(datetime(2026,m,d,0,tzinfo=SF))
            self.assertEqual(trip.arrive.timestamp()-trip.leave.timestamp(),2400)
            if m==3:
                self.assertEqual(trip.arrive.strftime('%H:%M'),'03:00')
        p=dep.Plan(rule=3,hour=1,minute=30)
        self.assertEqual(p.next_trip(datetime(2026,11,1,0,tzinfo=SF)).arrive.fold,0)

    def test_trip_lights_and_screen(self):
        trip=dep.Plan(rule=3).next_trip(self.now)
        base=[[2,3,4]]*8
        first=dep.led_cue(base,trip,trip.leave-timedelta(minutes=30))
        last=dep.led_cue(base,trip,trip.leave)
        self.assertEqual(first[1:7],base[1:7])
        self.assertGreater(first[0][1],first[0][0])
        self.assertGreater(last[0][0],last[0][1])
        self.assertEqual(base,dep.led_cue(base,trip,trip.leave+timedelta(minutes=5)))
        p=dep.Plan(rule=3,station=11)
        for im in [dep.editor(p,self.now,r) for r in range(6)]+[dep.status(p,self.now,'')]:
            self.assertEqual((im.mode,len(im.tobytes())),('1',12000))
            self.assertLessEqual(im.getbbox()[3],215)

    def test_lift_fade_and_stale_data(self):
        ui=self.ui
        self.assertEqual(ui.fade(40),0) # no IMU: retain clock
        ui.motion(False,(0,0),1)
        self.assertEqual(ui.fade(40),30)
        ui.motion(True,(-4.8,3.6),41)
        self.assertEqual((ui.fade(50),ui.shift),(0,(-5,4)))
        ui.motion(False,(0,0),51)
        self.assertEqual(ui.fade(54.5),15)
        ui.stop_motion(56)
        self.assertEqual((ui.fade(120),ui.shift),(0,(0,0)))
        self.state.windows[0]=(self.now.timestamp(),'test')
        self.assertEqual(self.state.window_data(0,self.now),'test')
        self.assertIsNone(self.state.window_data(10,self.now))
        self.assertIsNone(self.state.window_data(0,self.now+timedelta(minutes=90)))
        args=dict(day=self.now.date(),index=0,weather=None,minute=self.now.time(),phase=3)
        self.assertNotEqual(app.render(**args,tilt=-6).tobytes(),app.render(**args,tilt=6).tobytes())

    def test_settings_and_failed_save(self):
        self.keys(9,6,6,2)
        with patch.object(dep.Plan,'save',side_effect=OSError('test')),self.assertLogs('bay-weather'):
            self.keys(2)
        self.assertEqual(self.ui.page,'edit_trip')
        self.assertEqual(self.state.plan.rule,0)
        self.assertTrue(self.ui.save_error)
        opt=Options()
        for i in range(16,20): opt.toggle(i)
        with TemporaryDirectory() as d:
            file=Path(d)/'config.json'
            opt.save(file)
            self.assertEqual(Options.load(file),opt)
