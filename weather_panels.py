"""Native one-bit hourly forecast and wallpaper settings pages."""
from functools import lru_cache
from itertools import islice

from PIL import Image, ImageDraw, ImageOps

from wallpaper import SIZE, font, icon, label
from california import SETTINGS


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


def _column(layer, d, x, hour, temp, kind, chance):
    label(d, (x, 65), hour, 15, 610, 'mm')
    layer.paste(ImageOps.invert(icon(kind)), (x-15, 74))
    label(d, (x, 121), f'{temp}°', 26, 660, 'mm')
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
    hours = tuple((dt.astimezone(when.tzinfo).strftime('%I %p').lstrip('0'),
                   temp, kind, chance)
                  for dt, temp, kind, chance in islice(upcoming, 6))
    return _forecast_page(location, hours, alert, status).copy()


def _value(key, value):
    if key == 'interval':
        return {1440:'Daily',60:'Hourly',15:'15 min',5:'5 min'}[value]
    if key=='weather_mode':
        return value
    if key=='lead':
        return f'{value} min'
    if key in ('wake','bed'):
        return f'{value%12 or 12} {"AM" if value<12 else "PM"}'
    return 'On' if value else 'Off'


@lru_cache(maxsize=12)
def _settings_page(values, selected, stars):
    group=selected//4
    title=('Settings','Playback','Scene details','Light & power','Motion & trips','Living weather')[group]
    layer, d = _page(title, 'Change')
    for y, knob in ((20, 23), (28, 31), (36, 25)):
        d.line((16, y, 36, y), fill=255, width=2)
        d.ellipse((knob-3, y-3, knob+3, y+3), fill=255)
    label(d, (382, 28), f'{group+1} / {len(SETTINGS)//4}', 16, 610, 'rm')
    label(d,(210,198),'↑ ↓ Select   ‹ › Edit',14,600,'mm')
    for i in range(group*4,group*4+4):
        key,name=SETTINGS[i]
        value=values[i]
        y=65+(i%4)*32
        ink = 0 if i == selected else 255
        if i == selected:
            d.rounded_rectangle((10, y-14, 389, y+15), 8, fill=255)
        d.text((21, y), name, ink, font(17, 610), anchor='lm')
        text=_value(key,value)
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


def settings(frame, values, selected, stars=False):
    return _settings_page(values,selected,stars).copy()
