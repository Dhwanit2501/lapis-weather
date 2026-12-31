"""On-demand weather atlas. Frame generation never waits for a data provider."""
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
import asyncio
import logging
import math
import time

from PIL import Image, ImageDraw

from california import SF, LOCATIONS, REDWOOD, TRAVEL_COLLECTIONS, fetch_landscapes, landscape_station
from wallpaper import SIZE, font, label

LOG = logging.getLogger('bay-weather')
PAGES = ('radar','local','marine','terrain','sun','air','stars','planets')
TITLES = ('Bay radar','Microclimates','Ocean & tides','Field notes',
          'Sunrise & sunset','Air quality','Stargazing','Planets & Moon')
COAST = (0,3,4,6,12,14,16,17,19)
# Refresh time and absolute cache cutoff. Individual upstream readings have
# their own observation age checks, independent of the time a fetch finished.
LIMITS = {'radar':(300,900), 'local':(600,5400), 'metar':(600,5400),
          'marine':(300,1800), 'terrain':(900,3600),
          'landmark':(600,5400), 'orbit':(14400,86400)}


def target(index, page, offset=0):
    if page=='marine':
        start=index if index in COAST else 3
        return COAST[(COAST.index(start)+offset)%len(COAST)]
    if page=='terrain':
        return (index+offset)%20
    return 0


def stations(options,index):
    """Return the station of the displayed reading and of the illustrated sky."""
    site=landscape_station(index)
    if options.collection in TRAVEL_COLLECTIONS and options.weather_mode!='Redwood City':
        return 0,0
    if options.weather_mode=='Redwood City':
        return REDWOOD,REDWOOD
    if options.weather_mode=='Hybrid':
        return 0,site
    if options.weather_mode=='Landscape' or (options.mountain and index in (10,11)):
        return site,site
    return 0,0


@dataclass(frozen=True)
class Layers:
    weather: object
    marine: object = None
    terrain: object = None
    haze: float = 0.
    story: object = None
    travel: object = None
    hint: str = ''
    wall: datetime | None = None
    destination: bool = False
    orbit: object = None
    wipe: tuple | None = None
    hud_time: datetime | None = None


class Atlas:
    def __init__(self):
        self.data={}
        self.due={}
        self.wake=asyncio.Event()
        self.focus=None
        self.errors=set()

    def get(self,source,index,when):
        stamp,item=self.data.get((source,index),(0,None))
        if 0 <= when.timestamp()-stamp < LIMITS[source][1]:
            return item
        return None

    def select(self,visible,ui,index,*,orbit=False):
        o=ui.options
        page=PAGES[ui.section] if ui.page=='detail' else ui.page
        away=bool(getattr(ui,'view',None))
        landmark=None
        if away and o.destination and o.collection in TRAVEL_COLLECTIONS and not page:
            from destinations import SITES
            if ui.view.key in SITES:
                landmark=ui.view.key
        focus=(index,page,ui.offset,'Home' if away else o.weather_mode,o.observed,o.memory,o.effects and not away,
               ui.state.demo is not None,landmark,orbit and o.sky_events and not page) if visible else None
        if focus!=self.focus:
            self.focus=focus
            self.wake.set()

    def wanted(self):
        if self.focus is None:
            return ()
        index,page,offset,mode,observed,memory,effects,demo,landmark,orbit=self.focus
        if demo:
            return ()
        jobs=[]
        if landmark:
            jobs.append(('landmark',landmark))
        if orbit:
            jobs.append(('orbit',0))
        if page in ('radar','marine','terrain','local'):
            jobs.append((page,target(index,page,offset)))
        if mode in ('Landscape','Hybrid'):
            jobs.append(('local',0))
        if effects and observed:
            jobs.append(('metar',0))
            if index in COAST:
                jobs.append(('marine',index))
        if effects and memory:
            jobs.append(('terrain',index))
        return tuple(dict.fromkeys(jobs))

    @staticmethod
    def fetch(source,index):
        when=datetime.now(SF)
        if source=='landmark':
            from destinations import fetch
            return fetch(index)
        if source=='orbit':
            import sky_events
            return sky_events.fetch()
        if source=='local':
            return fetch_landscapes()
        if source=='metar':
            from atmosphere import fetch_metar
            return fetch_metar()
        if source=='radar':
            import radar
            return radar.fetch()
        if source=='marine':
            import marine
            return marine.fetch(index,when)
        import terrain
        return terrain.fetch(index,when)

    async def run(self,state,changed):
        # Coalesce swipes. One in-flight job per source so moving rapidly
        # through the gallery cannot queue a burst of twenty station calls.
        loop=asyncio.get_running_loop()
        jobs={}
        async def update(key):
            source,index=key
            try:
                result=await asyncio.to_thread(self.fetch,source,index)
                if result is None:
                    raise ValueError('empty result')
                self.data[key]=(datetime.now(SF).timestamp(),result)
                self.errors.discard(key)
                self.due[key]=loop.time()+LIMITS[source][0]
                note=f'{len(result)} locations' if isinstance(result,dict) else 'updated'
                LOG.info('Atlas %s/%s: %s',source,'art' if source=='landmark' else index,note)
            except Exception as exc:
                LOG.warning('Atlas %s/%s unavailable: %s',source,'art' if source=='landmark' else index,type(exc).__name__)
                self.errors.add(key)
                self.due[key]=loop.time()+(1800 if source=='orbit' else 90)
            finally:
                jobs.pop(source,None)
                state.revision+=1
                changed.set()
                self.wake.set()
        try:
            while True:
                self.wake.clear()
                focus=self.focus
                if focus:
                    await asyncio.sleep(.35)
                    if focus!=self.focus:
                        continue
                delay=3600
                for key in self.wanted():
                    source=key[0]
                    if source in jobs:
                        continue
                    due=self.due.get(key,0)-loop.time()
                    if due>0:
                        delay=min(delay,due)
                        continue
                    jobs[source]=asyncio.create_task(update(key))
                try:
                    await asyncio.wait_for(self.wake.wait(),delay)
                except TimeoutError:
                    pass
        finally:
            tasks=tuple(jobs.values())
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)


def _glyph(d,x,y,n,c):
    def line(*coords):
        d.line([(x+a,y+b) for a,b in coords],c,2)
    def circle(dx,dy,r,filled=False):
        d.ellipse((x+dx-r,y+dy-r,x+dx+r,y+dy+r),outline=c,fill=c if filled else None)
    if n==0:
        circle(0,0,10); circle(0,0,6); line((0,0),(7,-7));circle(-4,3,1,True)
    elif n==1:
        line((-10,-6),(-3,-10),(4,-6),(10,-9),(10,6),(4,10),(-3,6),(-10,9),(-10,-6))
        for a,b in [(-3,-9),(4,-6)]: line((a,b),(a,b+15))
    elif n==2:
        for b in (-6,0,6):
            line(*[(a,b+round(1.6*math.sin(a*.45))) for a in range(-10,11)])
    elif n==3:
        line((-11,7),(-2,-9),(7,7),(-11,7));line((2,-2),(6,-6),(12,7),(6,7))
        line((-5,-2),(-2,0),(1,-2))
    elif n==4:
        d.arc((x-6,y-3,x+6,y+9),180,360,c,2)
        line((-11,4),(11,4));line((-7,8),(7,8))
        for a in (-1,0,1): line((6*a,-5+abs(a)*2),(9*a,-10+abs(a)*4))
    elif n==5:
        for a,b in ((2,-5),(6,1),(-1,7)):
            line((-10,b),(a,b));d.arc((x+a-3,y+b-5,x+a+3,y+b),200,450,c,2)
    elif n==6:
        for a,b,r in ((-3,1,8),(7,-6,4),(6,7,3)):
            d.polygon([(x+a,y+b-r),(x+a+2,y+b-2),(x+a+r,y+b),(x+a+2,y+b+2),
                       (x+a,y+b+r),(x+a-2,y+b+2),(x+a-r,y+b),(x+a-2,y+b-2)],fill=c)
    else:
        circle(0,0,8);line((-11,4),(11,-4));circle(9,-8,1,True)


def _native(im):
    return im if im.mode=='1' else im.point([0]*110+[255]*146,'1')


@lru_cache(maxsize=16)
def menu(section,location):
    layer=Image.new('L',SIZE)
    d=ImageDraw.Draw(layer)
    label(d,(15,20),'Weather Atlas',23,660,'lm')
    from outlook import _fit
    label(d,(384,21),_fit(location,182,15),15,600,'rm')
    d.line((15,38,385,38),255)
    for n,title in enumerate(TITLES):
        x=13+n%2*190
        y=58+(n//2)*35
        ink=0 if n==section else 255
        if not ink:
            d.rounded_rectangle((x-4,y-15,x+186,y+15),7,fill=255)
        _glyph(d,x+14,y,n,ink)
        d.text((x+34,y),title,ink,font(16,620),anchor='lm')
    d.line((15,183,385,183),255)
    for x,s,anchor in ((15,'↕ ↔  Select','lm'),(200,'A  Open','mm'),(385,'Tap  Close','rm')):
        label(d,(x,199),s,14,610,anchor)
    return _native(layer)


def waiting(name,failed):
    im=Image.new('L',SIZE)
    d=ImageDraw.Draw(im)
    label(d,(16,21),name,22,660,'lm')
    d.line((15,39,385,39),255)
    label(d,(200,92),'Data unavailable' if failed else 'Updating…',21,630,'mm')
    label(d,(200,125),'Will retry automatically' if failed else 'Checking the latest report',15,530,'mm')
    return im


def footer(layer,section,golden=False):
    im=layer.convert('L') if layer.mode!='L' else layer.copy()
    d=ImageDraw.Draw(im)
    d.rectangle((0,185,399,239),fill=0)
    if not im.crop((16,181,384,185)).getbbox():
        d.line((15,185,385,185),255)
    if golden:
        left,middle='↔  Activity','↓  Leave by'
    else:
        left=f'‹  {section+1} / {len(PAGES)}  ›'
        middle='A  Atlas'
        if PAGES[section] in ('marine','terrain'):
            middle='↕ Site     A  Atlas'
    for x,s,anchor in ((15,left,'lm'),(200,middle,'mm'),(385,'Tap  Close','rm')):
        label(d,(x,199),s,14,610,anchor)
    return _native(im)


def detail(ui,wall,index):
    import sky_outlook
    state=ui.state
    golden=ui.page=='golden'
    section=PAGES.index('stars') if golden else ui.section
    page=PAGES[section]
    site=target(index,page,ui.offset)
    data=state.atlas.get(page,site,wall) if page in LIMITS else None
    if page in LIMITS and data is None:
        layer=waiting(TITLES[section],(page,site) in state.atlas.errors)
    elif page=='radar':
        import radar
        layer=radar.panel(data,wall,time.monotonic())
    elif page=='marine':
        import marine
        layer=marine.panel(data,wall)
    elif page=='terrain':
        import terrain
        layer=terrain.panel(data,wall)
    elif page=='local':
        import atmosphere
        layer=atmosphere.panel(data,wall)
    elif page=='planets':
        import planetarium
        layer=planetarium.render(wall,state.station)
    else:
        layer=sky_outlook.render(state.sky_data(state.station,wall),wall,
                                 LOCATIONS[state.station][0],page)
    return footer(layer,section,golden)


def travel_layers(state,view,when,weather):
    # Only fixed art keys are allowed in this cache, never Auto IP seeds.
    if state.options.destination and state.options.collection in TRAVEL_COLLECTIONS:
        from destinations import SITES, station
        if view.key in SITES:
            local=state.atlas.get('landmark',view.key,when)
            if (local and local.station==station(view.key) and
                    0<=when.timestamp()-local.fetched.timestamp()<5400):
                return Layers(local,travel=view,destination=True)
    return Layers(weather,travel=view)


def layers(state,index,when,weather):
    """Keep the desktop reading separate from the illustrated weather in Hybrid."""
    options=state.options
    if options.weather_mode=='Hybrid':
        weather=state.local(landscape_station(index),when)
    if not options.effects:
        return Layers(weather)
    source=state.atlas
    marine=hills=None
    haze=0.
    if options.observed:
        import atmosphere
        reports=source.get('metar',0,when)
        from auto_location import City
        city=getattr(weather,'station',None)
        if isinstance(city,City):
            lat,lon=LOCATIONS[landscape_station(index)][2:]
            if abs(lat-city.lat)>.55 or abs(lon-city.lon)>.65:
                reports=None
        weather=atmosphere.enrich(weather,index,reports,when)
        marine=source.get('marine',index,when)
    if options.memory:
        hills=source.get('terrain',index,when)
        if hills:
            now=when.timestamp()
            stale_gauge=hills.gauge and not 0<=now-hills.gauge.stamp<=21600
            stale_snow=hills.snow and not 0<=now-hills.snow.stamp<=43200
            if stale_gauge or stale_snow:
                from dataclasses import replace
                hills=replace(hills,gauge=None if stale_gauge else hills.gauge,
                              snow=None if stale_snow else hills.snow)
    if weather:
        sky=state.sky_data(weather.station,when)
        if sky:
            now=when.timestamp()
            row=next((a for a in sky.air if a.start<=now<a.start+3600),None)
            if row:
                # Particles also reduce contrast when the aggregate AQI is low.
                haze=max(0.,min(1.,max(((row.pm25 or 0)-8)/65,((row.pm10 or 0)-25)/180)))
    return Layers(weather,marine,hills,haze)


def sunset(pixels,data,when):
    from sky_outlook import sunset_score
    score=sunset_score(data,when)
    if score is None or score<=60:
        return pixels
    weight=(score-60)/40
    return [[min(255,r+round(30*weight)),min(255,g+round((7-i)*2*weight)),
             min(255,b+round(i*2*weight))] for i,(r,g,b) in enumerate(pixels)]
