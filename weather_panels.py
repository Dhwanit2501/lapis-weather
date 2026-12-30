"""Native one-bit hourly forecast and wallpaper settings pages."""
from functools import lru_cache
from itertools import islice

from PIL import Image, ImageDraw, ImageOps

from wallpaper import SIZE, font, icon, label
from weather_preview import CHOICES, SECONDS
from california import SETTINGS, SOUND_PRESETS, VOLUMES
import units


def _page(title, action, title_size=25):
    layer = Image.new('L', SIZE)
    d = ImageDraw.Draw(layer)
    label(d, (44, 29), title, title_size, 660, 'lm')
    d.line((16, 47, 383, 47), fill=255)
    d.line((16, 179, 383, 179), fill=255)
    for x, width, key, hint in ((16, 21, 'A', action), (302, 34, 'Tap', 'Close')):
        d.rounded_rectangle((x, 188, x+width, 208), 6, outline=255)
        label(d, (x+width//2, 198), key, 13, 680, 'mm')
        label(d, (x+width+7, 198), hint, 15, 570, 'lm')
    return layer, d


def _finish(layer):
    # Threshold the antialiased type and icons once, without grayscale dithering.
    return layer.point([0] * 110 + [255] * 146, '1')


@lru_cache(maxsize=8)
def preview(selected):
    layer,d=_page('Weather preview','Play')
    d.polygon(((18,16),(18,38),(36,27)),fill=255)
    label(d,(383,28),f'{SECONDS} sec',16,620,'rm')
    for i,choice in enumerate(CHOICES):
        x=10+192*(i%2)
        y=65+32*(i//2)
        active=i==selected
        if active:
            d.rounded_rectangle((x,y-15,x+187,y+14),8,fill=255)
        glyph=icon(choice.icon).resize((25,25),Image.Resampling.LANCZOS)
        layer.paste(glyph if active else ImageOps.invert(glyph),(x+6,y-13))
        d.text((x+37,y),choice.label,0 if active else 255,font(17,630),anchor='lm')
    label(d,(194,198),'Swipe to select',15,610,'mm')
    return _finish(layer)


def _column(layer, d, x, hour, temp, kind, chance):
    label(d, (x, 65), hour, 15, 610, 'mm')
    layer.paste(ImageOps.invert(icon(kind)), (x-15, 74))
    label(d, (x, 121), temp, 26, 660, 'mm')
    if chance is None:
        label(d, (x, 156), '—', 14, anchor='mm')
        return
    # Center the whole drop and percentage, including three-digit chances.
    value = f'{chance}%'
    left = x - round((font(14, 560).getlength(value) + 13) / 2)
    d.polygon([(left+4, 149), (left, 156), (left+8, 156)], fill=255)
    d.ellipse((left, 153, left+8, 161), fill=255)
    label(d, (left+13, 156), value, 14, 560, 'lm')


@lru_cache(maxsize=4)
def _forecast_page(location, hours, alert=False, status=''):
    if font(25,660).getlength(location)>211:
        location=location.replace("Fisherman's Wharf",'The Wharf')
    size=25
    if status:
        from outlook import _fit
        while size>16 and font(size,660).getlength(location)>193:
            size-=1
        location=_fit(location,193,size,660)
    layer, d = _page(location, 'Settings',size)
    d.ellipse((17, 17, 34, 34), fill=255)
    d.polygon([(18, 29), (33, 29), (26, 39)], fill=255)
    d.ellipse((22, 22, 29, 29), fill=0)
    space=382-round(font(25,660).getlength(location))-50
    hint='‹ Alerts   ·   Click: Atlas' if alert else 'Click: Atlas'
    if font(14,650).getlength(hint)>space:
        hint='‹ NWS  ·  Click: Atlas' if alert else 'Click: Atlas'
    if status:
        label(d,(384,14),status,13,650,'rm')
        hint='‹ NWS · Click: Atlas' if alert else 'Click: Atlas'
    label(d, (384, 33 if status else 30), hint, 14, 650, 'rm')
    label(d,(206,198),'↑ Gallery   ↓ Plan   ↔ Week',13,600,'mm')
    if hours:
        for i, entry in enumerate(hours):
            x = 200 + (2*i + 1 - len(hours)) * 32
            if i:
                for y in range(60, 169, 4):
                    d.point((x-32, y), fill=255)
            _column(layer, d, x, *entry)
    else:
        cloud = ImageOps.invert(icon('cloud')).resize((48, 48))
        layer.paste(cloud, (176, 64))
        d.line((183, 71, 215, 103), fill=0, width=6)
        d.line((183, 71, 215, 103), fill=255, width=2)
        label(d, (200, 132), 'Forecast offline', 20, 610, 'mm')
    return _finish(layer)


def forecast(frame, when, weather, location, alert=False, status=''):
    """Show the next six future readings, in the clock's time zone."""
    now = when.timestamp()
    # Compare instants, not Pacific wall times, across the repeated fall hour.
    upcoming = (entry for entry in getattr(weather, 'hourly', ())
                if entry[0].timestamp() > now)
    hours = tuple((units.hour(dt.astimezone(when.tzinfo).hour),
                   units.degrees(temp), kind, chance)
                  for dt, temp, kind, chance in islice(upcoming, 6))
    return _forecast_page(location, hours, alert, status).copy()


def _value(key, value):
    if key == 'interval':
        return {1440:'Daily',60:'Hourly',15:'15 min',5:'5 min'}[value]
    if key in VOLUMES:
        return f'{value}%'
    if key in ('weather_mode','collection','sound_mode'):
        return value
    if key=='lead':
        return f'{value} min'
    if key in ('wake','bed'):
        return units.hour(value)
    if key=='celsius':
        return '°C' if value else '°F'
    if key=='clock24':
        return '24-hour' if value else '12-hour'
    return 'On' if value else 'Off'


@lru_cache(maxsize=12)
def _settings_page(values, selected, stars):
    # Keep the old setting IDs and allow five-row pages without reindexing.
    starts=(*range(0,33,4),37,41,45,50,len(SETTINGS))
    group=next(i for i,end in enumerate(starts[1:]) if selected<end)
    start=starts[group]
    rows=starts[group+1]-start
    compact=rows==5
    title=('Settings','Playback','Scene details','Light & power','Motion & trips',
           'Living weather','Landscapes','Sound','Sound details','Living scenes',
           'Depth & sky','Lens & replay','Units & clock')[group]
    layer, d = _page(title, 'Change')
    for y, knob in ((20, 23), (28, 31), (36, 25)):
        d.line((16, y, 36, y), fill=255, width=2)
        d.ellipse((knob-3, y-3, knob+3, y+3), fill=255)
    label(d, (382, 28), f'{group+1} / {len(starts)-1}', 16, 610, 'rm')
    hint='Click: Sound demo' if group in (7,8) else ('Hold A: Sound' if group==0 else '↑ ↓ Select   ‹ › Edit')
    if group==11:
        hint=('Click: Play today' if values[49] else 'Opt in · RAM only') if selected==49 else (
            'A + swipe: Wipe' if selected==46 else '↑ ↓ Select   ‹ › Edit')
    label(d,(210,198),hint,14,600,'mm')
    for row in range(rows):
        i=start+row
        key,name=SETTINGS[i]
        value=values[i]
        y=61+row*26 if compact else 65+row*32
        half=12 if compact else 14
        ink = 0 if i == selected else 255
        if i == selected:
            d.rounded_rectangle((10, y-half, 389, y+half), 8, fill=255)
        d.text((21, y), name, ink, font(17, 610), anchor='lm')
        text=_value(key,value)
        if key=='sound_mode' and values[33:37]!=SOUND_PRESETS[value]:
            text='Custom · '+value
        if key=='quiet' and value:
            bed,end=values[12:14]
            text=(f'{bed:02}:00 – {end:02}:00' if bed!=end else 'Off · same hours')
        if key in VOLUMES:
            d.rounded_rectangle((221,y-3,319,y+3),3,outline=ink)
            if value:
                d.rounded_rectangle((223,y-1,223+round(.94*value),y+1),1,fill=ink)
        if key=='collection' and value=='Local' and values[20]!='Auto IP':
            text='Local · needs Auto IP'
        if key=='mountain' and values[20]!='Home':
            text='On in Home' if value else 'Off in Home'
        if key=='favorites_only' and not stars:
            text='Add favorites first'
        if isinstance(value,bool) and text in ('On','Off'):
            d.text((332, y), text, ink, font(15, 610), anchor='rm')
            d.rounded_rectangle((342, y-9, 377, y+9), 9, outline=ink, width=2,
                                fill=ink if value else None)
            x = 368 if value else 351
            d.ellipse((x-5, y-5, x+5, y+5), fill=255-ink if value else ink)
        else:
            d.text((376,y),text,ink,font(15,635),anchor='rm')
    return _finish(layer)


@lru_cache(maxsize=16)
def _notice(message):
    width=round(font(16,640).getlength(message))+34
    im=Image.new('L',(width,34))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,width-2,32),11,outline=255,width=2)
    label(d,(width//2,16),message,16,640,'mm')
    return _finish(im)


def notice(frame,message):
    overlay=_notice(message)
    frame=frame.copy()
    frame.paste(overlay,((400-overlay.width)//2,92))
    return frame


def settings(frame, values, selected, stars=False):
    return _settings_page(values,selected,stars).copy()
