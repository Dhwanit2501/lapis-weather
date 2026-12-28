"""Local, opt-in artwork collections. Only the collection mode goes on disk."""
from functools import lru_cache
from typing import NamedTuple
from unicodedata import normalize

from PIL import Image, ImageDraw
from auto_location import City, MODE
from wallpaper import SIZE, label


class View(NamedTuple):
    key: str
    name: str
    position: int
    count: int


WORLD = (('nyc','Brooklyn Bridge'), ('london','Tower Bridge'), ('mumbai','Marine Drive'),
         ('ahmedabad','Sabarmati Riverfront'), ('fuji','Mount Fuji'), ('tokyo','Tokyo'))
NEAR = (('US',40.71,-74.01,0), ('GB',51.51,-.12,1), ('IN',18.98,72.83,2),
        ('IN',23.03,72.58,3), ('JP',35.36,138.73,4), ('JP',35.68,139.69,5))


def away(station):
    # Auto IP can resolve to another nearby Bay Area city on the same network.
    return isinstance(station,City) and not (station.country=='US' and
        36.85 <= station.lat <= 38.65 and -123.3 <= station.lon <= -121.35)


@lru_cache(maxsize=2)
def collection(mode, station):
    if mode=='World':
        scenes = WORLD
    elif mode=='Local' and away(station):
        # Don't invent a specific landmark based on a city name alone. These
        # three generated views are stylistic interpretations, not map data.
        from outlook import _fit
        name = normalize('NFKD', station.name).encode('ascii','ignore').decode().strip()
        name = _fit(name or station.country,120,18,630)
        seed = station.country + ':' + station.name
        scenes = [(k+':'+seed, name+' · '+v) for k,v in
                  (('city','Skyline'),('river','River'),('hills','Hills'))]
        for country,lat,lon,i in NEAR:
            if station.country==country and abs(lat-station.lat)<.45 and abs(lon-station.lon)<.6:
                scenes.insert(0, WORLD[i])
                break
    else:
        return ()
    return tuple(View(k,n,i,len(scenes)) for i,(k,n) in enumerate(scenes))


def available(state):
    return ('California','Local','World') if state.options.weather_mode==MODE and away(state.station) else ('California','World')


def deck(state, mode=None):
    mode = mode or state.options.collection
    if mode=='Local' and state.options.weather_mode!=MODE:
        return ()
    return collection(mode,state.station if mode=='Local' else None)


@lru_cache(maxsize=10)
def thumbnail(view):
    from travel_art import draw
    from california import Options
    from weather_effects import monochrome
    im = Image.linear_gradient('L').resize(SIZE).point(lambda x: min(249,148+x))
    draw(im,view.key,2.3,False,'sun',Options())
    return monochrome(im.crop((0,0,400,215)).resize((220,118),Image.Resampling.LANCZOS))


def gallery(view, mode):
    im=Image.new('L',SIZE)
    d=ImageDraw.Draw(im)
    label(d,(14,20),view.name,21,650,'lm')
    label(d,(385,20),f'{mode}   {view.position+1}/{view.count}',15,630,'rm')
    im.paste(thumbnail(view),(90,43))
    d.rectangle((87,40,312,163),outline=255)
    for x,sign in ((63,-1),(337,1)):
        d.line(((x-sign*4,93),(x+sign*4,102),(x-sign*4,111)),fill=255,width=3)
    d.line((14,177,385,177),255)
    for x,s,anchor in ((14,'↔ Browse','lm'),(116,'↓ Collection','lm'),(234,'A Apply','lm'),(385,'Tap Close','rm')):
        label(d,(x,197),s,14,600,anchor)
    return im.point([0]*110+[255]*146,'1')
