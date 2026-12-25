#!/usr/bin/env python3
"""San Francisco weather, presentation, and light-strip behavior."""
import argparse
import asyncio
import contextlib
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from functools import lru_cache
import logging
import math
from pathlib import Path
import signal
import socket
import struct
import subprocess
from auto_location import City, Locator, MODE as AUTO_IP
from california import (Weather, Options, SF, UTC, LOCATIONS, EPOCH, slot, station_zone,
                        conditions, parse_weather, fetch_weather)

from dbus_fast import BusType
from dbus_fast.aio import MessageBus
from dbus_fast.errors import DBusError
from PIL import Image, ImageOps

from bay_area_photos import photo_scene
from wallpaper import MODES, SIZE, compose
from weather_effects import ANIMATED, rain_lights
import living_bay
import weather_panels
import ambient
import weather_atlas as atlas
import departure
from desktop_controls import Controls
from wallpaper_motion import Transition
from bay_area_scenes import SCENES as ORIGINAL_SCENES, draw_scene

SCENES = ORIGINAL_SCENES + (
    ('Lombard Street', 'Russian Hill'),
    ('Cable Car', 'San Francisco'),
    ('Twin Peaks', 'Christmas Tree Point'),
    ('Lake Tahoe', 'Emerald Bay'),
    ('Yosemite', 'Tunnel View'),
    ('Big Sur', 'Bixby Creek Bridge'),
    ('Palace of Fine Arts', 'San Francisco'),
    ('Alcatraz Island', 'San Francisco Bay'),
    ('Chinatown', 'Dragon Gate'),
    ("Fisherman's Wharf", 'Pier 39'),
    ('Monterey', 'Lone Cypress'),
    ('Napa Valley', 'Wine Country'),
    ('Santa Cruz', 'Beach Boardwalk'),
)

NAMES = tuple(name for name, _ in SCENES)
SERVICE = 'ai.pamir.Lapis1'
MANAGER = '/ai/pamir/Lapis1/AppWindowManager'
LIGHTS = '/ai/pamir/Lapis1/LedControl'
HEADER = struct.Struct('<4sHHHHIIIQQQII')
CLIENT_FRAME, VISIBILITY, REQUEST, PRESENTED, DROPPED, CLOSING, INPUT = 1, 2, 3, 4, 5, 6, 8
FULL_FRAME, LEAVES_BACK, TAKES_INPUT = 1, 4, 8
LOG = logging.getLogger('bay-weather')


def scene_count(illustrations=False, style='living'):
    return len(SCENES if not illustrations and style == 'living' else ORIGINAL_SCENES)


def daily_index(day, count=len(SCENES)):
    return (day - EPOCH).days % count


def current_weather(weather, now):
    if weather and timedelta(0) <= now.astimezone(UTC) - weather.fetched.astimezone(UTC) < timedelta(minutes=90):
        return weather
    return None


@lru_cache(maxsize=16)
def artwork(index, illustrations=False):
    if not illustrations:
        try:
            return photo_scene(index)
        except OSError as error:
            LOG.warning('Photo unavailable for %s: %s; using illustration', SCENES[index][0], error)
    return ImageOps.fit(draw_scene(index), SIZE, method=Image.Resampling.NEAREST)


def render(day, index, weather, illustrations=False, minute=None, mode='full', demo=None, phase=0, style='living', seasonal=True, options=None, tide=0., ferry=None, fade=0, tilt=0, layers=None):
    zone = station_zone(getattr(weather,'station',0))
    minute = minute or datetime.now(zone).timetz().replace(second=0, microsecond=0)
    when = datetime.combine(day, minute, tzinfo=minute.tzinfo or zone)
    reading = None
    if weather:
        reading = (weather.temperature, *conditions(weather.code, weather.is_day),
                   weather.extremes.get(day), LOCATIONS[weather.station][1])
    if demo is not None:
        code, daylight, temp = DEMO_STEPS[demo]
        reading = (temp, *conditions(code, daylight), None, max(1,math.ceil(STEP_SECONDS-phase)))
        mode = 'full'
    if not illustrations and style == 'living':
        if layers is not None and demo is None:
            weather=layers.weather
        rise, setting, period = lighting(when, weather, demo)
        if demo is not None:
            # Simulated weather stays local to this preview frame, including
            # wind-driven surf, road reflections and the frost pass.
            speed = (7, 5, 13, 18, 6, 22, 39, 12)[demo]
            weather = Weather(temp, code, daylight, when, {}, speed=speed,
                              wet=1. if demo in (5,6) else 0.)
        night = period in ('night', 'twilight') or (period == 'dawn' and when < rise)
        return living_bay.draw(index, when, reading, SCENES[index][0], len(SCENES), mode, demo,
                               phase, night, period, rise, setting, weather,
                               seasonal, options, tide, ferry, fade, tilt, layers)
    index %= len(ORIGINAL_SCENES)
    return compose(artwork(index, illustrations), when, reading,
                   ORIGINAL_SCENES[index][0], index, len(ORIGINAL_SCENES), mode, demo, phase)


def lighting(when, weather, demo=None):
    from sky_time import phase, solar
    fallback = solar(when)
    rise, setting = weather.sun.get(when.date(), fallback) if weather else fallback
    if weather and isinstance(weather.station,City) and (when.date() not in weather.sun or setting<=rise):
        # Polar day/night: do not draw an SF sunrise on top of local observations.
        midnight=when.replace(hour=0,minute=0,second=0,microsecond=0)
        rise=midnight-timedelta(hours=2) if weather.is_day else midnight+timedelta(days=1,hours=2)
        setting=rise+timedelta(hours=28 if weather.is_day else 12)
    period = phase(when, rise, setting)
    if demo is not None:
        period = 'morning' if DEMO_STEPS[demo][1] else 'night'
    elif weather and not weather.sun and not isinstance(weather.station,City):
        period = ('morning' if when.hour < 12 else 'afternoon') if weather.is_day else 'night'
    return rise, setting, period


def led_pixels(kind, phase, period=None):
    def scale(rgb, amount):
        return [round(c * amount) for c in rgb]

    if kind in ('rain', 'storm'):
        return rain_lights(phase, storm=kind == 'storm')
    palette = {
        'sun': (173, 93, 0), 'moon': (35, 31, 100), 'partly': (112, 69, 28),
        'cloud': (35, 47, 66), 'fog': (48, 67, 72), 'snow': (85, 102, 125),
    }
    rgb = palette.get(kind, (0, 0, 0))
    if period and kind in ('sun','moon','partly','unknown'):
        ends = {'dawn': ((148,55,28),(104,34,29)),
                'morning': ((132,78,9),(131,64,5)),
                'afternoon': ((132,102,45),(131,87,32)),
                'sunset': ((202,65,4),(171,27,66)),
                'twilight': ((76,24,119),(22,42,148)),
                'night': ((23,19,85),(38,27,101))}
        left, right = ends[period]
        # On the physical strip even a small blue channel washes out gold.
        # Keep the softer gradients for cloudy skies, dawn and sunset.
        if kind=='sun' and period in ('morning','afternoon'):
            left,right = (((175,92,0),(171,86,0)) if period=='morning'
                          else ((175,96,0),(171,89,0)))
        return [scale(tuple(a+(b-a)*i/7 for a,b in zip(left,right)),
                      .81+.17*math.sin(phase*.6-i*.67) if kind=='partly' else 1)
                for i in range(8)]
    if kind in ('fog', 'snow'):
        return [scale(rgb, .62 + .29 * math.sin(phase * .8 - i * .47)) for i in range(8)]
    if kind in ('cloud', 'partly'):
        return [scale(rgb, .81 + .17 * math.sin(phase * .6 - i * .67)) for i in range(8)]
    return [list(rgb) for _ in range(8)]


async def get_interface(bus, path, interface):
    description = await bus.introspect(SERVICE, path)
    return bus.get_proxy_object(SERVICE, path, description).get_interface(SERVICE + '.' + interface)


async def follow_lights(bus, window, generation, state):
    loop = asyncio.get_running_loop()
    try:
        led = await get_interface(bus, LIGHTS, 'LedControl')
    except (DBusError, ValueError) as error:
        LOG.warning('Weather LEDs unavailable: %s', error)
        return
    grant = None
    denied = 'org.freedesktop.DBus.Error.AccessDenied'
    try:
        while True:
            try:
                if not state.options.leds:
                    if grant is not None:
                        await led.call_release(grant)
                        grant = None
                    await asyncio.sleep(.25)
                    continue
                if grant is None:
                    for attempt in range(10):
                        try:
                            grant = await led.call_acquire(window, generation, 30_000)
                            break
                        except DBusError as error:
                            if (error.type != denied or attempt == 9 or
                                not error.text.startswith('no app window holds the screen: acquire after')):
                                raise
                            await asyncio.sleep(0.1)
                    # Keep nighttime use comfortable; system effects remain unaffected.
                    brightness = previous = fade_start = None
                    LOG.info('Weather LEDs active')
                    next_renewal = loop.time() + 20
                    last = None
                now = loop.time()
                kind, phase = state.effect(now)
                wall = datetime.now(station_zone(state.station))
                rise,_,period = lighting(wall,state.live(wall),state.demo)
                level = ambient.light_level(state.options,wall,rise,state.low_power)
                if level != brightness:
                    await led.call_set_brightness(grant, level)
                    brightness = level
                pixels = ambient.reflections(led_pixels(kind,phase,period),kind,period,
                                             state.index,phase,state.options.traffic)
                if (state.options.sunset_light and state.demo is None and period in ('sunset','twilight')
                        and kind in ('sun','partly','moon')):
                    pixels=atlas.sunset(pixels,state.sky_data(state.station,wall),wall)
                if previous != (kind, period):
                    previous = kind, period
                    fade_start, source = now, last
                progress = (now-fade_start)/1.8
                if source and progress < 1 and kind != 'storm' and state.demo is None:
                    pixels = [[round(a+(b-a)*progress) for a,b in zip(old,new)]
                              for old,new in zip(source,pixels)]
                if state.demo is None and state.options.trip_lights:
                    pixels=departure.led_cue(pixels,state.upcoming(wall),wall,state.options.lead)
                if pixels != last or now >= next_renewal:
                    await led.call_set_pixels(grant, pixels)
                    if last is None or (kind=='sun' and progress>=1 and pixels[3]!=last[3]
                                        and period in ('morning','afternoon') and state.demo is None):
                        LOG.info('LED output accepted: %s %s, level %d, center RGB %s',kind,period,level,pixels[3])
                    last = pixels
                if now >= next_renewal:
                    await led.call_renew(grant, 30_000)
                    next_renewal = now + 20
                interval = .05 if kind in ('rain', 'storm') else (.15 if kind in ANIMATED or state.demo is not None else 1)
                if period in ('twilight','night'):
                    interval=min(interval,.12)
                await asyncio.sleep(min(interval, .08) if progress < 1 else interval)
            except DBusError as error:
                if grant is not None:
                    with contextlib.suppress(DBusError):
                        await led.call_release(grant)
                    grant = None
                if error.type != denied:
                    LOG.warning('Weather LEDs unavailable: %s', error)
                # A protected effect or Stealth can revoke/suppress the grant at any time.
                await asyncio.sleep(5)
    finally:
        if grant is not None:
            with contextlib.suppress(DBusError, TimeoutError):
                async with asyncio.timeout(.6):
                    await led.call_release(grant)


# WMO code, daylight, illustrative temperature in °F. Never overwrite the live feed.
DEMO_STEPS = ((0, True, 74), (0, False, 48), (2, True, 65), (3, True, 59),
              (45, True, 53), (61, True, 51), (95, False, 49), (73, True, 30))
STEP_SECONDS = 10


@dataclass
class State:
    weather: Weather | None = None
    demo: int | None = None
    step_started: float = 0.0
    options: Options = field(default_factory=Options)
    mountains: dict = field(default_factory=dict)
    station: int | City = 0
    locator: Locator = field(default_factory=Locator)
    refresh: asyncio.Event = field(default_factory=asyncio.Event)
    extras_refresh: asyncio.Event = field(default_factory=asyncio.Event)
    outlooks: dict = field(default_factory=dict)
    outlook_times: dict = field(default_factory=dict)
    coast: object = None
    index: int = 0
    battery_low: bool = False
    revision: int = 0
    plan: departure.Plan = field(default_factory=departure.Plan)
    windows: dict = field(default_factory=dict)
    trip_refresh: asyncio.Event = field(default_factory=asyncio.Event)
    atlas: 'atlas.Atlas' = field(default_factory=atlas.Atlas)
    skies: dict = field(default_factory=dict)
    _trip_key: tuple | None = None
    _trip: departure.Trip | None = None
    _hint_key: tuple | None = None
    _hint: str = ''

    def upcoming(self,wall):
        if not self.plan.rule:
            return None
        key=(self.plan,int(wall.timestamp()//60))
        if key!=self._trip_key:
            self._trip=self.plan.next_trip(wall)
            self._trip_key=key
        return self._trip

    def window_data(self,station,wall):
        stamp,data=self.windows.get(station,(0,None))
        return data if 0<=wall.timestamp()-stamp<5400 else None

    def arrival(self,wall):
        trip=self.upcoming(wall)
        data=self.window_data(self.plan.station,wall)
        if not trip or data is None:
            return ''
        key=(self._trip_key,self.revision)
        if key!=self._hint_key:
            from golden_window import arrival
            self._hint=arrival(data,trip.arrive)
            self._hint_key=key
        return self._hint

    @property
    def low_power(self):
        return self.options.saver and self.battery_low

    def recent_outlook(self, when):
        if self.locating():
            return None
        stamp=self.outlook_times.get(self.station)
        if stamp is not None and not 0 <= when.timestamp()-stamp < 1800:
            return None
        return self.outlooks.get(self.station)

    def outlook(self, when):
        data = self.recent_outlook(when)
        if data and data.notices:
            active = tuple(n for n in data.notices if not n.end or n.end.timestamp()>when.timestamp())
            if active != data.notices:
                return replace(data,notices=active)
        return data

    def sky_data(self,station,when):
        data=self.skies.get(station)
        if data and data.fetched and 0<=when.timestamp()-data.fetched.timestamp()<5400:
            return data
        return None

    def select_station(self,index):
        station,_=atlas.stations(self.options,index)
        if self.options.weather_mode == AUTO_IP:
            station = self.locator.city or 0
        self.index=index
        if station!=self.station:
            old = self.station
            self.station=station
            if isinstance(old, City):
                for cache in (self.mountains,self.outlooks,self.outlook_times,self.windows,self.skies):
                    cache.pop(old,None)
            self.revision+=1
            self.refresh.set()
            self.extras_refresh.set()
            self.trip_refresh.set()

    def locating(self):
        return self.options.weather_mode==AUTO_IP and self.locator.status=='Locating…'

    def local(self,station,when):
        source=(self.atlas.get('local',0,when) or {}).get(station)
        return current_weather(source,when)

    def live(self, when):
        if self.locating():
            return None
        if self.options.weather_mode=='Landscape':
            w=self.local(self.station,when)
        else:
            source=self.mountains.get(self.station) if self.station else self.weather
            w=current_weather(source,when)
        info=self.recent_outlook(when)
        if w and info and info.aqi is not None and w.aqi!=info.aqi:
            return replace(w,aqi=info.aqi)
        return w

    def effect(self, now):
        if self.demo is not None:
            code, daylight, _ = DEMO_STEPS[self.demo]
            return conditions(code, daylight)[1], max(0, now - self.step_started)
        live = self.live(datetime.now(SF))
        return (conditions(live.code, live.is_day)[1] if live else 'unknown'), now

    def preview_step(self, position, now):
        self.step_started = now
        if position >= len(DEMO_STEPS):
            self.demo = None
            LOG.info('Preview finished; live weather restored')
        else:
            self.demo = position
            code, daylight, _ = DEMO_STEPS[position]
            LOG.info('Weather preview %d/%d: %s', position + 1, len(DEMO_STEPS),
                     conditions(code, daylight)[0])


def station_tag(station):
    return 'Auto IP' if isinstance(station,City) else LOCATIONS[station][1]


def trim_due(due,state):
    # Do not keep a travel history, or let a discarded cache suppress a refresh.
    for key in tuple(due):
        if isinstance(key,City) and key!=state.station:
            del due[key]


async def weather_loop(state, changed):
    # Independent retry clocks: a mountain outage must not evict SF weather.
    loop = asyncio.get_running_loop()
    due = {}
    while True:
        state.refresh.clear()
        if state.locating():
            await state.refresh.wait()
            continue
        stations = (0,10,11) if state.options.mountain and state.options.weather_mode=='Home' else (0,)
        if state.options.weather_mode in (AUTO_IP,'Redwood City'):
            stations = (state.station,)
        for station in stations:
            if loop.time() < due.get(station,0):
                continue
            try:
                w = await asyncio.to_thread(fetch_weather, station)
                if isinstance(station,City) and station!=state.station:
                    break
                if station:
                    state.mountains[station] = w
                else:
                    state.weather = w
                state.revision+=1
                LOG.info('%s: %s°F, %s; %s hourly readings', station_tag(station),
                         w.temperature, conditions(w.code,w.is_day)[0],len(w.hourly))
                changed.set()
                due[station] = loop.time() + 600
            except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, subprocess.SubprocessError) as error:
                LOG.warning('Weather fetch failed for %s, will retry: %s', station_tag(station), type(error).__name__)
                due[station] = loop.time() + 60
        trim_due(due,state)
        delay = min(due.get(k,0) for k in stations) - loop.time()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(state.refresh.wait(), max(.1,delay))


async def outlook_loop(state,changed):
    import outlook
    loop=asyncio.get_running_loop()
    due={k:0 for k in LOCATIONS}
    while True:
        state.extras_refresh.clear()
        if state.locating():
            await state.extras_refresh.wait()
            continue
        station=state.station
        trim_due(due,state)
        if due.get(station,0)<=loop.time():
            # Briefly coalesce swipes instead of requesting every station passed.
            await asyncio.sleep(.4)
            if station!=state.station:
                continue
            try:
                data=await asyncio.to_thread(outlook.fetch,station)
                if isinstance(station,City) and station!=state.station:
                    continue
                state.outlooks[station]=data
                state.outlook_times[station]=datetime.now(SF).timestamp()
                LOG.info('Outlook %s: AQI %s, %s', station_tag(station),data.aqi,data.rain)
            except Exception as exc:
                state.outlooks.pop(station,None)
                LOG.warning('Outlook unavailable: %s',type(exc).__name__)
            due[station]=loop.time()+600
            state.revision+=1
            changed.set()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(state.extras_refresh.wait(),max(.1,due[station]-loop.time()))


async def activity_loop(state,changed):
    import sky_outlook
    loop=asyncio.get_running_loop()
    due={k:0 for k in LOCATIONS}
    while True:
        state.trip_refresh.clear()
        await asyncio.sleep(.45)
        stations=[] if state.locating() else [state.station]
        if state.upcoming(datetime.now(SF)) and state.plan.station not in stations:
            stations.append(state.plan.station)
        if not stations:
            await state.trip_refresh.wait()
            continue
        for station in stations:
            trim_due(due,state)
            if due.get(station,0)>loop.time():
                continue
            try:
                sky=await asyncio.to_thread(sky_outlook.fetch,station,datetime.now(SF))
                if isinstance(station,City) and station!=state.station:
                    continue
                if sky:
                    state.skies[station]=sky
                    state.revision+=1
                    changed.set()
                data=sky_outlook.golden(sky)
                if not data or not data.hours:
                    raise ValueError('empty forecast')
                state.windows[station]=(datetime.now(SF).timestamp(),data)
                state.revision+=1
                changed.set()
                LOG.info('Golden Window: %s, %d hourly forecasts',station_tag(station),len(data.hours))
                due[station]=loop.time()+900
            except Exception as exc:
                LOG.warning('Activity data unavailable for %s: %s',station_tag(station),type(exc).__name__)
                due[station]=loop.time()+120
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(state.trip_refresh.wait(),max(.1,min(due.get(s,0) for s in stations)-loop.time()))


async def coast_loop(state,changed):
    import coastal_data
    while True:
        try:
            state.coast=await asyncio.to_thread(coastal_data.fetch_coast,datetime.now(SF))
            LOG.info('Coastal predictions: %s; scheduled trips: %s',
                     state.coast.tide_label(0,datetime.now(SF)) or 'unavailable',
                     {i:len(v) for i,v in state.coast.departures.items()})
            state.revision+=1
            changed.set()
        except Exception as exc:
            LOG.warning('Coastal data unavailable: %s',exc)
        complete = state.coast and all(state.coast.predictions.values())
        await asyncio.sleep(21600 if complete else 900)


async def battery_loop(bus,state,changed):
    try:
        battery=await get_interface(bus,'/ai/pamir/Lapis1/Battery','Battery')
        while True:
            status=await battery.get_state()
            percent=await battery.get_percentage()
            low=status=='Discharging' and 0<percent<=20
            if state.battery_low!=low:
                state.battery_low=low
                changed.set()
            await asyncio.sleep(45)
    except (DBusError,ValueError,AttributeError) as exc:
        LOG.warning('Battery saver unavailable: %s',exc)


def panel_frame(ui,wall,weather,index):
    import gallery
    import outlook
    state=ui.state
    location='Finding city' if state.locating() else LOCATIONS[state.station][0]
    wall=wall.astimezone(station_zone(state.station))
    data=state.outlook(wall)
    if ui.page=='atlas':
        return atlas.menu(ui.section,location).copy()
    if state.locating() and (ui.page=='golden' or (ui.page=='detail' and ui.section>=4)):
        return atlas.footer(atlas.waiting('Finding city',False),ui.section,ui.page=='golden')
    if ui.page=='detail' or (ui.page=='golden' and ui.activity==6):
        return atlas.detail(ui,wall,index)
    if ui.page=='golden':
        import golden_window
        return golden_window.render(state.window_data(state.station,wall),wall,location,ui.activity,
                                    notices=data.notices if data else None)
    if ui.page=='trip':
        return departure.status(state.plan,wall,state.arrival(wall))
    if ui.page=='edit_trip':
        return departure.editor(ui.draft,wall,ui.row,ui.save_error)
    if ui.page=='gallery':
        return gallery.render(ui.cursor,ui.options.favorites,NAMES)
    if ui.page=='forecast':
        status=state.locator.status if state.options.weather_mode==AUTO_IP else ''
        return weather_panels.forecast(None,wall,weather,location,bool(getattr(data,'alerts',())),status)
    if ui.page=='settings':
        return weather_panels.settings(None,ui.options.values(),ui.selected,bool(ui.options.favorites))
    if ui.page=='alerts' and data and data.alerts:
        return outlook.alerts(data,wall,location)
    tide=state.coast.tide_label(index,wall) if state.coast and not isinstance(state.station,City) else ''
    if tide:
        tide='Predicted tide '+tide
    return outlook.render(data,wall,location,tide=tide,room=ambient.read_room(wall))


async def window_loop(bus, client, remote, state, changed, illustrations=False, style='living'):
    manager = await get_interface(bus, MANAGER, 'AppWindowManager')
    version, width, height, stride, mode, max_fps, *_ = await manager.call_get_capabilities()
    if (version, width, height, stride, mode) != (1, *SIZE, 50, 'MONO_1BPP_MSB_FIRST'):
        raise RuntimeError('This display needs a different frame format')
    caps = await manager.call_get_input_capabilities()
    flags = FULL_FRAME | (LEAVES_BACK if caps & 1 else 0) | (TAKES_INPUT if caps & 2 else 0)
    path = await manager.call_create_window('Bay Area Weather', 'sun', remote.fileno())
    remote.close()
    LOG.info('Registered Bay Area Weather: %s', path)
    loop = asyncio.get_running_loop()
    seq = 0
    visibility = pending = lights = last_frame = None
    frame_needs_retry = False
    sample_start = None
    prepared = None
    presented = dropped = 0
    count = scene_count(illustrations, style)
    ui = Controls(state,count,loop.time())
    sensor=None

    def on_motion(active,shift):
        if not ui.ready:
            LOG.info('Lift to reveal calibrated')
        ui.motion(active,shift,loop.time())

    async def watch_motion():
        import glance
        while True:
            try:
                await glance.run(bus,on_motion)
            except Exception as exc:
                LOG.warning('Lift to reveal unavailable: %s',exc)
            finally:
                ui.stop_motion(loop.time())
            # A sensor outage shouldn't leave the clock hidden or disable
            # pickup for the rest of a long-running presentation.
            await asyncio.sleep(60)

    transition = Transition()
    next_frame = 0
    recv = asyncio.create_task(loop.sock_recv(client, HEADER.size + 1))
    update = asyncio.create_task(changed.wait())
    try:
        while True:
            now = datetime.now(SF)
            delay = 60 - now.second - now.microsecond / 1_000_000
            if state.demo is not None:
                delay = min(delay, max(0, state.step_started + STEP_SECONDS - loop.time()))
            if pending and ui.page=='detail' and ui.section==0:
                delay=min(delay,.2)
            if pending and not ui.page and state.low_power and next_frame:
                delay=min(delay,max(0,next_frame-loop.time()))
            done, _ = await asyncio.wait({recv, update}, timeout=delay, return_when=asyncio.FIRST_COMPLETED)
            if state.demo is not None and loop.time() >= state.step_started + STEP_SECONDS:
                state.preview_step(state.demo + 1, loop.time())
            if update in done:
                changed.clear()
                update = asyncio.create_task(changed.wait())
            wall = datetime.now(SF)
            today = wall.date()
            if state.demo is not None and ui.page:
                ui.reset(loop.time())
            if recv in done:
                packet = recv.result()
                if not packet:
                    return
                if len(packet) != HEADER.size:
                    raise RuntimeError('Invalid display control packet size')
                magic, ver, kind, size, ctl, wid, gen, vis, _, token, timestamp, payload, reserved = HEADER.unpack(packet)
                if (magic, ver, size, payload, reserved) != (b'LPFW', 1, HEADER.size, 0, 0):
                    raise RuntimeError('Invalid display control packet header')
                identity = (wid, gen, vis, token)
                if kind == CLOSING:
                    return
                if kind == VISIBILITY:
                    if lights is not None:
                        lights.cancel()
                        with contextlib.suppress(asyncio.CancelledError):
                            await lights
                        lights = None
                    visibility = identity if ctl & 1 else None
                    state.locator.show(bool(visibility))
                    if not visibility:
                        state.atlas.select(False,ui,state.index)
                    pending, last_frame, prepared = None, None, None
                    ui.reset(loop.time())
                    transition = Transition()
                    sample_start = None
                    presented = dropped = 0
                    frame_needs_retry = False
                    if visibility:
                        LOG.info('Bay Area Weather selected')
                elif kind == REQUEST and identity == visibility:
                    pending = identity
                elif kind == PRESENTED and identity == visibility:
                    if lights is None:
                        LOG.info('Wallpaper frame presented')
                        lights = asyncio.create_task(follow_lights(bus, wid, gen, state))
                    # Sample hardware acknowledgements once per selection after warm-up.
                    if style == 'living' and not illustrations and not ui.page:
                        presented += 1
                        if presented == max_fps:
                            sample_start, dropped = timestamp, 0
                        elif sample_start is not None and timestamp - sample_start >= 5_000_000_000:
                            rate = (presented - max_fps) * 1e9 / (timestamp - sample_start)
                            LOG.info('Wallpaper: %.2f FPS presented (limit %d), %d dropped',
                                     rate, max_fps, dropped)
                            sample_start = None
                elif kind == DROPPED and identity == visibility:
                    dropped += 1
                    frame_needs_retry = True
                elif kind == INPUT and identity == visibility and not ctl & 256:
                    was_page = ui.page
                    ui.handle(ctl & 255,wall,loop.time(),len(DEMO_STEPS))
                    if was_page!=ui.page:
                        transition=Transition()
                    transition.direction=ui.direction
                    prepared=None
                    next_frame=0
                recv = asyncio.create_task(loop.sock_recv(client, HEADER.size + 1))
            track=visibility and style=='living' and not illustrations and not state.low_power and state.options.glance
            if track and sensor is None:
                sensor=asyncio.create_task(watch_motion())
            elif not track and sensor is not None:
                sensor.cancel()
                await asyncio.gather(sensor,return_exceptions=True)
                sensor=None
                ui.stop_motion(loop.time())
            if pending:
                if not ui.page and state.low_power and loop.time() < next_frame:
                    continue
                next_frame=0
                index=ui.schedule(wall)
                mode,page=ui.mode,ui.page
                state.select_station(index)
                state.atlas.select(True,ui,index)
                weather = state.live(wall)
                # Travel only changes the wallpaper clock and forecast. Trip plans,
                # landscape rotation and California site feeds keep Pacific time.
                local = wall.astimezone(station_zone(state.station))
                today = local.date()
                minute = local.timetz().replace(second=0, microsecond=0)
                now = loop.time()
                kind, phase = state.effect(now)
                # Follow the display's request cadence, not a second timer. Use real
                # elapsed time so a late frame never changes the animation speed.
                if (illustrations or style != 'living') and (
                        kind not in ANIMATED or (state.demo is None and MODES[mode] == 'photo')):
                    phase = 0
                fade=ui.fade(now)
                tilt=ui.shift if ui.lifted and state.options.tilt and state.demo is None else 0
                revealing=ui.lifted and not ui.manual_view
                layout='full' if revealing else ('idle' if fade==30 else MODES[mode])
                scene=(today,index,weather,illustrations,minute,layout,state.demo)
                key=(*scene,phase,style,state.options.seasonal)
                if page:
                    key=(page,today,minute,ui.selected,ui.cursor,ui.options.values(),ui.options.favorites,
                         weather,state.station,state.revision,index,ui.activity,ui.row,ui.draft,ui.save_error,
                         ui.section,ui.offset,int(now*5) if page=='detail' and ui.section==0 else None)
                if key != last_frame or frame_needs_retry:
                    if prepared and prepared[3]!=(state.revision,tilt):
                        prepared=None
                    coast=state.coast
                    tide=coast.tide(index,wall) if coast else None
                    ferry=coast.ferry(index,wall) if coast else None
                    layers=None
                    if not page and state.demo is None and style=='living' and not illustrations:
                        layers=atlas.layers(state,index,wall,weather)
                    extra=(state.options,tide or 0.,ferry,fade,tilt,layers)
                    if page:
                        frame=panel_frame(ui,wall,weather,index)
                    elif (prepared is not None and prepared[0] == scene
                            and abs(prepared[1] - phase) < 1 / max_fps):
                        frame = prepared[2]
                    else:
                        frame = render(*key,*extra)
                    if not page and style == 'living' and not illustrations:
                        # Keep the manual demo's numbered steps and bolt cues exact.
                        if state.demo is not None:
                            transition = Transition()
                        else:
                            visual=layers.weather if layers else weather
                            sky_period=lighting(local,visual)[2]
                            visual_kind=conditions(visual.code,visual.is_day)[1] if visual else 'unknown'
                            fog_step=round(5*getattr(visual,'fog',0.))
                            frame=transition.show(frame,index,(visual_kind,sky_period,fog_step),loop.time())
                    if not page and state.demo is None and state.plan.rule:
                        trip=state.upcoming(wall)
                        if trip and (trip.cue(wall,state.options.lead) or revealing):
                            hint=state.arrival(wall) if trip.cue(wall,state.options.lead) else ''
                            if hint:
                                hint=LOCATIONS[state.plan.station][1]+' · '+hint
                            frame=frame.copy()  # Do not imprint the notice into a cached transition.
                            departure.reminder(frame,trip,local,hint)
                    pixels = frame.tobytes()
                    seq += 1
                    wid, gen, vis, token = pending
                    packet = HEADER.pack(b'LPFW', 1, CLIENT_FRAME, HEADER.size, flags, wid, gen, vis,
                                         seq, token, 0, len(pixels), 0)
                    await loop.sock_sendall(client, packet + pixels)
                    last_frame, pending, frame_needs_retry = key, None, False
                    # Overlap rendering with display scanout. Hold only one frame;
                    # never send until requested, or reuse after input or a stall.
                    prepared = None
                    next_frame=loop.time()+1/12 if state.low_power else 0
                    if not page and not state.low_power and style == 'living' and not illustrations:
                        ahead = phase + (loop.time()-now) + 1 / max_fps
                        if state.demo is not None and ahead >= STEP_SECONDS:
                            continue
                        prepared = (scene, ahead, render(*scene, ahead, style, state.options.seasonal,*extra),(state.revision,tilt))
    finally:
        tasks = [t for t in (recv, update, lights, sensor) if t is not None]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def prepare_sky():
    # Generate the seamless cloud tiles away from the input and LED loop.
    for layer in (2, 0, 1, 3):
        await asyncio.to_thread(living_bay.cloud_plate, layer)


async def run(illustrations, demo=False, style='living'):
    loop = asyncio.get_running_loop()
    state, changed = State(options=Options.load(),plan=departure.Plan.load()), asyncio.Event()
    state.select_station(state.index)
    main = asyncio.current_task()
    loop.add_signal_handler(signal.SIGTERM, main.cancel)

    def replay_demo():
        state.preview_step(0, loop.time())
        changed.set()

    loop.add_signal_handler(signal.SIGUSR1, replay_demo)
    client, remote = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with client, remote:
        client.setblocking(False)
        bus = await MessageBus(bus_type=BusType.SYSTEM, negotiate_unix_fd=True).connect()
        if demo:
            state.preview_step(0, loop.time())
        tasks = [asyncio.create_task(coro) for coro in (weather_loop(state,changed),
                 outlook_loop(state,changed),coast_loop(state,changed),battery_loop(bus,state,changed),
                 activity_loop(state,changed),state.atlas.run(state,changed),state.locator.run(state,changed))]
        if style == 'living' and not illustrations:
            tasks.append(asyncio.create_task(prepare_sky()))
        try:
            await window_loop(bus, client, remote, state, changed, illustrations, style)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            bus.disconnect()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='check dependencies and assets offline')
    parser.add_argument('--preview', type=Path, help='save a PNG preview instead of opening a window')
    parser.add_argument('--scene', type=int, help='scene index for the preview (0-based)')
    parser.add_argument('--illustrations', action='store_true', help='use the original illustrated postcards')
    parser.add_argument('--mode', choices=MODES, default='full', help='overlay layout for previews')
    parser.add_argument('--demo', action='store_true', help='show all eight weather effects once')
    parser.add_argument('--photos', action='store_true', help='use the original photo rotation instead of living scenery')
    args = parser.parse_args()
    style = 'photos' if args.photos else 'living'
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    if args.check:
        import gallery, atmosphere, glance, marine, planetarium, radar, sky_outlook, terrain
        for i in range(len(SCENES)):
            frame = render(EPOCH, i, None, minute=datetime(2026,12,21,12).time())
            if frame.mode != '1' or frame.size != SIZE or len(frame.tobytes()) != 12000:
                raise RuntimeError(f'Unexpected frame format: {NAMES[i]}')
        gallery.render(0,(),NAMES)
        for i in range(len(ORIGINAL_SCENES)):
            photo_scene(i)
        print(f'Ready: {len(SCENES)} landscapes, gallery and photo assets rendered offline.')
        return
    if args.preview:
        today = datetime.now(SF).date()
        try:
            weather = fetch_weather()
        except (OSError, ValueError, TypeError, KeyError, OverflowError, subprocess.SubprocessError) as error:
            LOG.warning('Preview without weather: %s', error)
            weather = None
        count = scene_count(args.illustrations, style)
        index = daily_index(today, count) if args.scene is None else args.scene % count
        render(today, index, weather, args.illustrations, mode=args.mode, style=style).save(args.preview)
    else:
        with contextlib.suppress(KeyboardInterrupt, asyncio.CancelledError):
            asyncio.run(run(args.illustrations, args.demo, style))


if __name__ == '__main__':
    main()
