"""Opt-in network location. No address, coordinates or travel log on disk."""
import asyncio
from dataclasses import dataclass
import hashlib
from ipaddress import ip_address
import json
import logging
import os
from pathlib import Path
import secrets
import subprocess
from zoneinfo import ZoneInfo

URL = 'https://ipwho.is/?fields=success,ip,city,country_code,latitude,longitude,timezone.id'
HOME_FILE = Path.home()/'.config'/'bay-area-weather'/'home-network.json'
MODE = 'Auto IP'
INTERVAL = 15 * 60
RETRY = 2 * 60
MAX_AGE = 6 * 3600
LOG = logging.getLogger('bay-weather')


@dataclass(frozen=True)
class City:
    # An immutable station key: late responses and cached sky positions cannot
    # overwrite a new city's forecast, or the fixed SF trip destination.
    name: str
    country: str
    lat: float
    lon: float
    zone: ZoneInfo

    @property
    def location(self):
        short = 'SF' if self.name == 'San Francisco' and self.country == 'US' else self.name
        return self.name, short if len(short) <= 11 else short[:10].rstrip()+'…', self.lat, self.lon


def parse(data):
    if not isinstance(data, dict) or data.get('success') is not True:
        raise ValueError('No network location')
    name, country = data.get('city'), data.get('country_code')
    lat, lon = data.get('latitude'), data.get('longitude')
    tz = data.get('timezone')
    if not (isinstance(name, str) and 1 <= len(name) <= 100 and name.isprintable()
            and any(c.isalpha() for c in name) and isinstance(country, str)
            and len(country) == 2 and country.isascii() and country.isalpha()
            and type(lat) in (int,float) and -90 <= lat <= 90
            and type(lon) in (int,float) and -180 <= lon <= 180
            and (lat or lon) and isinstance(tz, dict) and isinstance(tz.get('id'), str)
            and 0 < len(tz['id']) <= 80 and tz['id'].isascii() and tz['id'].isprintable()):
        raise ValueError('Incomplete network location')
    return City(' '.join(name.split()), country.upper(), round(lat, 2), round(lon, 2), ZoneInfo(tz['id']))


def lookup():
    # One response ties the city estimate to the public IP being checked.
    response = subprocess.run(['curl','-q','-fsS','--connect-timeout','4','--max-time','8',
                               '--max-filesize','16384','-H','Cache-Control: no-cache',URL],
                              check=True, capture_output=True, timeout=10)
    data = json.loads(response.stdout)
    if not isinstance(data,dict) or data.get('success') is not True:
        raise ValueError('Network lookup failed')
    return data


def fingerprint(data, salt):
    raw = data.get('ip')
    if not isinstance(raw,str):
        raise ValueError('Missing public IP')
    addr = ip_address(raw)
    if not addr.is_global or addr.is_multicast:
        raise ValueError('Expected a public address')
    return hashlib.sha256(salt + addr.packed).hexdigest()


def remember_home():
    # Explicit setup only. Never learn or replace the home IP while traveling.
    salt = secrets.token_bytes(16)
    record = dict(salt=salt.hex(), fingerprint=fingerprint(lookup(),salt))
    HOME_FILE.parent.mkdir(parents=True,exist_ok=True)
    tmp = HOME_FILE.with_suffix('.tmp')
    try:
        with os.fdopen(os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'w') as f:
            json.dump(record,f)
        tmp.replace(HOME_FILE)
    finally:
        tmp.unlink(missing_ok=True)


def detect():
    data = lookup()
    try:
        record = json.loads(HOME_FILE.read_text())
        salt = bytes.fromhex(record['salt'])
        if len(salt)==16 and fingerprint(data,salt)==record['fingerprint']:
            from california import REDWOOD
            return REDWOOD
    except (OSError,ValueError,KeyError,TypeError):
        pass
    return parse(data)


class Locator:
    def __init__(self):
        self.city = None
        self.status = 'Locating…'
        self.visible = False
        self.wake = asyncio.Event()
        self.generation = 0
        self.last_good = self.due = 0.

    def show(self, visible):
        self.visible = visible
        self.wake.set()

    def reset(self):
        self.generation += 1
        self.city = None
        self.status = 'Locating…'
        self.last_good = self.due = 0.
        self.wake.set()

    async def run(self, state, changed):
        loop = asyncio.get_running_loop()
        while True:
            self.wake.clear()
            if not self.visible or state.options.weather_mode != MODE:
                await self.wake.wait()
                continue
            if self.due > loop.time():
                try:
                    await asyncio.wait_for(self.wake.wait(), self.due - loop.time())
                except TimeoutError:
                    pass
                continue
            generation = self.generation
            try:
                city = await asyncio.to_thread(detect)
            except (OSError, ValueError, TypeError, KeyError, OverflowError, subprocess.SubprocessError):
                city = None
            if generation != self.generation or state.options.weather_mode != MODE:
                continue
            now = loop.time()
            if city:
                self.last_good, self.due = now, now + INTERVAL
                self.status = 'Auto IP · Home' if isinstance(city,int) else 'Auto IP'
                LOG.info('%s: city resolved; next check in 15 minutes', self.status)
            else:
                if now - self.last_good < MAX_AGE:
                    city = self.city
                self.status = 'Last city' if city else 'SF fallback'
                self.due = now + RETRY
                LOG.warning('Auto IP unavailable; %s; retrying in 2 minutes', self.status)
            self.city = city
            state.select_station(state.index)
            # A fallback can resolve to station 0 without a station change.
            state.refresh.set()
            state.extras_refresh.set()
            state.trip_refresh.set()
            state.revision += 1
            changed.set()
