"""Render the README images offline, with example values and no personal settings."""
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image

import bay_area_weather as app
import gallery
import planetarium
import weather_atlas as atlas
import weather_panels
from california import SF, Weather, conditions, landscape_station

OUT = Path(__file__).resolve().parent / 'docs' / 'images'
# Only the area above the system toolbar belongs in screenshots.
CROP = (0, 0, 400, 215)


def save(frame, name):
    frame.crop(CROP).resize((800, 430), Image.Resampling.NEAREST).save(OUT / name)


def landscape(index, hour, code, temp, phase, minute=18):
    when = datetime(2026, 3, 14, hour, minute, tzinfo=SF)
    weather = Weather(temp, code, 8 <= hour < 19, when,
                      {when.date(): (temp+5, temp-8)}, station=landscape_station(index),
                      wind=9, rain=2 if code in (61, 95) else None, fog=.7 if code==45 else 0)
    return app.render(when.date(), index, weather, minute=when.time(), phase=phase)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, index, hour, code, temp, phase in (
        ('golden-gate', 0, 14, 0, 62, 5.2), ('tahoe', 10, 9, 73, 28, 4.4),
        ('point-reyes', 4, 22, 0, 47, .95), ('yosemite', 11, 15, 0, 58, 23.1),
        ('cable-car', 8, 16, 2, 56, 9.), ('pacifica', 3, 10, 45, 53, 9.5),
    ):
        save(landscape(index, hour, code, temp, phase), name+'.png')
    now = datetime(2026, 3, 14, 14, 18, tzinfo=SF)
    hourly = tuple((now.replace(minute=0)+timedelta(hours=i), temp, conditions(code,i<5)[1], chance)
                   for i,(temp,code,chance) in enumerate(((62,0,0),(61,1,5),(60,2,15),
                                                         (58,3,30),(56,61,80),(54,61,70)),1))
    w = Weather(62, 0, True, now, {}, hourly=hourly)
    save(weather_panels.forecast(None, now, w, 'San Francisco'), 'forecast.png')
    save(gallery.render(11, (3,11), app.NAMES), 'gallery.png')
    save(atlas.menu(0,'San Francisco'), 'atlas.png')
    save(atlas.footer(planetarium.render(now.replace(hour=21)),7), 'planetarium.png')
    # Real frames from the app, sampled at 12.5 fps. No camera or extra window.
    frames = [landscape(0, 20, 95, 49, i*.08).crop(CROP).resize((800,430),Image.Resampling.NEAREST)
              for i in range(70)]
    frames[0].save(OUT / 'storm.gif', save_all=True, append_images=frames[1:],
                   duration=80, loop=0, disposal=1, optimize=False)


if __name__ == '__main__':
    main()
