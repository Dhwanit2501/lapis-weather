"""Composable clock, weather, and place overlays for a one-bit desktop wallpaper."""
from functools import lru_cache
import math
from pathlib import Path

from weather_effects import animate, monochrome
import units

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

SIZE = (400, 240)
HEADER_OFFSET = 6  # Extra top clearance, shared with the weather accents.
MODES = ('full', 'minimal', 'photo')
FONT_PATH = Path(__file__).resolve().parent / 'fonts' / 'Inter.ttf'


@lru_cache(maxsize=24)
def font(size, weight):
    typeface = ImageFont.truetype(str(FONT_PATH), size)
    typeface.set_variation_by_axes([min(32, max(14, size)), weight])
    return typeface


def label(draw, xy, value, size, weight=600, anchor='lt'):
    face = font(size, weight)
    draw.text(xy, value, fill=255, font=face, anchor=anchor)
    return draw.textbbox(xy, value, font=face, anchor=anchor)


def icon(kind):
    # Render at 2x, then downsample before the panel's final monochrome pass.
    im = Image.new('L', (60, 60), 255)
    d = ImageDraw.Draw(im)
    if kind in ('sun', 'partly'):
        x, y = (30, 30) if kind == 'sun' else (22, 18)
        radius = 11 if kind == 'sun' else 9
        d.ellipse((x-radius, y-radius, x+radius, y+radius), outline=0, width=3)
        for a in range(0, 360, 45):
            theta = math.radians(a)
            d.line([(round(x+r*math.cos(theta)), round(y+r*math.sin(theta)))
                    for r in (radius+5, radius+10)], fill=0, width=3)
    if kind == 'moon':
        d.ellipse((12, 11, 49, 49), fill=0)
        d.ellipse((24, 5, 55, 40), fill=255)
        d.line((44, 15, 44, 25), fill=0, width=2)
        d.line((39, 20, 49, 20), fill=0, width=2)
    if kind in ('partly', 'cloud', 'fog', 'rain', 'snow', 'storm'):
        dy = 3 if kind in ('partly', 'cloud') else -5
        d.line([(10, 39+dy), (50, 39+dy)], fill=0, width=3)
        d.arc((6, 25+dy, 22, 39+dy), 80, 267, fill=0, width=3)
        d.arc((17, 14+dy, 43, 39+dy), 180, 332, fill=0, width=3)
        d.arc((39, 21+dy, 56, 39+dy), 220, 450, fill=0, width=3)
        d.polygon([(13, 36+dy), (12, 29+dy), (20, 27+dy), (24, 20+dy), (33, 18+dy),
                   (41, 25+dy), (49, 25+dy), (53, 33+dy), (49, 36+dy)], fill=255)
    if kind == 'fog':
        d.line((10, 43, 49, 43), fill=0, width=3)
        d.line((18, 50, 42, 50), fill=0, width=3)
    elif kind == 'rain':
        for x in (17, 31, 45):
            d.line((x, 41, x-4, 50), fill=0, width=3)
    elif kind == 'storm':
        d.polygon([(31, 34), (22, 46), (30, 46), (26, 57), (41, 42), (33, 42), (37, 34)], fill=0)
    elif kind == 'snow':
        for x in (17, 31, 45):
            d.ellipse((x-2, 44, x+2, 48), fill=0)
    elif kind == 'unknown':
        d.line((20, 30, 40, 30), fill=0, width=3)
    return im.resize((30, 30), Image.Resampling.LANCZOS)


def clock_module(layer, when):
    d = ImageDraw.Draw(layer)
    stamp, _, half = units.clock(when).partition(' ')
    end = label(d, (12, 12), stamp, 51, 570)[2]
    if half:
        label(d, (end + 4, 39), half, 11, 680)
    label(d, (16, 61), f"{when:%A}, {when:%b} {when.day}", 14, 580)


def weather_module(layer, reading, demo=None):
    d = ImageDraw.Draw(layer)
    if reading is None:
        label(d, (384, 17), 'Weather', 14, anchor='rt')
        label(d, (384, 36), 'Unavailable', 12, anchor='rt')
        return
    temp, condition, kind, high_low = reading[:4]
    station = reading[4] if len(reading) > 4 else 'SF'
    start = label(d, (386, 13), units.degrees(temp), 36, 650, 'rt')[0]
    glyph = ImageOps.invert(icon(kind))
    layer.paste(glyph, (start - 33, 12))
    if demo is not None:
        tour=len(reading)>6 and reading[6]
        caption = 'Clear night' if kind == 'moon' and not tour else condition
        label(d, (384, 47), caption, 14, 650, 'rt')
        seconds = reading[4] if len(reading)>4 else 10
        step = reading[5] if len(reading)>5 else f'{demo+1}/8'
        name='SOUND' if tour else 'DEMO'
        label(d, (384, 65), f'{name}  {step}   ·   {seconds}s', 12, 670, 'rt')
        return
    caption = f'{station}  ·  {condition}'
    label(d, (384, 47), caption, 11 if len(caption)>18 else 13, 650, 'rt')
    if high_low:
        high, low = high_low
        label(d, (384, 65), f'H {units.degrees(high)}   L {units.degrees(low)}', 12, 590, 'rt')
    if len(reading)>5 and reading[5]:
        hint=reading[5]
        size=12 if font(12,620).getlength(hint)<=142 else 11
        label(d,(384,81 if high_low else 65),hint,size,620,'rt')


def place_module(layer, name, index, count, show_counter=True):
    d = ImageDraw.Draw(layer)
    # Small geographical marker and a carousel indicator, without a footer bar.
    d.ellipse((15, 185, 27, 197), fill=255)
    d.polygon([(15, 192), (27, 192), (21, 202)], fill=255)
    d.ellipse((19, 189, 23, 193), fill=0)
    if '  ·  ' in name or font(18,630).getlength(name)>225:
        # A hybrid caption keeps the weather belonging to the picture by its
        # pin, distinct from the SF reading at the top. Never cover the counter.
        size=next((s for s in range(17,10,-1) if font(s,630).getlength(name)<=224),11)
        label(d,(35,194),name,size,630,'lm')
    else:
        label(d, (35, 185), name, 18, 630)
    if not show_counter:
        return
    if count > 14:
        # A compact position counter keeps the skyline visible on larger rotations.
        label(d, (384,187), f'{index+1:02} / {count}', 14, 670, 'rt')
        d.rounded_rectangle((270,191,321,194), radius=1, fill=255)
        d.rectangle((271,192,320,193), fill=0)
        d.rectangle((271,192,271+round(49*(index+1)/count),193),fill=255)
        return
    step = 8 if count > 9 else 10
    x = 384 - (count - 1) * step - 15
    for i in range(count):
        if i == index:
            d.rounded_rectangle((x, 192, x+14, 196), radius=2, fill=255)
            x += step + 10
        else:
            d.ellipse((x, 192, x+4, 196), fill=255)
            x += step


@units.formatted_cache(maxsize=6)
def text_layers(when, reading, name, index, count, mode, demo):
    overlay = Image.new('L', SIZE)
    if mode in ('full','idle'):
        clock_module(overlay, when)
    weather_module(overlay, reading, demo)
    # Move the header as one unit before placing the fixed footer.
    overlay = ImageChops.offset(overlay, 0, HEADER_OFFSET)
    if mode in ('full','idle'):
        if demo is None:
            place_module(overlay, name, index, count, show_counter=mode=='full')
        else:
            d=ImageDraw.Draw(overlay)
            tour=len(reading)>6 and reading[6]
            label(d,(15,185),'‹   Swipe for sounds   ›' if tour else '‹   Swipe for effects   ›',15,650)
            label(d,(384,185),'Tap to exit',15,690,'rt')
    mask = overlay.point([0] * 110 + [255] * 146)
    # A one-pixel keyline prevents isolated dither dots breaking the letterforms.
    clear = mask.filter(ImageFilter.MaxFilter(3))
    return mask, clear


# Use the existing one-pixel keyline as the seed. Close narrow gaps between
# letters, leave unused rows and corners alone, and feather only the last few
# pixels. The all-white exterior is neutral for grayscale multiplication.
_SHADE = [255-min(236,round(v*3.2)) for v in range(256)]


@units.formatted_cache(maxsize=12)
def text_transmission(when, reading, name, index, count, mode, demo):
    edge = text_layers(when, reading, name, index, count, mode, demo)[1]
    density = edge.filter(ImageFilter.BoxBlur(3))
    return density.point(_SHADE).filter(ImageFilter.GaussianBlur(1.8))


@units.formatted_cache(maxsize=8)
def _base_photo(data, args):
    gray = Image.frombytes('L', SIZE, data)
    if args is not None:
        gray = ImageChops.multiply(gray, text_transmission(*args))
    # Compress noisy mid-tones; retain fine structural edges at native resolution.
    soft = gray.filter(ImageFilter.GaussianBlur(.48))
    return Image.blend(gray, soft, .70).point(
        [max(0,min(255,round((v-128)*1.37+128))) for v in range(256)])


def compose(background, when, reading, name, index, count, mode='full', demo=None, phase=0):
    args = (when, reading, name, index, count, mode, demo)
    base = _base_photo(background.tobytes(), None if mode == 'photo' else args)
    if mode == 'photo':
        return monochrome(base)
    mask, clear = text_layers(*args)
    kind = reading[2] if reading else 'unknown'
    protection = ImageOps.invert(text_transmission(*args))
    result = animate(base, kind, phase, protection)
    if kind in ('rain', 'storm', 'snow'):
        result.paste(monochrome(base), mask=protection.point([0]*145+[255]*111))
    result.paste(0, mask=clear)
    result.paste(255, mask=mask)
    return result
