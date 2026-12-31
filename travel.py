"""Local, opt-in artwork collections. Only the collection mode goes on disk."""
from functools import lru_cache
from typing import NamedTuple
from unicodedata import normalize

from PIL import Image, ImageDraw
from auto_location import City, MODE
from wallpaper import SIZE, font, label
from california import TRAVEL_COLLECTIONS
import global_art, india_art, west_art, travel_art
import world_more, india_more, west_more, argentina_art


class View(NamedTuple):
    key: str
    name: str
    position: int
    count: int


ORIGINAL = (('nyc','Brooklyn Bridge'), ('london','Tower Bridge'), ('mumbai','Marine Drive'),
         ('ahmedabad','Sabarmati Riverfront'), ('fuji','Mount Fuji'), ('tokyo','Tokyo'))
# The order of the first six keys is part of the existing rotation.
WORLD=ORIGINAL+global_art.SCENES+world_more.SCENES
INDIA=india_art.SCENES+india_more.SCENES
WEST=west_art.SCENES+west_more.SCENES
ARGENTINA=argentina_art.SCENES
BOOKS={'World':WORLD,'India':INDIA,'California+':WEST,'Argentina':ARGENTINA}
ARTISTS={key:artist for artist in (global_art,india_art,west_art,world_more,india_more,west_more,argentina_art)
         for key,_ in artist.SCENES}
NEAR = (('US',40.71,-74.01,0), ('GB',51.51,-.12,1), ('IN',18.98,72.83,2),
        ('IN',23.03,72.58,3), ('JP',35.36,138.73,4), ('JP',35.68,139.69,5),
        ('CH',46.6,7.98,6), ('FR',48.86,2.29,7), ('IT',45.44,12.33,8),
        ('AU',-33.86,151.22,9), ('IS',64.15,-21.94,10), ('AE',25.2,55.27,11))
REGIONAL=(('IN',18.92,72.83,INDIA[0]), ('IN',21.84,73.72,INDIA[1]),
          ('IN',23.03,72.58,INDIA[2]), ('IN',27.18,78.04,INDIA[3]),
          ('IN',24.58,73.68,INDIA[4]), ('IN',23.84,69.52,INDIA[5]),
          ('US',34.13,-116.31,WEST[0]), ('US',36.46,-116.87,WEST[1]),
          ('US',41.4,-122.2,WEST[2]), ('US',39.31,-123.8,WEST[4]),
          ('US',36.56,-118.75,WEST[5]))


# Leave room for the tallest spires and summits even with the low-sun arc.
SKY_CENTERS={'unity':(151,35),'taj':(140,29),'gateway':(186,26),
             'alps':(152,32),'paris':(174,30),'venice':(189,36),
             'dubai':(162,32),'shasta':(163,28),'sydney':(176,34),
             'jaipur':(139,32),'varanasi':(258,32),'goa':(147,32),'kashmir':(159,29),
             'somnath':(147,37),'amritsar':(147,30),'sealink':(155,33),'bigben':(153,34),
             'kyoto':(151,33),'rockies':(154,29),'amsterdam':(145,31),'lakeshasta':(147,28),
             'berkeley':(139,32),'sanjose':(151,25),'carmel':(141,30),'sandiego':(151,27),
             'obelisco':(156,33),'colon':(150,27),'puertomadero':(236,32),'iguazu':(207,33),
             'mendoza':(151,27),'lanin':(153,31),'aconcagua':(151,27),'laslenas':(148,27),
             'cardones':(207,35),'peritomoreno':(208,33),'ushuaia':(158,32),'valdes':(207,37),
             'ischigualasto':(174,29),'bariloche':(150,27),'ibera':(182,37)}


def draw(im,key,t,night,kind,options,tilt=0):
    artist=ARTISTS.get(key,travel_art)
    artist.draw(im,key,t,night,kind,options,tilt)


def away(station):
    # Auto IP can resolve to another nearby Bay Area city on the same network.
    return isinstance(station,City) and not (station.country=='US' and
        36.85 <= station.lat <= 38.65 and -123.3 <= station.lon <= -121.35)


@lru_cache(maxsize=5)
def collection(mode, station):
    if mode in BOOKS:
        scenes=BOOKS[mode]
    elif mode=='Local' and away(station):
        # Don't invent a specific landmark based on a city name alone. These
        # three generated views are stylistic interpretations, not map data.
        from outlook import _fit
        name = normalize('NFKD', station.name).encode('ascii','ignore').decode().strip()
        name = _fit(name or station.country,120,18,630)
        seed = station.country + ':' + station.name
        scenes = [(k+':'+seed, name+' · '+v) for k,v in
                  (('city','Skyline'),('river','River'),('hills','Hills'))]
        from destinations import SITES
        for landmark in world_more.SCENES+india_more.SCENES+west_more.SCENES+ARGENTINA:
            country,lat,lon,_=SITES[landmark[0]]
            if station.country==country and abs(lat-station.lat)<.25 and abs(lon-station.lon)<.3:
                scenes.insert(0,landmark)
                break
        for country,lat,lon,landmark in REGIONAL:
            if station.country==country and abs(lat-station.lat)<.35 and abs(lon-station.lon)<.45:
                scenes.insert(0,landmark)
                break
        for country,lat,lon,i in NEAR:
            if station.country==country and abs(lat-station.lat)<.45 and abs(lon-station.lon)<.6:
                scenes.insert(0, WORLD[i])
                break
    else:
        return ()
    return tuple(View(k,n,i,len(scenes)) for i,(k,n) in enumerate(scenes))


def available(state):
    local=state.options.weather_mode==MODE and away(state.station)
    return ('California',)+(('Local',) if local else ())+TRAVEL_COLLECTIONS


def deck(state, mode=None):
    mode = mode or state.options.collection
    if mode=='Local' and state.options.weather_mode!=MODE:
        return ()
    return collection(mode,state.station if mode=='Local' else None)


@lru_cache(maxsize=10)
def thumbnail(view):
    from california import Options
    from weather_effects import monochrome
    im = Image.linear_gradient('L').resize(SIZE).point(lambda x: min(249,148+x))
    draw(im,view.key,2.3,False,'sun',Options())
    return monochrome(im.crop((0,0,400,215)).resize((220,118),Image.Resampling.LANCZOS))


def gallery(view, mode):
    im=Image.new('L',SIZE)
    d=ImageDraw.Draw(im)
    position=f'{mode}   {view.position+1}/{view.count}'
    width=354-font(15,630).getlength(position)
    size=next((s for s in range(21,12,-1) if font(s,650).getlength(view.name)<=width),12)
    label(d,(14,20),view.name,size,650,'lm')
    label(d,(385,20),position,15,630,'rm')
    im.paste(thumbnail(view),(90,43))
    d.rectangle((87,40,312,163),outline=255)
    for x,sign in ((63,-1),(337,1)):
        d.line(((x-sign*4,93),(x+sign*4,102),(x-sign*4,111)),fill=255,width=3)
    d.line((14,177,385,177),255)
    for x,s,anchor in ((14,'↔ Browse','lm'),(116,'↓ Collection','lm'),(234,'A Apply','lm'),(385,'Tap Close','rm')):
        label(d,(x,197),s,14,600,anchor)
    return im.point([0]*110+[255]*146,'1')
