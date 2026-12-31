"""Local preferences, Open-Meteo observations and Pacific-time rotation."""
from dataclasses import dataclass, field
from functools import lru_cache
from random import Random
from datetime import date, datetime
import json
import math
from pathlib import Path
import subprocess
from threading import Lock
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
from auto_location import City, MODE as AUTO_IP

SF = ZoneInfo('America/Los_Angeles')
UTC = ZoneInfo('UTC')
EPOCH = date(2026, 12, 21)
# Station 0 is always home. IDs 10 and 11 also remain valid for old settings.
BASE_STATIONS = (0, 10, 11)
REDWOOD = 21
WEATHER_MODES = ('Home','Landscape','Hybrid','Redwood City',AUTO_IP)


class Stations(dict):
    def __missing__(self, key):
        if isinstance(key, City):
            return key.location
        raise KeyError(key)


def station_zone(station):
    return station.zone if isinstance(station, City) else SF


LOCATIONS = Stations({
    0: ('San Francisco', 'SF', 37.7749, -122.4194),
    REDWOOD: ('Redwood City', 'Redwood City', 37.4852, -122.2364),
    10: ('Lake Tahoe', 'Tahoe', 38.954, -120.111),
    11: ('Yosemite', 'Yosemite', 37.745, -119.593),
    20: ('Golden Gate', 'Golden Gate', 37.8270, -122.4993),
    1: ('Alamo Square', 'Alamo Sq', 37.7763, -122.4327),
    2: ('Sutro Tower', 'Sutro', 37.7552, -122.4528),
    3: ('Pacifica', 'Pacifica', 37.6194, -122.4931),
    4: ('Point Reyes', 'Pt Reyes', 37.9960, -123.0239),
    5: ('Muir Woods', 'Muir Woods', 37.8954, -122.5782),
    6: ('Bay Bridge', 'Bay Bridge', 37.7904, -122.3872),
    7: ('Russian Hill', 'Russian Hill', 37.8021, -122.4187),
    8: ('Nob Hill', 'Nob Hill', 37.7924, -122.4103),
    9: ('Twin Peaks', 'Twin Peaks', 37.7544, -122.4477),
    12: ('Big Sur', 'Big Sur', 36.3714, -121.9017),
    13: ('Marina', 'Marina', 37.8029, -122.4484),
    14: ('Alcatraz', 'Alcatraz', 37.8267, -122.4230),
    15: ('Chinatown', 'Chinatown', 37.7907, -122.4056),
    16: ("Fisherman's Wharf", 'Wharf', 37.8087, -122.4098),
    17: ('Monterey', 'Monterey', 36.5688, -121.9654),
    18: ('Napa Valley', 'Napa', 38.4021, -122.3625),
    19: ('Santa Cruz', 'Santa Cruz', 36.9646, -122.0180),
})
LANDSCAPE_STATIONS = (20, *range(1, 20))


def landscape_station(index):
    return LANDSCAPE_STATIONS[index]


PREFS = Path.home()/'.config'/'bay-area-weather'/'settings.json'


# Each setting is editable with A or a horizontal swipe. The first four retain
# their positions for existing users. Titles are also the on-device menu.
SETTINGS = (
    ('interval','Rotation'), ('mountain','Local mountain weather'),
    ('dim','Bedtime dimming'), ('seasonal','Holiday decorations'),
    ('favorites_only','Favorites only'), ('shuffle','Shuffle rotation'),
    ('cinematic','Cinematic motion'), ('immersive','Hide details after 30s'),
    ('wildlife','Wildlife'), ('traffic','Traffic'), ('effects','Weather effects'),
    ('leds','Weather LEDs'), ('bed','Bedtime starts'), ('wake','Bedtime ends'),
    ('sunrise_light','Sunrise light'), ('saver','Low battery saver'),
    ('glance','Lift to reveal'), ('tilt','Tilt parallax'),
    ('trip_lights','Departure LEDs'), ('lead','Departure notice'),
    ('weather_mode','Weather source'), ('observed','Ocean & low clouds'),
    ('memory','Landscape memory'), ('sunset_light','Sunset glow'),
    ('collection','Wallpaper collection'), ('shadows','Moving shadows'),
    ('deep_fog','Layered fog'), ('weather_story','Weather transitions'),
    ('sound','Sound effects'), ('wallpaper_volume','Wallpaper sounds'),
    ('weather_volume','Weather sounds'), ('quiet','Quiet hours'),
    ('sound_mode','Sound mode'),
    ('rain_audio','Rain & wind'), ('thunder','Thunder'),
    ('nature_audio','Nature & wildlife'), ('city_audio','City & transport'),
    ('smart_rotation','Smart rotation'), ('weather_hints','Weather hints'),
    ('rare_moments','Rare moments'), ('seasons','Seasonal scenery'),
    ('panorama','Panoramic tilt'), ('water_motion','Water motion'),
    ('cloud_depth','Cloud depth'), ('sky_events','Sky events'),
    ('scene_cuts','Cinematic transitions'), ('glass','Weather glass'),
    ('lettering','Weather typography'), ('destination','Destination weather'),
    ('day_replay','Daily replay'),
    ('celsius','Temperature'), ('clock24','Clock format'),
)
SOUND_PRESETS = {'Nature':(True,True,True,False),'Immersive':(True,True,True,True),
                 'Weather only':(True,True,False,False),'Rain only':(True,False,False,False)}
SOUND_MODES = tuple(SOUND_PRESETS)
VOLUMES = ('wallpaper_volume','weather_volume')
TRAVEL_COLLECTIONS = ('World','India','California+','Argentina')
COLLECTIONS = ('California','Local',*TRAVEL_COLLECTIONS)
INTERVALS = (1440,60,15,5)


@lru_cache(maxsize=8)
def _deck(indices, cycle):
    deck=list(indices)
    Random(7281+cycle).shuffle(deck)
    return tuple(deck)


@dataclass
class Options:
    interval: int = 1440
    mountain: bool = False
    dim: bool = True
    seasonal: bool = True
    favorites_only: bool = False
    shuffle: bool = False
    cinematic: bool = False
    immersive: bool = False
    wildlife: bool = True
    traffic: bool = True
    effects: bool = True
    leds: bool = True
    bed: int = 22
    wake: int = 7
    sunrise_light: bool = True
    saver: bool = True
    favorites: tuple = ()
    glance: bool = True
    tilt: bool = True
    trip_lights: bool = True
    lead: int = 30
    weather_mode: str = 'Home'
    observed: bool = True
    memory: bool = True
    sunset_light: bool = True
    collection: str = 'California'
    shadows: bool = True
    deep_fog: bool = True
    weather_story: bool = True
    sound: bool = False
    wallpaper_volume: int = 20
    weather_volume: int = 20
    sound_mode: str = 'Nature'
    quiet: bool = True
    rain_audio: bool = True
    thunder: bool = True
    nature_audio: bool = True
    city_audio: bool = False
    smart_rotation: bool = False
    weather_hints: bool = True
    rare_moments: bool = True
    seasons: bool = True
    panorama: bool = True
    water_motion: bool = True
    cloud_depth: bool = True
    sky_events: bool = True
    scene_cuts: bool = True
    glass: bool = True
    lettering: bool = True
    destination: bool = False
    day_replay: bool = False
    celsius: bool = False
    clock24: bool = False

    @property
    def hourly(self):
        return self.interval == 60

    def values(self):
        return tuple(getattr(self,key) for key,_ in SETTINGS)

    def toggle(self, index, direction=1):
        key = SETTINGS[index][0]
        old = getattr(self,key)
        if key=='interval':
            self.interval=INTERVALS[(INTERVALS.index(old)+direction)%len(INTERVALS)]
        elif key in VOLUMES:
            setattr(self,key,min(100,max(0,old+direction*5)))
        elif key=='sound_mode':
            self.sound_mode=SOUND_MODES[(SOUND_MODES.index(old)+direction)%len(SOUND_MODES)]
            self.rain_audio,self.thunder,self.nature_audio,self.city_audio=SOUND_PRESETS[self.sound_mode]
        elif key=='collection':
            self.collection=COLLECTIONS[(COLLECTIONS.index(old)+direction)%len(COLLECTIONS)]
        elif key=='weather_mode':
            choices=WEATHER_MODES
            self.weather_mode=choices[(choices.index(old)+direction)%len(choices)]
        elif key=='lead':
            self.lead=(self.lead-15+direction*15)%60+15
        elif key in ('bed','wake'):
            setattr(self,key,(old+direction)%24)
        elif key=='favorites_only' and not self.favorites:
            self.favorites_only=False
        else:
            setattr(self,key,not old)

    def star(self, index):
        self.favorites=tuple(sorted(set(self.favorites) ^ {index}))
        if not self.favorites:
            self.favorites_only=False

    def scheduled(self, when, count, *, favorites=True):
        tick=slot(when,False) if self.interval==1440 else int(when.timestamp()//(self.interval*60))
        if self.interval==60:
            tick=slot(when,True)
        ids=tuple(i for i in self.favorites if i<count) if favorites and self.favorites_only else ()
        ids=ids or tuple(range(count))
        cycle,n=divmod(tick,len(ids))
        if self.shuffle:
            ids=_deck(ids,cycle)
        return tick,ids[n]

    def quiet_at(self,hour):
        return self.quiet and (hour-self.bed)%24 < (self.wake-self.bed)%24

    def bedtime(self,hour):
        return self.dim and (hour-self.bed)%24 < (self.wake-self.bed)%24

    @classmethod
    def load(cls, path=PREFS):
        try:
            obj = json.loads(path.read_text())
        except (OSError, ValueError):
            return cls()
        if not isinstance(obj, dict):
            return cls()
        result=cls(interval=60 if obj.get('hourly') is True else 1440)
        # Migrate the old shared control without changing the user's level.
        legacy=obj.get('volume')
        if type(legacy) is int and legacy in range(5,101,5):
            result.wallpaper_volume=result.weather_volume=legacy
        if obj.get('sound_mode') in SOUND_MODES:
            result.rain_audio,result.thunder,result.nature_audio,result.city_audio=SOUND_PRESETS[obj['sound_mode']]
        for key,default in vars(result).items():
            val=obj.get(key)
            if type(default) is bool and type(val) is bool:
                setattr(result,key,val)
            elif key in VOLUMES and type(val) is int and val in range(0,101,5):
                setattr(result,key,val)
            elif key=='sound_mode' and val in SOUND_MODES:
                result.sound_mode=val
            elif key=='collection' and val in COLLECTIONS:
                result.collection=val
            elif key=='weather_mode' and val in WEATHER_MODES:
                result.weather_mode=val
            elif key=='interval' and type(val) is int and val in INTERVALS:
                result.interval=val
            elif key in ('bed','wake') and type(val) is int and 0<=val<24:
                setattr(result,key,val)
            elif key=='lead' and type(val) is int and val in (15,30,45,60):
                result.lead=val
            elif key=='favorites' and isinstance(val,list):
                result.favorites=tuple(sorted({i for i in val if type(i) is int and 0<=i<20}))
        if not result.favorites:
            result.favorites_only=False
        return result

    def save(self, path=PREFS):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(vars(self), indent=2)+'\n')
        tmp.replace(path)


def slot(when, hourly):
    if hourly:
        # Count elapsed hours even across repeated and missing local DST hours.
        return int((when.timestamp() - datetime(2026,12,21,tzinfo=SF).timestamp()) // 3600)
    return (when.date() - EPOCH).days


@dataclass(frozen=True)
class Weather:
    temperature: int
    code: int
    is_day: bool
    fetched: datetime
    extremes: dict
    sun: dict = field(default_factory=dict)
    hourly: tuple = ()
    wind: float | None = None  # eastward component in km/h
    rain: float | None = None  # mm per hour
    station: int | City = 0
    speed: float | None = None
    visibility: float | None = None
    wet: float = 0.
    aqi: int | None = None
    fog: float = 0.  # scene-specific visual strength; never a WMO code override
    low_cloud: float | None = None  # percent
    humidity: float | None = None  # percent


def conditions(code, is_day):
    if code == 0:
        return ('Sunny', 'sun') if is_day else ('Clear', 'moon')
    if code in (1, 2):
        return 'Partly cloudy', 'partly'
    if code == 3:
        return 'Overcast', 'cloud'
    if code in (45, 48):
        return 'Fog', 'fog'
    if code in (51, 53, 55, 56, 57):
        return 'Drizzle', 'rain'
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return ('Showers' if code >= 80 else 'Rain'), 'rain'
    if code in (71, 73, 75, 77, 85, 86):
        return 'Snow', 'snow'
    if code in (95, 96, 99):
        return 'Thunderstorm', 'storm'
    return 'Conditions unknown', 'unknown'


def parse_weather(data, now, station=0):
    current, daily = data['current'], data['daily']
    zone = station_zone(station)
    def local(stamp):
        if isinstance(stamp, str):
            return datetime.fromisoformat(stamp).replace(tzinfo=zone)
        return datetime.fromtimestamp(stamp, zone)
    extremes = {local(day).date(): (round(high), round(low))
                for day, high, low in zip(daily['time'], daily['temperature_2m_max'],
                                          daily['temperature_2m_min'], strict=True)
                if high is not None and low is not None}
    sun = {local(rise).date(): (local(rise), local(setting))
           for rise,setting in zip(daily.get('sunrise',()),daily.get('sunset',()))
           if rise and setting}
    h = data.get('hourly', {})
    hourly = tuple((local(stamp), round(temp), conditions(code, daylight)[1],
                    round(chance) if chance is not None else None)
                   for stamp,temp,code,daylight,chance in zip(*(h.get(k, ()) for k in
                       ('time','temperature_2m','weather_code','is_day','precipitation_probability')))
                   if temp is not None and code is not None)
    direction, speed = current.get('wind_direction_10m'), current.get('wind_speed_10m')
    wind = None if direction is None or speed is None else -speed*math.sin(math.radians(direction))
    rain = current.get('precipitation')
    if rain is not None:
        rain = max(0, rain * 3600 / (current.get('interval') or 900))
    # Taper street reflections using up to three hours of modeled past rainfall.
    wet=0.
    for stamp,amount in zip(h.get('time',()),h.get('rain',())):
        age=(now.timestamp()-local(stamp).timestamp())/3600
        if amount and 0 <= age < 3:
            wet=min(1.,wet + .55*amount*(1-age/3))
    return Weather(round(current['temperature_2m']), int(current['weather_code']),
                   bool(current['is_day']), now, extremes, sun, hourly, wind, rain, station,
                   speed,current.get('visibility'),wet,
                   low_cloud=current.get('cloud_cover_low'),
                   humidity=current.get('relative_humidity_2m'))


def _forecasts(stations):
    lat = ','.join(str(LOCATIONS[k][2]) for k in stations)
    lon = ','.join(str(LOCATIONS[k][3]) for k in stations)
    url = 'https://api.open-meteo.com/v1/forecast?' + urlencode({
        'latitude': lat, 'longitude': lon,
        'current': ('temperature_2m,weather_code,is_day,precipitation,wind_speed_10m,'
                    'wind_direction_10m,visibility,cloud_cover_low,relative_humidity_2m'),
        'daily': 'temperature_2m_max,temperature_2m_min,sunrise,sunset',
        'hourly': 'temperature_2m,weather_code,is_day,precipitation_probability,rain',
        'past_days': 1,
        'temperature_unit': 'fahrenheit', 'timezone': station_zone(stations[0]).key, 'forecast_days': 2,
        'timeformat': 'unixtime',
    })
    response = subprocess.run(['curl','-fsSL','--connect-timeout','4','--max-time','10',url],
                              capture_output=True,timeout=12,check=True)
    return json.loads(response.stdout)


def _current_weather(row, now, station):
    if not 0 <= now.timestamp() - row['current']['time'] < 5400:
        raise ValueError('Not a current forecast')
    weather = parse_weather(row, now, station)
    for value in (weather.low_cloud, weather.humidity, weather.visibility,
                  weather.wind, weather.speed, weather.rain):
        if value is not None and not math.isfinite(value):
            raise ValueError('Invalid current conditions')
    return weather


def fetch_weather(station=0):
    return _current_weather(_forecasts([station]), datetime.now(SF), station)


def _landscapes(rows, now):
    if not isinstance(rows, list):
        raise ValueError('Expected a multi-location forecast')
    forecasts = {}
    for pos, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        # Open-Meteo numbers responses by request position, omitting ID 0.
        # Do not silently shift stations if a location is missing.
        default = pos if pos == 0 or len(rows) == len(LANDSCAPE_STATIONS) else None
        key = row.get('location_id', default)
        if type(key) is not int or not 0 <= key < len(LANDSCAPE_STATIONS):
            continue
        station = LANDSCAPE_STATIONS[key]
        try:
            forecasts[station] = _current_weather(row, now, station)
        except (KeyError, TypeError, ValueError, OverflowError, OSError, AttributeError):
            continue  # one broken location should not cost the other 19
    if not forecasts:
        raise ValueError('No current landscape forecasts')
    return forecasts


_landscape_lock = Lock()
_landscape_cache = {}


def fetch_landscapes():
    """All twenty scenes, keyed by station. Call off the render thread.

    Share a ten-minute snapshot across mode switches and the comparison panel.
    Retain missing rows for at most the normal 90-minute offline grace period;
    never refresh their fetched times. Network errors propagate for retry.
    """
    with _landscape_lock:
        now = datetime.now(SF).timestamp()
        valid = {k: w for k, w in _landscape_cache.items()
                 if 0 <= now - w.fetched.timestamp() < 5400}
        if not any(now - w.fetched.timestamp() < 600 for w in valid.values()):
            rows = _forecasts(LANDSCAPE_STATIONS)
            valid.update(_landscapes(rows, datetime.now(SF)))
            _landscape_cache.clear()
            _landscape_cache.update(valid)
        return valid
