"""Render the README offline with fixed examples, never the user's settings or data."""
from datetime import datetime, timedelta
from math import sin, tau
from pathlib import Path

from PIL import Image

import bay_area_weather as app
import day_replay
import destinations
import gallery
import planetarium
import travel
import units
import weather_atlas as atlas
import weather_hint
import weather_panels
from california import SETTINGS, SF, Options, Weather, conditions, landscape_station
from outlook import Outlook

OUT = Path(__file__).resolve().parent / 'docs' / 'images'
# Show only the part of a native frame above the system toolbar.
CROP = (0, 0, 400, 215)
NOW = datetime(2026, 3, 14, 14, 18, tzinfo=SF)
METRIC = Options(celsius=True, clock24=True)


def enlarge(frame):
    return frame.crop(CROP).resize((800, 430), Image.Resampling.NEAREST)


def save(frame, name):
    enlarge(frame).save(OUT / (name+'.png'))


def animate(name, render, count, ms):
    first = enlarge(render(0))
    frames = (enlarge(render(i*ms/1000)) for i in range(1, count))
    first.save(OUT / (name+'.gif'), save_all=True, append_images=frames,
               duration=ms, loop=0, disposal=1, optimize=False)


def landscape(index, hour, code, temp, phase, *, minute=18, tilt=0, options=None,
              view=None, mode='full', forecast=None, destination=None):
    when = NOW.replace(hour=hour, minute=minute)
    w = Weather(temp, code, 8 <= hour < 19, when, {when.date(): (temp+5, temp-8)},
                station=0 if view else landscape_station(index), wind=9,
                rain=2 if code in (61, 95) else None, fog=.7 if code==45 else 0)
    hint = weather_hint.describe(when, w, forecast) if forecast else ''
    sky = w
    if destination is not None:
        station = destinations.station(view.key)
        local = when.astimezone(station.zone)
        sky = Weather(destination, 0, 7 <= local.hour < 19, local, {}, station=station)
    layers = atlas.Layers(sky, travel=view, hint=hint, wall=sky.fetched,
                          destination=destination is not None)
    return app.render(when.date(), index, w, minute=when.timetz(), phase=phase,
                      mode=mode, options=options, tilt=tilt, layers=layers)


def collections():
    # Native-resolution contact sheets: show every scene, not just the featured ones.
    views = {}
    for name, slug in (('California','california'), ('California+','california-plus'),
                       ('India','india'), ('World','world'), ('Argentina','argentina')):
        deck = travel.collection(name, None) or (None,)*len(app.NAMES)
        sheet = Image.new('1', (804, ((len(deck)+1)//2)*219-4))
        for i, view in enumerate(deck):
            key = view.key if view else i
            night = key in (4, 14, 15, 'tokyo', 'iceland', 'paris', 'singapore',
                            'amritsar', 'sealink', 'griffith', 'hongkong', 'dubai',
                            'obelisco', 'puertomadero')
            frame = landscape(0 if view else i, 21 if night else 14, 0, 52 if night else 64,
                              6.3, view=view, mode='idle')
            sheet.paste(frame.crop(CROP), (404*(i%2), 219*(i//2)))
            if view:
                views[key] = view
        sheet.save(OUT / ('scenes-'+slug+'.png'))
    return views


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    views = collections()
    for name, index, hour, code, temp, phase in (
        ('golden-gate', 0, 14, 0, 62, 5.2), ('tahoe', 10, 9, 73, 28, 4.4),
        ('point-reyes', 4, 22, 0, 47, .95), ('yosemite', 11, 15, 0, 58, 23.1),
        ('cable-car', 8, 16, 2, 56, 9.), ('pacifica', 3, 10, 45, 53, 9.5),
    ):
        save(landscape(index, hour, code, temp, phase), name)
    save(landscape(0, 21, 0, 52, 5., view=views['iceland']), 'northern-lights')
    save(landscape(0, 21, 0, 52, 7., view=views['taj'], destination=86,
                   options=Options(collection='India', destination=True)), 'taj-mahal')
    # At 15:10 the first wet interval starts in 20 minutes, at 15:30.
    start = NOW.replace(hour=15, minute=0).timestamp()
    data = Outlook(periods=tuple((start+i*900, rate, False)
                                 for i, rate in enumerate((0, 0, .6), 1)))
    save(landscape(12, 15, 3, 68, 6.3, minute=10, options=METRIC, forecast=data), 'countdown')
    selected = next(i for i, (key, _) in enumerate(SETTINGS) if key=='clock24')
    save(weather_panels.settings(None, METRIC.values(), selected), 'units-clock')
    units.use(METRIC)
    hourly = tuple((NOW.replace(minute=0)+timedelta(hours=i), temp, conditions(code,i<5)[1], chance)
                   for i,(temp,code,chance) in enumerate(((62,0,0),(61,1,5),(60,2,15),
                                                         (58,3,30),(56,61,80),(54,61,70)),1))
    w = Weather(62, 0, True, NOW, {}, hourly=hourly)
    save(weather_panels.forecast(None, NOW, w, 'San Francisco'), 'forecast')
    units.use(Options())
    save(gallery.render(3, (3,11), app.NAMES), 'gallery')
    save(atlas.menu(7,'San Francisco'), 'atlas')
    save(atlas.footer(planetarium.render(NOW.replace(hour=21, minute=45)),7), 'planetarium')
    save(weather_panels.preview(4), 'weather-preview')
    journal = day_replay.Journal()
    for i in range(25):
        stamp = NOW.replace(hour=8, minute=0)+timedelta(minutes=i*30)
        sample = Weather(51+min(i,12), 3 if i<8 else 1, stamp.hour<19, stamp, {})
        journal.update(True, 0, stamp, sample)
    save(journal.start(0, 17, None).frame(19., Options(day_replay=True), app.render), 'daily-replay')
    # Sample real app motion, not a zoom or pan of a still image.
    animate('storm', lambda t: landscape(0, 20, 95, 49, t), 100, 50)
    animate('surf', lambda t: landscape(0, 14, 1, 62, t+1, view=views['halfmoon'],
                                       mode='idle'), 120, 50)
    animate('tilt', lambda t: landscape(0, 14, 0, 62, t+5.2, mode='idle',
                                        tilt=(22*sin(tau*t/8), 5*sin(tau*t/4))), 160, 50)


if __name__ == '__main__':
    main()
