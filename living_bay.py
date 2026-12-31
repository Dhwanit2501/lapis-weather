"""Monochrome landscape compositor: sky, light, water, scenery, atmosphere and type."""
from functools import lru_cache
from typing import NamedTuple
from math import cos, sin, pi
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from bridge_art import SIZE, bridge, terrain, shore, field, western_span, strike
from weather_effects import DROPS, PERIOD, monochrome, strike_at
from rainfall import Drop
from wallpaper import HEADER_OFFSET, text_layers, text_transmission
from wallpaper_motion import grain
import ambient
import ocean_swell
import units
import storm_depth
import weather_story
from california import Options, TRAVEL_COLLECTIONS

SEA = {0:154, 3:142, 4:142, 6:158, 10:127, 12:135, 13:145, 14:132, 16:132, 17:135, 19:157}
CELESTIAL = [(199, 46), (198, 42), (257, 56), (184, 33), (235, 38), (197, 53),
             (186, 42), (206, 30), (216, 22), (196, 29), (210, 32), (207, 38),
             (190, 38), (253, 23), (192, 29), (181, 23), (210, 36), (180, 29), (246, 35), (181, 27)]


@lru_cache(maxsize=6)
def cloud_plate(layer):
    # Periodic noise fields let clouds advect without changing direction at a seam.
    w,h=800,150
    raw=field(855+layer,(w,h),[(13,5,1),(30,12,.41),(54,24,.30),(126,53,.18)])
    raw=ImageChops.offset(raw,400,0)
    # Crossfade the small interior join, preserving horizontal detail.
    for x in range(380,420):
        column=Image.blend(raw.crop((379,0,380,h)),raw.crop((420,0,421,h)),(x-379)/41)
        raw.paste(column,(x,0))
    p=raw.load()
    for x in range(w):
        swell=sin(x*2*pi/200+layer)*10+cos(x*2*pi/80)*4
        for y in range(h):
            n=p[x,y]-128
            if layer==0:
                dist=y-86-swell-n*.35
                val=42+n*.35+y*.85+(50 if dist>0 else (23 if dist>-7 else 0))
            elif layer==1:
                dist=y-53-swell-n*.40
                val=255 if dist>0 else 31+.48*n+(53 if dist>-6 else 0)
            elif layer==2:
                dist=abs(y-70-swell*.56)-n*.28
                val=max(0, min(255, (7-dist)*24))
            else:
                dist=abs(y-100-swell*.60)-n*.21
                val=max(0, min(202, (19-dist)*9))
            p[x,y]=max(0,min(255,round(val)))
    if layer==3:
        raw=raw.filter(ImageFilter.GaussianBlur(3))
    tile=Image.new('L',(1200,h))
    tile.paste(raw,(0,0)); tile.paste(raw.crop((0,0,400,h)),(800,0))
    return tile


def drift(layer,t,speed,offset=0):
    x=(offset+round(-t*speed+layer*101))%800
    return cloud_plate(layer).crop((x,0,x+400,150))


@lru_cache(maxsize=12)
def high_strike(pos, height):
    # Above steep mountains and high rooflines, fork higher in the clouds.
    # Scale around the center of the sky opening rather than the left edge.
    bolt=strike(pos)[0].crop((0,31,400,154)).resize((276,height),Image.Resampling.BILINEAR)
    mask=Image.new('L',SIZE)
    mask.paste(bolt.point(lambda v: 255 if v>54 else 0),(74,14))
    rim=mask.filter(ImageFilter.MaxFilter(3))
    glow=mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(8))
    return mask,rim,glow


def atmosphere(index,kind,night,t,when,period,rise,setting,wind,demo,station=0,wildlife=True,pitch=0,story=None,center=None,
               volume=False,view=None,events=False,wall=None,orbit=None,extension=None):
    from sky_time import sky as timed_sky
    heavy=kind in ('rain','storm','cloud','snow')
    incoming=story and story.arriving<1 and kind in ('rain','storm')
    # The depth pass occludes the sky per pixel, not across the whole plate.
    clouded=not volume and ((heavy and not incoming) or kind=='fog')
    sky=timed_sky(index,center or CELESTIAL[index],when,rise,setting,period,clouded,t,demo=demo,station=station)
    if events and not demo:
        import sky_events
        sky_events.draw(sky,index,wall or when,t,night,kind,station,orbit,center=center)
    drift_t=t*wind + (story.drift(t) if story else 0.)
    if wildlife and not night and kind in ('sun','partly') and index in SEA:
        # Sparse, shallow wing beats above the horizon.
        d=ImageDraw.Draw(sky)
        for k in range(3):
            x=round((t*6.8+92+k*13)%597)-28
            y=round(102+k*4+4*sin(.83*t+k)-k*7)
            wing=round(2.2*cos(t*3+k*.6))
            span=5-k
            d.line([(x-span,y-wing),(x-2,y-1),(x,y+1),(x+2,y-1),(x+span,y-wing)],fill=0)
    if extension is not None:
        import panorama
        extension['sky']=panorama.outsky(sky,extension['right'],index,t,night,kind,when,period,
                                         wind,story,station,view,volume,demo)
    if volume:
        import cloud_volume
        cloud_volume.sky(sky,index,kind,night,t,when,period,wind,story,station,view)
    else:
        if heavy:
            layers=ImageChops.darker(drift(0,drift_t,3),drift(1,drift_t,8))
            if kind in ('snow','cloud') and not night:
                layers=layers.point(lambda v:min(245,v+24))
            elif night:
                layers=layers.point(lambda v:max(0,v-19))
            if incoming:
                layers=Image.blend(sky.crop((0,0,400,150)),layers,story.arriving)
            sky.paste(layers,(0,0))
        if kind in ('partly','fog'):
            mask=drift(2,drift_t,7)
            sky.paste(61 if not night else 122,(0,0),mask)
            sky.paste(249 if not night else 81,(0,-4),mask)
        if kind=='fog':
            sky.paste(198 if not night else 125,(0,0),drift(3,drift_t,4))
        if story and (story.cloud or story.rainbow):
            bank=ImageChops.darker(drift(0,drift_t,3),drift(1,drift_t,8))
            weather_story.clouds(sky,story,bank,period in ('afternoon','sunset'),night)
    flash=strike_at(t) if kind=='storm' else None
    if flash:
        age,position=flash
        pos=round(400*position)
        if index>=7:
            bolt,rim,glow=high_strike(pos,65 if index in (7,8,10) else 85)
        else:
            bolt,rim,glow=strike(pos)
        storm_depth.sky(sky,flash,bolt,rim,glow)
    # Keep the light beam, shoreline and sea level attached to the terrain.
    # Only the more distant sky should lag behind on a vertical tilt.
    if pitch:
        sky=ambient.pitch_camera(sky,-pitch*.58)
    if index==4 and (night or kind in ('fog','storm')):
        # A soft Fresnel fan moves through haze, behind the lantern and terrain.
        a=cos(2*pi*t/5)
        x=round(182+191*sin(2*pi*t/5))
        reach=abs(x-182)
        if reach>10:
            fan=Image.new('L',SIZE)
            d=ImageDraw.Draw(fan)
            y=round(61+9*a)
            h=round(2+reach*.058)
            d.polygon([(182,60),(x,y-h),(x,y+h),(182,62)],fill=round(95+34*a))
            sky=ImageChops.add(sky,fan.filter(ImageFilter.GaussianBlur(2)))
    if index in (0,6):
        if night or heavy:
            sky=ImageChops.lighter(sky,backlight(index))
        if index==0:
            sky=ImageChops.darker(sky,terrain())
            if night:
                draw=ImageDraw.Draw(sky)
                for j in range(46):
                    x=105+(j*31)%125
                    draw.point((x,142+(j*11)%9),fill=255)
    return sky,flash


@lru_cache(maxsize=2)
def backlight(index):
    # A break in the clouds silhouettes the nearer tower and its cables.
    light = Image.new('L', SIZE)
    x = 249 if index == 0 else 232
    d = ImageDraw.Draw(light)
    d.ellipse((x-42, 6, x+42, 129), fill=157)
    return light.filter(ImageFilter.GaussianBlur(16))


@lru_cache(maxsize=2)
def bay_texture(night):
    src=field(175,(456,114),[(35,20,1),(65,48,.55),(125,92,.42)])
    return src.point(lambda v:max(0,min(255,round((v-128)*.74+(37 if night else 195)))))


def sea(im,index,t,night,kind,flash,top=None,lunar=None,*,swell=None):
    top=SEA[index] if top is None else top
    d=ImageDraw.Draw(im)
    if swell is not None:
        im.paste(ocean_swell.surface(ocean_swell.COAST[index],t,night,240-top,swell),(0,top))
    else:
        # Interpolate even sheltered water: never shift the entire texture
        # one LCD pixel just because the camera crossed a rounding boundary.
        left=22+19*sin(t*.24)
        x=int(left)
        tex=bay_texture(night)
        im.paste(Image.blend(tex.crop((x,0,x+400,240-top)),
                             tex.crop((x+1,0,x+401,240-top)),left-x),(0,top))
        for k in range(104):
            y=top+1+(k*17)%68
            x=(k*97+round((4+k%4)*sin(k+t*(1.4+k%3*.16))))%413-10
            d.line((x,y,x+3+k%15,y),fill=255 if (k%4 if night else k%3==0) else 0)
    cx=CELESTIAL[index][0]
    if flash:
        age,position=flash
        cx=round(400*position)
    reflect=kind in ('sun','moon','partly')
    strength=.68
    if not flash and lunar is not None:
        reflect=reflect and lunar.moon_up and lunar.lit>.04
        cx-=round(18*sin(lunar.moon.az*pi/180))
        strength*=lunar.lit**.5
    if flash or reflect:
        if flash:
            strength=storm_depth.pulse(age,position)
        for k in range(0,64):
            x=cx+round(sin(k*5.8+t*1.73)*(k*.25+5)+cos(k*1.65+t)*3)
            w=round((3+k*.42)*strength)
            if k%4 and w>0:
                d.line((x-w,top+k,x+w,top+k),fill=255 if not flash else round((45 if night else 195)+(210 if night else 60)*strength))
    if index==10:
        # Ripples in the shaded shallows below the mountain range.
        for j in range(38):
            x=(j*79+round(4*sin(j+t*1.5)))%420-12
            y=top+2+j%9
            d.line((x,y,x+7+j%17,y), fill=155 if night else 71)
    if index in (0,6):
        piers=((82,157,8),(249,178,14)) if index==0 else ((62,160,4),(144,165,7),(232,181,14))
        for x,start,w in piers:
            for k in range(39):
                shift=round(sin(2*k+t*1.86)*(3+k*.22))
                d.line((x-w+shift,start+k,x+w+shift,start+k),fill=0 if k%5 else 166)


def plate(index,t,night,kind,when=None,traffic=True,wildlife=True):
    storm=kind=='storm'
    if index==0:
        layer,mask=bridge()
    elif index==6:
        layer,mask=western_span(night)
    elif index in (1,2):
        from urban_art import urban
        layer,mask=urban(index,t,night,storm,wildlife,traffic)
    elif index in (3,4):
        from coastal_art import coast
        layer,mask=coast(index,t,night,storm)
    elif index==5:
        from redwood_art import redwoods
        layer,mask=redwoods(t,night,storm)
    elif index==7:
        from lombard_art import lombard
        layer,mask=lombard(t,night,storm,when=when,traffic=traffic)
    elif index==8:
        from cable_car_art import cable_car
        layer,mask=cable_car(t,night,storm,when=when,traffic=traffic)
    elif index==9:
        from twin_peaks_art import twin_peaks
        layer,mask=twin_peaks(t,night,storm,when=when,traffic=traffic)
    elif index==10:
        from tahoe_art import tahoe
        layer,mask=tahoe(t,night,storm)
    elif index==11:
        from yosemite_art import yosemite
        layer,mask=yosemite(t,night,storm)
    elif index in (12,17):
        from pacific_art import pacific
        layer,mask=pacific(index,t,night,storm,traffic)
    elif index in (13,15):
        from city_art import city
        layer,mask=city(index,t,night,storm,wildlife)
    elif index in (14,16):
        from waterfront_art import waterfront
        layer,mask=waterfront(index,t,night,storm,wildlife)
    elif index in (18,19):
        from getaway_art import getaway
        layer,mask=getaway(index,t,night,storm)
    else:
        raise ValueError(f'Unknown scene: {index}')
    return layer,mask


@lru_cache(maxsize=12)
def shadow(step):
    # Raking light on the foreground reverses as the sun crosses the sky.
    row=bytes(round(255-52*abs(step/12)*(x/399 if step<0 else 1-x/399)) for x in range(400))
    return Image.frombytes('L',SIZE,row*240)


@lru_cache(maxsize=4)
def lit_blocks(level):
    # Progressively switch whole groups of windows, not random pixels.
    m=grain().crop((0,0,80,60)).point(lambda v:255 if v<level else 0)
    return m.resize(SIZE,Image.Resampling.NEAREST)


def _coast_camera(im,t,distance,tilt,smooth):
    # Slow automatic drift can otherwise step every wave and rock at once.
    # Manual camera and the panorama join keep their native pixel anchors.
    if not smooth or not distance or tilt:
        return ambient.camera(im,t,distance,tilt)
    offset=distance*sin(t*.083)
    left=int(offset//1)
    return Image.blend(ambient.camera(im,0,0,left),ambient.camera(im,0,0,left+1),offset-left)


def landscape(im,index,t,night,kind,wind,solar,when,options,tilt=0):
    args=when,options.traffic,options.wildlife
    layer,mask=plate(index,t,night,kind,*args)
    if solar:
        shade,lights=solar
        if 0<lights<255 and index in (1,2,6,7,9,13,14,15,16,18,19):
            other,_=plate(index,t,not night,kind,*args)
            day,dusk=(other,layer) if night else (layer,other)
            layer=Image.composite(dusk,day,lit_blocks(lights))
        if shade and kind in ('sun','partly','unknown'):
            layer=ImageChops.multiply(layer,shadow(shade))
            # Cast the silhouette onto the ground and water below. Its length
            # and direction follow the sun, vanishing at solar noon.
            if abs(shade)>=3:
                cast=Image.new('L',SIZE)
                h=abs(shade)
                cast.paste(mask,(-shade,2+h//2))
                cast=ImageChops.subtract(cast,mask)
                im.paste(28,mask=cast.point([0]*255+[h*8]))
    if options.cinematic or tilt:
        im=_coast_camera(im,t,3 if options.cinematic else 0,-tilt*.80,index in ocean_swell.COAST)
    im.paste(layer,mask=mask)
    if index==0:
        im=ImageChops.darker(im,shore())
    if index in (0,6) and night:
        d=ImageDraw.Draw(im)
        for x in range(1,400,13):
            y=round(140-.065*x) if index==0 else round(141-.105*x)
            d.point((x,y),fill=255)
        for x,y in ([(239,20),(260,20),(77,86)] if index==0 else [(221,24),(243,24),(138,81)]):
            d.line((x-1,y,x+1,y),fill=255)
    if kind=='fog' and not options.deep_fog and not options.cloud_depth:
        # Leave the foreground darker than the ridge disappearing into mist.
        im.paste(178 if not night else 114,(0,17),drift(3,t*wind+19,6))
    return im


@lru_cache(maxsize=1)
def drops():
    rng=Random(544)
    return [(rng.randrange(445),rng.random(),rng.randrange(3),rng.random()) for _ in range(185)]


def precipitate(im,t,kind,mode,wind=None,rate=None,sample=None,camera=(0,0)):
    d=ImageDraw.Draw(im)
    storm=kind=='storm'
    tilt = -(.24 if storm else .07) if wind is None else max(-.42,min(.42,wind/65))
    if sample:
        tilt = sample.tilt
    density = 129 if storm else 91
    if rate is not None and kind!='snow':
        base=42 if storm else 26
        if sample and sample.gain<.35:
            base*=sample.gain/.35
        density = min(185,round(base+46*rate**.5))
    # Near snow and spray travel further than fine rain. Keep the final
    # foreground impact plane locked to the confirmed screen/LED coordinate.
    cx,cy=camera
    offsets=tuple((round(cx*f),round(cy*f)) for f in (.18,.56,1.16))
    for k,(base,seed,z,drift_speed) in enumerate(drops()):
        if k>=density:
            break
        snow=kind=='snow'
        speed=(13+z*10) if snow else (94+z*57)
        pan,lift=offsets[z]
        y=round((seed*247 + t*speed+lift)%247)-19
        x=round((base+pan+(y-lift)*tilt+sin(t*.8+k)*(9 if snow else 3))%425)-12
        if mode!='photo' and ((y<74+HEADER_OFFSET and (x>265 or (x<164 and mode in ('full','idle')))) or
                              (mode in ('full','idle') and y>174 and (x<250 or (mode=='full' and x>292)))):
            continue
        if snow:
            radius=z+1
            d.ellipse((x-radius,y-radius,x+radius,y+radius),fill=255,outline=0)
            continue
        length=5+5*z
        if sample:
            length=round(length * (.35 + .85*sample.gain**2))
        dx=round(-length*tilt*(.9+drift_speed*.25))
        if z>=1:
            d.line((x+1,y,x+1-dx,y+length),fill=0)
        d.line((x,y,x-dx,y+length),fill=255 if y<84 or y>138 or z>=1 else 0)
    if kind!='snow':
        # Keep the landing coordinate fixed through each gust. Only the
        # descending trajectory, tail and impact footprint vary with size.
        beads = sample.drops if sample else (
            Drop((t-at+2)%PERIOD-2, col*50+shift, 1, False) for at,col,shift in DROPS)
        for age,x,size,splash in beads:
            speed, length = ((142,5),(185,9),(237,14))[size]
            if age < 0:
                pan,lift=offsets[size]
                depth=min(1.,-age*speed/165)
                y=round(206+age*speed+lift*depth)
                if y < -3:
                    continue
                x += round(age*speed*tilt+pan*depth)
                tail=x-round(length*tilt)
                d.line((tail,y-length,x,y),fill=0,width=2)
                d.line((tail,y-length,x,y),fill=255)
                if size:
                    d.ellipse((x-size,y-size-1,x+size,y+size),fill=255)
            elif age < (.16,.22,.30)[size]:
                r=round(1+size+age*(25+11*size))
                d.arc((x-r,205,x+r,209),0,180,fill=255)
                if splash and .04<age<.21:
                    h=round(5*sin((age-.04)*pi/.17))
                    for sign in (-1,1):
                        d.point((x+sign*r,206-h),fill=255)


@lru_cache(maxsize=1)
def forest_light():
    layer=Image.new('L',SIZE)
    d=ImageDraw.Draw(layer)
    d.polygon([(172,22),(220,22),(278,147),(197,122)],fill=77)
    return layer.filter(ImageFilter.GaussianBlur(9))


TONES = [max(0,min(255,round((v-128)*1.48+128))) for v in range(256)]


@units.formatted_cache(maxsize=6)
def ink_masks(when, reading, name, index, count, mode, demo):
    foreground, edge = text_layers(when, reading, name, index, count, mode, demo)
    return foreground.convert('1'), ImageChops.invert(edge).convert('1')


def draw(index, when, reading, name, count, mode, demo, t, night, period=None,
         rise=None, setting=None, weather=None, seasonal=True, options=None, tide=0., ferry=None, fade_step=0, tilt=0, layers=None, sample=None, *, split=False):
    import daily_motion
    import microclimate
    options=options or Options()
    units.use(options)
    from scene_moments import behind, front
    kind=reading[2] if reading else 'unknown'
    view=layers.travel if layers else None
    wall=layers.wall if layers else None
    wipe=layers.wipe if layers else None
    orbit=layers.orbit if layers else None
    destination=bool(layers and layers.destination and weather and demo is None)
    hud_time=when
    if destination and weather:
        # render() hands us local art time. Keep the independent clock above
        # the picture in the user's time zone, including across date lines.
        hud_time=layers.hud_time or when
    if demo is not None or not options.effects:
        layers=None
        if demo is None:
            sample=None
    if layers is not None:
        from california import conditions
        kind=conditions(weather.code,weather.is_day)[1] if weather else 'unknown'
    story=layers.story if layers else None
    if view:
        name,index,count=view.name,view.position,view.count
        if destination:
            name+=f"  ·  {when:%H:%M} {units.degrees(weather.temperature)}"
        elif options.destination and options.collection in TRAVEL_COLLECTIONS and demo is None:
            name+='  ·  Home sky'
    if not view and demo is None and options.weather_mode=='Hybrid' and mode in ('full','idle'):
        from california import conditions
        condition=conditions(weather.code,weather.is_day)[0] if weather else 'Offline'
        name=f'{name}  ·  {condition}'
    station=getattr(weather,'station',0)
    if not options.effects and demo is None:
        kind='moon' if night else 'sun'
        weather=None
    period=period or ('night' if night else 'afternoon')
    wind=getattr(weather,'wind',None)
    drift_factor=1 if wind is None else max(-2.6,min(2.6,wind/12))
    solar=None
    if demo is None and rise and setting:
        hours=(when-rise).total_seconds()/3600
        remaining=(setting-when).total_seconds()/3600
        lights=round(255*max(0,min(1,.5-min(hours,remaining)*1.5)))
        shade=round(12*(hours-remaining)/max(1,hours+remaining)) if min(hours,remaining)>=0 else 0
        solar=(shade,lights)
    tilt,pitch=tilt if isinstance(tilt,tuple) else (tilt,0)
    # Use the hidden toolbar rows as overscan. The angle sensor keeps its
    # calibrated range; only the virtual foreground lens gets more travel.
    horizontal=max(-1.,min(1.,tilt/22))
    vertical=max(-1.,min(1.,pitch/14))
    tilt=round(28*horizontal)
    pitch=round(19*vertical)
    pan=lift=0
    extension=None
    if options.panorama and (horizontal or vertical):
        import panorama
        pan,lift=panorama.displacement(horizontal,vertical)
        if pan:
            # Cinematic drift may outweigh the first few pixels of a lean.
            dx=pan+round(tilt-6*sin(t*.083) if options.cinematic else tilt)
            extension={'right':dx<0}
    center=None
    if view:
        from travel import draw as draw_destination, SKY_CENTERS
        center=SKY_CENTERS.get(view.key)
    im,flash=atmosphere(11 if view else index,kind,night,t,when,period,rise,setting,drift_factor,demo is not None,
                        station,options.wildlife,pitch,story,center,options.cloud_depth,view,
                        options.sky_events,wall,orbit,extension)
    swell=None
    if view:
        if options.cinematic or tilt:
            im=ambient.camera(im,t,3 if options.cinematic else 0,-tilt*.80)
        draw_destination(im,view.key,t,night,kind,options,tilt)
        if options.effects:
            import place_weather
            place_weather.draw(im,view.key,when,t,night,kind,weather,options,tilt)
    else:
        ocean=layers.marine if layers else None
        if index in SEA:
            if ocean:
                import marine
                measured=marine.tide(index,when,ocean)
                if measured is not None:
                    tide=measured
            top=SEA[index]-round(tide*4)
            lunar=None
            if night and demo is None and kind in ('moon','partly'):
                from celestial import ephemeris
                lunar=ephemeris(int(when.timestamp()//60),station)
            if index in ocean_swell.COAST and options.effects and options.water_motion:
                import water_motion
                swell=water_motion.sea_state(index,when,kind,weather,ocean)
                if extension is not None:
                    extension['swell']=swell
            sea(im,index,t,night,kind,flash,top,lunar,swell=swell)
            if swell is None and (not ocean or not marine.draw(im,index,t,ocean,top,when)):
                microclimate.water(im,index,t,night,kind,weather,top)
        if not options.deep_fog and getattr(weather,'fog',0):
            from atmosphere import rolling_fog
            rolling_fog(im,index,t,night,weather)
        motion=dict(when=when,traffic=options.traffic,wildlife=options.wildlife)
        behind(im,index,t,night,kind,ferry=ferry,**motion)
        im=landscape(im,index,t,night,kind,drift_factor,solar,when,options,tilt)
        if options.shadows and not night and (kind in ('sun','partly') or
                                             (kind=='cloud' and not options.cloud_depth)):
            import sun_shadows
            # Keep direct light on architecture, but only project the cloud
            # bank that is actually in the sky. The depth pass owns its shadow.
            light=kind
            cover=story.cloud if story else 0.
            if options.cloud_depth and kind=='partly':
                light='sun'
                cover=.2+.8*cover
            sun_shadows.draw(im,index,t,weather,when,rise,setting,light,
                             offset=story.drift(t) if story else 0.,cover=cover)
        if ocean is not None and index in SEA:
            marine.shoreline(im,index,t,tide,night)
            if options.memory:
                from terrain import shoreline
                shoreline(im,index,t,ocean,when,night)
        if not options.deep_fog and getattr(weather,'fog',0):
            from atmosphere import crossing
            crossing(im,index,t,night,weather)
        daily_motion.city(im,index,t,when,night,options.traffic)
        front(im,index,t,night,kind,**motion)
        if options.seasons:
            ambient.season(im,index,when)
        if layers and layers.terrain:
            from terrain import draw as draw_terrain
            draw_terrain(im,index,t,layers.terrain,weather)
        ground=layers.terrain if layers else None
        if options.seasons:
            import seasonal_landscape
            growth=seasonal_landscape.draw(im,index,when,t,night,kind,weather,options,tilt,ground)
            if extension is not None:
                extension['growth']=growth
        if demo is None and options.rare_moments and not (story and story.rainbow):
            import rare_events
            rare_events.draw(im,index,when,t,night,kind,weather,options,(tilt,pitch),wall)
        # Local rain can wet a depicted street even if the landmark's weather
        # station is dry. Avoid duplicating the terrain layer's branch drips.
        if options.memory and weather and weather.wet > .08 and weather.temperature > 32:
            if not ground or max(ground.drip,ground.melt) <= .04:
                from terrain import draw_drips
                draw_drips(ImageDraw.Draw(im), index, t, weather.wet)
        if weather:
            microclimate.foreground(im,index,t,night,kind,weather,layers.haze if layers else 0.,
                                    depth=options.deep_fog and (kind=='fog' or weather.fog>.01))
        if night or period in ('dawn','twilight'):
            import night_life
            night_life.draw(im,index,t,when,weather,kind,options,station)
        # Near pedestrians and storefronts occlude distant window lighting.
        if options.traffic:
            import city_life
            city_life.draw(im,index,when,t,night,kind,weather,options,(tilt,pitch))
        if kind in ('rain','storm') or sample:
            import rain_surfaces
            rain_surfaces.draw(im,index,t,weather,sample,night)
        if weather:
            import weather_detail
            weather_detail.draw(im,index,when,t,night,kind,weather,options,(tilt,pitch),ground,
                                defer_glass=True)
        if flash:
            storm_depth.reflect(im,index,t,flash)
        if options.deep_fog and (kind=='fog' or getattr(weather,'fog',0)>.01):
            import depth_fog
            depth_fog.draw(im,index,t,weather,night)
    if options.water_motion and options.effects:
        import water_motion
        water_motion.draw(im,index,when,t,night,kind,weather,options,tilt,tide,ferry,
                          layers.marine if layers else None,sample,view,pan=(pan,pitch+lift),swell=swell)
    if options.cloud_depth and (options.effects or demo is not None):
        import cloud_volume
        cloud_volume.foreground(im,index,kind,night,t,when,period,weather,options,story,view)
    if flash:
        storm_depth.illuminate(im,flash)
    if not view and index==5 and flash:
        # The forest canopy occludes most of a bolt: light the clearing instead.
        strength=storm_depth.pulse(*flash)
        im=ImageChops.add(im,forest_light().point(lambda v:round(v*strength)))
    if not pan and (options.cinematic or tilt):
        smooth=view.key in ocean_swell.BEACHES if view else index in ocean_swell.COAST
        im=_coast_camera(im,t,-6 if options.cinematic else 0,tilt,smooth)
    if pitch:
        im=ambient.pitch_camera(im,pitch)
        if (pitch>0 and period=='night' and kind in ('moon','unknown') and demo is None
                and not getattr(weather,'fog',0) and not (story and story.cloud)):
            # The new band is above the existing art, not a magnified top row.
            # Continue the local star catalog into the exposed sky. Keep any
            # canopy, tree trunks and towers in front of the existing sky.
            from sky_time import overhead
            reveal=pitch-round(.58*pitch)
            if reveal:
                drift=sin(t*.083) if options.cinematic else 0
                dx=round(-tilt*.8+3*drift)+round(tilt-6*drift)
                strip=overhead(11 if view else index,int(when.timestamp()//60),station)
                im.paste(strip.crop((40-dx,24-reveal,440-dx,24)),(0,0))
    if pan or lift:
        panorama.draw(im,index,view,horizontal,vertical,t,night,kind,options,
                      raw=True,extension=extension,waterline=top if not view and index in SEA else None)
    plane=Plane(im,index,view,when,hud_time,reading,name,count,mode,demo,t,night,kind,weather,
                seasonal,options,fade_step,tilt,pitch,pan,lift,wipe,wind,sample)
    if split:
        return plane
    return plane.finish(im,t,sample)


class Plane(NamedTuple):
    """An unscreened view, before any touchable glass, rain or lettering."""
    art: Image.Image
    index: int
    view: object
    when: object
    hud_time: object
    reading: object
    name: str
    count: int
    mode: str
    demo: object
    t: float
    night: bool
    kind: str
    weather: object
    seasonal: bool
    options: Options
    fade_step: int
    tilt: int
    pitch: int
    pan: int
    lift: int
    wipe: object
    wind: object
    sample: object

    def finish(self,im,t,sample):
        return _finish(im,self.index,self.view,self.when,self.hud_time,self.reading,self.name,self.count,
                       self.mode,self.demo,t,self.night,self.kind,self.weather,self.seasonal,self.options,
                       self.fade_step,self.tilt,self.pitch,self.pan,self.lift,self.wipe,self.wind,sample)


def _finish(im,index,view,when,hud_time,reading,name,count,mode,demo,t,night,kind,weather,
            seasonal,options,fade_step,tilt,pitch,pan,lift,wipe,wind,sample):
    from seasonal_art import decorate
    units.use(options)
    if options.glass and (options.effects or demo is not None):
        import window_glass
        im=im.copy()  # Keep the outgoing terrain clean for a later scene change.
        window_glass.draw(im,t,when,kind,weather,sample,(tilt,pitch),wipe,night=night)
    if mode=='full' and fade_step>=30 and demo is None:
        mode='idle'
    if mode!='photo':
        strength=text_transmission(hud_time,reading,name,index,count,mode,demo)
        if fade_step and mode=='full':
            idle=text_transmission(hud_time,reading,name,index,count,'idle',demo)
            strength=Image.blend(strength,idle,fade_step/30)
        im=ImageChops.multiply(im,strength)
    frame=monochrome(im.point(TONES))
    if kind in ('rain','storm','snow') or sample:
        canopy=not view and index==5 and kind!='snow'
        if canopy:
            dry=frame.copy()
        precipitate(frame,t,'rain' if sample and kind!='storm' else kind,mode,wind,
                    getattr(weather,'rain',None),sample,(tilt,pitch))
        if canopy:
            import rain_surfaces
            dx=round(tilt-6*sin(t*.083) if options.cinematic else tilt)
            rain_surfaces.intercept(frame,index,dry,dx+pan,pitch+lift)
    if seasonal:
        decorate(frame,when,t,'full' if mode=='idle' else mode)
    if mode!='photo':
        foreground,keep=ink_masks(hud_time,reading,name,index,count,mode,demo)
        overlay=ImageChops.lighter(ImageChops.darker(frame,keep),foreground)
        if fade_step and mode=='full':
            # Dissolve only the scene counter and its progress line.
            ink,clear=ink_masks(hud_time,reading,name,index,count,'idle',demo)
            idle=ImageChops.lighter(ImageChops.darker(frame,clear),ink)
            frame=ambient.fade_text(overlay,idle,fade_step)
        else:
            frame=overlay
        if options.lettering and options.effects:
            import window_glass
            accented=frame.convert('L')
            window_glass.lettering(accented,foreground.convert('L'),t,when,kind,weather,night,options)
            frame=monochrome(accented)
    return frame
