"""Offline audio tests. No test opens the device sink."""
from array import array
import asyncio
from dataclasses import replace
from datetime import datetime
import json
from pathlib import Path
import socket
import tempfile
from unittest.mock import AsyncMock
import time
import unittest
from unittest.mock import Mock, patch

import bay_area_weather as app
from california import Options, SF, SOUND_PRESETS, Weather
from desktop_controls import Controls
from rainfall import RainFrame, Drop
import soundscape as sc
import sound_player as sp
from travel import View, collection
from wallpaper_audio import Output
from weather_story import Passage

NOW=datetime(2026,8,10,15,20,tzinfo=SF)
BASE=sc.Cue(3,'sun','afternoon',15,7,0,0,1.)


def sound(**kw):
    return Options(sound=True,**kw)


def packet(cue=BASE,events=(),now=0.,**options):
    return dict(sc.mix(cue,sound(**options)),events=events,stamp=now)


class Preferences(unittest.TestCase):
    def test_default_silent_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'audio.json'
            p.write_text('{"sound":"true","volume":0,"quiet":0,"sound_mode":[],"interval":60}')
            o=Options.load(p)
            self.assertEqual(o.values()[28:37],(False,20,20,True,'Nature',True,True,True,False))
            o.toggle(28);o.toggle(29);o.toggle(30);o.toggle(32)
            o.save(p)
            self.assertEqual(o,Options.load(p))
            self.assertEqual((o.interval,o.wallpaper_volume,o.weather_volume),(60,25,25))
            for _ in range(30):o.toggle(29)
            self.assertEqual(o.wallpaper_volume,100)
            for _ in range(30):o.toggle(29,-1)
            self.assertEqual(o.wallpaper_volume,0)
            self.assertEqual(o.weather_volume,25)
            p.write_text('{"sound_mode":"Rain only"}')
            self.assertEqual(Options.load(p).values()[33:37],SOUND_PRESETS['Rain only'])

    def test_independent_volume_migration(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'settings.json'
            p.write_text('{"sound":true,"volume":5}')
            o=Options.load(p)
            self.assertEqual(o.values()[28:31],(True,5,5))
            ui=Controls(app.State(options=o),20,0.)
            ui.page='settings';ui.selected=29
            with patch.object(ui,'save'):
                for code in (8,6,7,7):ui.input(code,NOW,1.)
            self.assertEqual(o.values()[29:31],(0,15))
            o.toggle(32)
            o.save(p)
            self.assertEqual(Options.load(p).values()[29:31],(0,15))
            self.assertNotIn('volume',json.loads(p.read_text()))
            p.write_text('{"weather_volume":true,"wallpaper_volume":103}')
            self.assertEqual(Options.load(p).values()[29:31],(20,20))
            self.assertTrue(sc.blocked(sound(wallpaper_volume=0,weather_volume=0),12,False))

    def test_quiet_does_not_touch_dimming(self):
        o=sound(dim=False)
        self.assertEqual([h for h in range(24) if o.quiet_at(h)],[*range(7),22,23])
        self.assertFalse(o.bedtime(23))
        self.assertEqual(sc.blocked(o,23,False),'Quiet hours')
        o.quiet=False
        self.assertFalse(sc.blocked(o,23,False))
        self.assertEqual(sc.blocked(o,12,True),'Battery saver')
        o.quiet=True;o.bed=o.wake
        self.assertFalse(any(o.quiet_at(h) for h in range(24)))

    def test_presets_and_overrides(self):
        o=sound()
        for _ in range(4):
            o.toggle(32)
            self.assertEqual(o.values()[33:37],SOUND_PRESETS[o.sound_mode])
            if o.sound_mode=='Rain only':
                p=sc.mix(replace(BASE,kind='storm',rate=5),o)
                self.assertEqual((p['wind'],p['storm'],p['levels'],p['calls']),(0,False,{},{}))
                self.assertEqual(p['rain'],5)
            o.toggle(34)
        self.assertEqual(o.sound_mode,'Nature')

    def test_taps_and_menu(self):
        state=app.State()
        ui=Controls(state,20,0.)
        with patch.object(ui,'save') as saved:
            ui.input(9,NOW,1.)
            self.assertEqual(ui.page,'forecast')
            ui.input(9,NOW,1.24)
            self.assertIsNone(ui.page)
            self.assertTrue(state.options.sound)
            self.assertIn('20%',ui.toast)
            self.assertAlmostEqual(ui.toast_end,2.74)
            ui.input(9,NOW,4.);ui.input(9,NOW,4.7)
            self.assertTrue(state.options.sound)
            ui.input(9,NOW,5.);ui.input(2,NOW,5.05);ui.input(9,NOW,5.10)
            self.assertIsNone(ui.page)
            ui.input(9,NOW,6.);ui.reset(6.1);ui.input(9,NOW,6.2)
            self.assertEqual(ui.page,'forecast')
            saved.assert_called_once()
            ui.input(9,NOW,6.4)
            self.assertFalse(state.options.sound)
            self.assertEqual(ui.toast,'Sound off')

    def test_demo_respects_controls(self):
        state=app.State()
        ui=Controls(state,20,0.)
        ui.page='settings'
        ui.input(1,NOW,1);ui.input(2,NOW,1.8)
        self.assertEqual(ui.selected,28)
        ui.input(4,NOW,2)
        self.assertIsNone(state.demo)
        self.assertIn('Enable',ui.toast)
        state.options.sound=True
        ui.input(4,NOW.replace(hour=23),3)
        self.assertEqual(ui.toast,'Quiet hours')
        state.battery_low=True
        ui.input(4,NOW,4)
        self.assertEqual(ui.toast,'Battery saver')
        state.battery_low=False
        ui.input(4,NOW,5)
        self.assertIsNone(ui.page)
        self.assertEqual((state.step_count,state.step_seconds),(6,10))
        for step,kind in enumerate(('rain','rain','storm','sun','sun','moon')):
            state.preview_step(step,6)
            self.assertEqual(state.effect(7),(kind,1))
            self.assertEqual(state.tour,sc.TOUR[step])
            frame=app.render(NOW.date(),state.tour.scene,None,minute=NOW.timetz(),demo=state.tour,phase=1.65)
            self.assertEqual(len(frame.tobytes()),12000)
        ui.input(9,NOW,8,state.step_count)
        self.assertIsNone(state.demo)
        self.assertFalse(state.sound_preview)
        self.assertEqual(state.step_count,8)

    def test_toolbar_and_cached_frame(self):
        for i in range(28,37):
            frame=app.weather_panels.settings(None,sound().values(),i)
            original=frame.tobytes()
            toast=app.weather_panels.notice(frame,'Sound on · Battery saver').tobytes()
            self.assertEqual(frame.tobytes(),original)
            self.assertNotEqual(original,toast)
            self.assertFalse(any(toast[215*50:]))


class SoundCues(unittest.TestCase):
    def test_all_scenes_and_anonymous_transport(self):
        views=collection('World',None)+(View('river:XX:Private','Private',0,1),)
        profiles=set()
        for i,view in [(i,None) for i in range(20)]+[(0,v) for v in views]:
            for period in ('dawn','morning','afternoon','sunset','twilight','night'):
                c=sc.frame(i,view,'sun',period,NOW,None,1,None)
                p=packet(c,city_audio=True)
                profiles.add(p['surface'])
                self.assertNotIn('Private',json.dumps(p))
                self.assertLess(len(json.dumps(p)),1024)
        self.assertEqual(len(profiles),6)
        self.assertIn('creek',p['levels'])

    def test_weather_and_time(self):
        data=Weather(45,65,True,NOW,{},wind=-12,rain=9,speed=15)
        c=sc.frame(3,None,'rain','morning',NOW,data,1,None,Passage(breeze=1.4))
        self.assertEqual((c.speed,c.rate),(21,9))
        self.assertFalse(packet(c)['levels'])
        self.assertFalse(packet(replace(c,rate=5))['levels'])
        self.assertNotIn('gull',packet(c)['calls'])
        self.assertIn('bird',packet(replace(BASE,scene=5,period='dawn'))['calls'])
        self.assertIn('crickets',packet(replace(BASE,scene=18,period='night'))['levels'])
        self.assertIn('bell',packet(replace(BASE,scene=8),city_audio=True)['calls'])
        self.assertFalse(packet(replace(BASE,scene=8),city_audio=False)['levels'])
        self.assertGreater(packet(replace(BASE,kind='snow'))['snow'],0)

    def test_weather_priority(self):
        rates=(0,.15,1.5,4,8)
        surf=[packet(replace(BASE,rate=r,kind='rain' if r else 'sun'))['levels'].get('surf',0)
              for r in rates]
        self.assertTrue(all(a>b for a,b in zip(surf,surf[1:])))
        self.assertEqual(surf[-1],0)
        for kind,speed in [('rain',2),('storm',10),('snow',10),('fog',5),('sun',29)]:
            for scene in range(20):
                for period in ('morning','night'):
                    c=replace(BASE,scene=scene,kind=kind,period=period,speed=speed)
                    p=packet(c,city_audio=True,weather_volume=0)
                    self.assertFalse(p['calls'])
                    self.assertNotIn('crickets',p['levels'])
                    if kind=='storm':self.assertFalse(p['levels'])
        self.assertFalse(packet(replace(BASE,speed=46))['levels'])
        self.assertFalse(packet(replace(BASE,kind='sun',rate=.1))['calls'])

    def test_rain_stops_active_wildlife_and_releases_gently(self):
        m=sp.Mixer(3)
        forest=replace(BASE,scene=5)
        m.update(packet(forest),0)
        m.next_call['bird']=0.
        m.render(0)
        self.assertTrue(m.land._events)
        m.update(packet(replace(forest,kind='rain',rate=.1)),.02)
        self.assertFalse(m.land._events or m.next_call)
        m.update(packet(replace(forest,period='night',kind='moon')),.04)
        m.render(.04)
        self.assertIn('crickets',m.levels)
        m.update(packet(replace(forest,kind='storm',rate=9)),.06)
        self.assertNotIn('crickets',m.levels)
        for i in range(50):m.render(.06+i*.02)
        self.assertFalse(m.levels)
        m.update(packet(forest),2)
        m.render(2)
        self.assertTrue(0<m.levels['creek']<.03)
        self.assertGreater(m.next_call['bird'],2.)

    def test_fog_and_thunder_belong_to_weather(self):
        fog=replace(BASE,kind='fog')
        p=packet(fog,nature_audio=False,wallpaper_volume=0)
        self.assertIn('foghorn',p['calls'])
        self.assertNotIn('foghorn',packet(fog,weather_volume=0)['calls'])
        self.assertNotIn('foghorn',packet(fog,sound_mode='Rain only')['calls'])
        m=sp.Mixer(7);m.update(p,0);m.next_call['foghorn']=0.
        m.render(0)
        self.assertTrue(m.fog._events)
        self.assertFalse(m.land._events)
        m.update(packet(BASE),1)
        self.assertFalse(m.fog._events)
        sync=sc.Conductor()
        sync.submit(1,replace(BASE,kind='storm',phase=1.65))
        p=sync.presented(1,1,sound(weather_volume=0))
        self.assertFalse(p['events'] or p['storm'] or p['wind'] or p['rain'])

    def test_mixer_faders_do_not_affect_other_bus(self):
        def render(wall,weather,x,y):
            m=sp.Mixer(4)
            m.update(packet(wallpaper_volume=wall,weather_volume=weather),0)
            m.weather.render=Mock(return_value=[x,-x,0.]*(sp.BLOCK//3))
            m.land.render=Mock(return_value=[y,0.,-y]*(sp.BLOCK//3))
            return m.render(0)
        for x,y in ((.6,0),(0,.6)):
            both=render(15,15,x,y)
            self.assertTrue(any(both))
            self.assertEqual(both,render(100 if x else 15,15 if x else 100,x,y))
            self.assertFalse(any(render(15 if x else 0,0 if x else 15,x,y)))

    def test_drop_receipts(self):
        sync=sc.Conductor()
        o=sound()
        def submit(seq,t):
            drop=Drop(t-4,127,2,True)
            exposure=RainFrame(5,0,1,(drop,),.3)
            sync.submit(seq,replace(BASE,phase=t,kind='rain',rate=5,exposure=exposure))
        submit(1,3.97)
        self.assertEqual(sync.presented(1,10,o)['events'],[])
        submit(2,4.01);sync.dropped(2)
        self.assertIsNone(sync.presented(2,10.04,o))
        submit(3,4.04);submit(4,4.06)
        self.assertEqual(sync.presented(4,10.09,o)['events'],[['drop',2]])
        self.assertIsNone(sync.presented(3,10.11,o))
        submit(5,4.11)
        self.assertFalse(sync.presented(5,10.15,o))
        for i in range(6,30):submit(i,5.)
        self.assertEqual(len(sync.pending),8)

    def test_drizzle_and_soft_wind(self):
        sync=sc.Conductor()
        exp=RainFrame(.15,0,.4,(Drop(.01,126,0,False),),.2)
        sync.submit(1,replace(BASE,kind='rain',rate=.15,exposure=exp))
        self.assertEqual(sync.presented(1,10,sound())['events'],[['drop',0]])
        level={}
        for _ in range(150):sp.smooth(level,{'wind':.02},.036)
        self.assertAlmostEqual(level['wind'],.02,places=3)

    def test_flash_delay_and_cancellation(self):
        for t,depth in ((1.6,'near'),(7.5,'far'),(24.1,'middle')):
            sync=sc.Conductor();m=sp.Mixer(55)
            c=replace(BASE,kind='storm',phase=t+.02)
            sync.submit(1,c);sync.dropped(1)
            self.assertIsNone(sync.presented(1,20,sound()))
            sync.submit(2,c)
            p=sync.presented(2,20.1,sound())
            self.assertEqual(p['events'],[['flash',depth]])
            sync.submit(3,replace(c,phase=t+.05))
            self.assertFalse(sync.presented(3,20.13,sound()))
            m.update(p,20.1)
            (due,name),=m.thunder
            a,b=sp.DELAY[depth]
            self.assertTrue(20.1+a<=due<=20.1+b)
            self.assertEqual(name,depth)
            m.render(due-.01);self.assertFalse(m.weather.thunder)
            m.render(due+.01);self.assertTrue(m.weather.thunder)
            m.update(packet(),due+.1)
            self.assertFalse(m.weather.thunder or m.thunder)

    def test_fades_and_peak_limit(self):
        m=sp.Mixer(4)
        m.update(packet(),0)
        first=m.render(0)
        self.assertLess(max(m.wallpaper_gain,m.weather_gain),.02)
        self.assertEqual(len(first),882)
        for i in range(100):m.render(i*.02)
        previous=m.levels['surf']
        m.update(packet(replace(BASE,scene=5)),2)
        m.render(2.02)
        self.assertTrue(0<m.levels['surf']<previous)
        self.assertIn('creek',m.levels)
        self.assertTrue(.19<m.wallpaper_gain<.201)
        self.assertTrue(.19<m.weather_gain<.201)
        m.weather.render=Mock(return_value=[100.]*sp.BLOCK)
        samples=array('h',m.render(2.04,release=True))
        self.assertLessEqual(max(samples),5920)
        self.assertEqual(samples[-1],0)


class Transport(unittest.IsolatedAsyncioTestCase):
    async def test_window_waits_for_receipts_and_stops_on_hide(self):
        loop=asyncio.get_running_loop()
        client,remote=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        server=remote.dup()
        manager=Mock(call_get_capabilities=AsyncMock(return_value=(1,400,240,50,'MONO_1BPP_MSB_FIRST',40)),
                     call_create_window=AsyncMock(return_value='/offline'),
                     call_get_input_capabilities=AsyncMock(return_value=3))
        def send(kind,flags=0,seq=0):
            server.send(app.HEADER.pack(b'LPFW',1,kind,app.HEADER.size,flags,11,21,31,seq,77,0,0,0))
        async def request():
            send(app.REQUEST)
            data=await asyncio.wait_for(loop.sock_recv(server,12057),3)
            self.assertEqual(len(data),12056)
            return app.HEADER.unpack_from(data)[8]
        out=Output()
        state=app.State(Weather(46,95,False,datetime.now(SF),{}),
                        options=sound(quiet=False,glance=False,leds=False))
        with (client,remote,server,patch.object(app,'get_interface',return_value=manager),
              patch.object(app,'Output',return_value=out),patch.object(app,'follow_lights',new=AsyncMock()),
              patch('wallpaper_audio.subprocess.Popen') as spawn):
            spawn.return_value.poll.return_value=0
            client.setblocking(False);server.setblocking(False)
            task=asyncio.create_task(app.window_loop(None,client,remote,state,asyncio.Event()))
            try:
                send(app.VISIBILITY,257)
                seq=await request()
                self.assertTrue(out.sync.pending[seq].exposure)
                spawn.assert_not_called()
                send(app.DROPPED,seq=seq)
                seq=await request()
                spawn.assert_not_called()
                peers=[]
                def start(*args,**kw):
                    peers.append(kw['stdin'].dup())
                    return spawn.return_value
                spawn.side_effect=start
                send(app.PRESENTED,seq=seq)
                await request()
                spawn.assert_called_once()
                with peers[0] as peer:
                    peer.settimeout(.2)
                    self.assertTrue(json.loads(peer.recv(4096))['storm'])
                    send(app.INPUT,4)
                    await request()
                    self.assertIsNone(state.demo)
                    self.assertFalse(out.sock)
                    # A picker preview remains usable with no audio, then
                    # disappears as soon as the foreground grant is lost.
                    state.options.sound=False
                    send(app.INPUT,6);send(app.INPUT,7);send(app.INPUT,2)
                    await request()
                    self.assertEqual(state.choice.label,'Rain')
                    self.assertEqual(state.weather.code,95)
                    send(app.VISIBILITY,512)
                    send(app.CLOSING)
                    await asyncio.wait_for(task,2)
                    self.assertFalse(peer.recv(4096))
                self.assertFalse(out.process or out.sync.pending or out.sync.previous)
                self.assertFalse(state.single_preview)
                self.assertIsNone(state.demo)
            finally:
                task.cancel()
                await asyncio.gather(task,return_exceptions=True)

    async def test_no_process_when_suppressed(self):
        out=Output()
        with patch('wallpaper_audio.subprocess.Popen') as spawn:
            for i,(o,low,hour) in enumerate(((Options(),False,12),(sound(),True,12),(sound(),False,23))):
                out.submit(i,replace(BASE,hour=hour));out.presented(i,5,o,low)
            await out.close()
            spawn.assert_not_called()

    async def test_loss_of_sink_does_not_block(self):
        out=Output()
        with patch('wallpaper_audio.subprocess.Popen',side_effect=OSError('unavailable')) as spawn:
            with self.assertLogs('bay-weather',level='WARNING'):
                out.submit(1,BASE);out.presented(1,10,sound(),False)
            self.assertIsNone(out.sock)
            out.submit(2,BASE);out.presented(2,11,sound(),False)
            spawn.assert_called_once()
        await out.close()

    async def test_worker_release_and_socket_eof(self):
        with tempfile.TemporaryDirectory() as folder:
            script=Path(folder)/'offline.py'
            result=Path(folder)/'result'
            script.write_text(f'''import socket,sys,time
sys.path.insert(0,{str(Path(sp.__file__).parent)!r})
from sound_player import run
class Sink:
    def write(self,b):
        assert len(b)==882
        with open({str(result)!r},'wb') as f:f.write(b)
        time.sleep(.01)
    def close(self):pass
run(socket.socket(fileno=0),Sink)
''')
            out=Output()
            with patch('wallpaper_audio.PLAYER',script):
                try:
                    now=time.monotonic()
                    out.submit(1,BASE);out.presented(1,now,sound(),False)
                    proc=out.process
                    for _ in range(60):
                        if result.exists():break
                        await asyncio.sleep(.01)
                    self.assertTrue(result.exists())
                finally:
                    await out.close()
            self.assertEqual(proc.returncode,0)
            self.assertEqual(result.read_bytes()[-2:],bytes(2))
            self.assertFalse(out.sync.pending or out.sync.previous)


if __name__=='__main__':
    unittest.main()
