"""Moving cloud relief for the 400 x 240 engravings, before the ink screen.

Only the noise, optical profiles and terrain mattes are cached. Animation is a
pure function of the two clocks: wind transports condensate, civil time lights it.
"""
from functools import lru_cache
from math import pi, radians, sin
from random import Random

from PIL import Image, ImageChops, ImageFilter

import celestial
import sky_time
import weather_story


# Front.update carries wind displacements mod 800. Integral layer velocities
# make a change of wind continuous even after days of monotonic time.
_WIDTH, _HEIGHT = 800, 96
_FAIR = ('sun', 'moon', 'unknown')


def _tile(im):
    repeat = Image.new('L', (_WIDTH + 411, im.height))
    repeat.paste(im)
    repeat.paste(im.crop((0, 0, 411, im.height)), (_WIDTH, 0))
    return repeat


def _sample(tile, x, width=410):
    x %= _WIDTH
    left = int(x)
    a = tile.crop((left, 0, left+width, tile.height))
    b = tile.crop((left+1, 0, left+width+1, tile.height))
    return Image.blend(a, b, x-left)


def _noise(seed, height, octaves):
    """Interpolate through the seam. Low frequencies move whole cloud bases;
    progressively rounder cells break the upper edges into smaller turrets."""
    rng = Random(seed)
    field = None
    for w, rows, mix in octaves:
        cells = Image.frombytes('L', (w, rows), rng.randbytes(w*rows))
        wrap = Image.new('L', (w+4, rows))
        wrap.paste(cells, (2, 0))
        wrap.paste(cells.crop((w-2, 0, w, rows)))
        wrap.paste(cells.crop((0, 0, 2, rows)), (w+2, 0))
        octave = wrap.resize((_WIDTH, height), Image.Resampling.BICUBIC,
                             box=(2, 0, w+2, rows))
        field = octave if field is None else Image.blend(field, octave, mix)
    return field


def _rows(values, width=_WIDTH):
    strip = Image.frombytes('L', (1, len(values)), bytes(values))
    return strip.resize((width, len(values)), Image.Resampling.NEAREST)


@lru_cache(maxsize=2)
def _mass(layer):
    field = _noise(1483+layer, _HEIGHT,
                   [(9, 1, 1), (13, 3, .48), (27, 7, .34), (58, 12, .19),
                    (105, 24, .13), (201, 47, .08)])
    # A common condensation level: deep towers above, flattening and
    # fraying much faster below. Reserve headroom for the front: summing
    # these lobes with add_modulo cannot wrap (142 + 65 + 48 = 255).
    falloff = _rows([min(255, round(.48*max(0, 59-y) + .129*max(0, y-60)**2))
                     for y in range(_HEIGHT)])
    field = ImageChops.subtract(field, falloff)
    return _tile(field.point(lambda v: min(65, round(.38*v)) if layer else
                             min(142, round(.84*v))))


@lru_cache(maxsize=2)
def _veil(fog):
    h = 58 if fog else 53
    field = _noise(351 if fog else 352, h,
                   [(8, 2, 1), (19, 5, .42), (48, 12, .28), (129, 28, .16)])
    falloff = _rows([min(255, round(225*abs(2*y/(h-1)-1)**2)) for y in range(h)])
    field = ImageChops.subtract(field, falloff)
    if fog:
        return _tile(field.point(lambda v: min(241, v*2.12)))
    return _tile(field.point(lambda v: max(0, min(114, (v-92)*1.5))))


def _phase(t, wind, story):
    return t*wind + (story.drift(t) if story else 0.)


# Condensation knee, core and sunlit edge luminance, optical saturation.
_PROFILES = {
    'partly': (126, 69, 254, 205), 'fog': (98, 122, 229, 194),
    'cloud': (91, 69, 215, 226), 'snow': (90, 97, 249, 219),
    'rain': (77, 55, 155, 237), 'storm': (68, 38, 137, 247),
}


@lru_cache(maxsize=16)
def _profile(kind, night):
    knee, core, rim, limit = _PROFILES[kind]
    if night:
        core, rim = (24, 116) if kind in ('storm', 'rain') else (39, 152)
    opacity, light = [], []
    for p in range(256):
        depth = max(0., min(1., (p-knee)/37))
        opacity.append(round(limit*depth*depth*(3-2*depth)))
        scatter = max(0., min(1., (p-78)/102))
        light.append(round(rim + (core-rim)*scatter))
    return opacity, light


@lru_cache(maxsize=4)
def _slope(right, kind):
    # The same windward front lowers the condensation threshold and adds
    # optical depth. Extra moisture peaks at landfall, recedes on clearing.
    gain = {'partly': 48, 'cloud': 22}.get(kind, 255)
    width = 400 if gain == 255 else 410
    row = bytes(round(gain*max(0., min(1., (800-x)/(800-width)))) for x in range(800+width))
    return Image.frombytes('L', (800+width, _HEIGHT), (row[::-1] if right else row)*_HEIGHT)


@lru_cache(maxsize=16)
def _moon(index, key, minute, station):
    state = celestial.ephemeris(minute, station)
    if not state.moon_up or state.lit < .03:
        return None
    from living_bay import CELESTIAL
    center = CELESTIAL[index]
    if key:
        from travel import SKY_CENTERS
        center = SKY_CENTERS.get(key, center)
    dx, drop, _ = sky_time._ARCS[index]
    x = center[0] - round((dx+11)*sin(radians(state.moon.az)))
    y = center[1] + round(drop*(1-sin(radians(max(0, state.moon.alt)))))
    halo = Image.new('L', (400, _HEIGHT-6))
    gain = (.08 if state.lunar else .39)*state.lit
    halo.paste(sky_time._glow(222, 154).point(lambda p: gain*p), (x-111, y-77))
    return halo


@lru_cache(maxsize=6)
def _rays(direction, shade):
    # Project actual openings at the condensation level onto two planes.
    # A broad penumbra on the ground, narrower rays in the misty air.
    top, h = (91, 84) if shade else (51, 77)
    strip = _mass(0).crop((0, 51, 1201, 74))
    strip = strip.point(lambda p: max(0, min(255, 10*(p-94))))
    strip = strip.filter(ImageFilter.BoxBlur(6 if shade else 2))
    across = direction*.54
    layer = strip.transform((_WIDTH, h), Image.Transform.AFFINE,
                            (1, -across, 200-across*(top-59), 0, .11, 6))
    layer = ImageChops.offset(layer, 200, 0)
    ramp = _rows([round((88 if shade else 70)*sin(pi*y/(h-1))) for y in range(h)])
    return _tile(ImageChops.multiply(layer, ramp))


@lru_cache(maxsize=6)
def _advance(wind_negative, kind, front, width, offset=0):
    start = round(_WIDTH*(front if wind_negative else 1-front))+offset
    height = _HEIGHT-6 if width == 400 else _HEIGHT
    slope = _slope(wind_negative, kind)
    # Extend the leading and trailing levels, never wrap a front across the bay.
    result = slope.crop((start, 0, start+width, height))
    if start<0:
        result.paste(slope.getpixel((0,0)),(0,0,-start,height))
    if start+width>slope.width:
        result.paste(slope.getpixel((slope.width-1,0)),(slope.width-start,0,width,height))
    return result


def _direction(period):
    return 1 if period in ('dawn', 'morning') else -1


@lru_cache(maxsize=32)
def _arc(right, step):
    bow = weather_story._bow(right)
    box = bow.getbbox()
    return box[:2], bow.crop(box).point(lambda v: v*step/24)


def sky(im, index, kind, night, t, when, period, wind, story, station, view=None, *, offset=0):
    """Composite onto sky_time's L plate. Wind is living_bay's drift factor."""
    wet = kind in ('rain', 'storm')
    front = (story.arriving if wet else story.cloud) if story else float(wet)
    if (kind in _FAIR or wet) and not front and not (story and story.rainbow):
        return
    index = 11 if view else index
    wind = 1 if wind is None else wind
    phase = _phase(t, wind, story)
    x = offset + 97*index - 7*phase
    direction = _direction(period)
    if kind == 'partly':
        # Slow high ice, well behind the lower bank.
        u = (offset + round(97*index-2*phase)) % _WIDTH
        im.paste(92 if night else 247, (-u, 1), _veil(False))
    if not night and kind in ('partly', 'cloud') and period != 'twilight':
        # Selectively shade the already luminous horizon. The gaps read as
        # shafts of direct sun, even where the clear sky screens as white.
        im.paste(40, (-(round(x) % _WIDTH), 51), _rays(direction, False))
    if kind not in _FAIR or front:
        # Smaller-scale shear and slow overturn persist even in a calm.
        main = _sample(_mass(0), x-5)
        u = (offset + round(306+97*index-4*phase+18*sin(.14*t))) % _WIDTH
        aloft = _mass(1).crop((u, 0, u+410, _HEIGHT))
        density = ImageChops.add_modulo(main, aloft)
        if front and kind in ('partly', 'cloud'):
            density = ImageChops.add_modulo(density, _advance(wind < 0, kind, front, 410, offset))
        opacity, light = _profile('rain' if kind in _FAIR else kind, night)
        mask = density.crop((5, 6, 405, _HEIGHT)).point(opacity)
        if front < 1 and (wet or kind in _FAIR):
            mask = ImageChops.multiply(mask, _advance(wind < 0, 'rain', front, 400, offset))
        # Sample optical depth toward the incoming light, using overscan
        # on both sides so no cloud can cast a shadow across a screen edge.
        left = 5-5*direction
        tone = density.crop((left, 0, left+400, _HEIGHT-6)).point(light)
        if night and when is not None:
            halo = _moon(index, view.key if view else None, int(when.timestamp()//60), station)
            if halo is not None:
                # Night profile <= 152 and scattered light <= 100.
                tone = ImageChops.add_modulo(tone, halo.crop((offset,0,offset+400,halo.height)) if offset else halo)
        im.paste(tone, (0, 0), mask)
    if story and story.rainbow:
        origin, bow = _arc(period in ('afternoon', 'sunset'), round(24*story.rainbow))
        im.paste(255, (origin[0]-offset,origin[1]), bow)


@lru_cache(maxsize=8)
def _ridge(index, strength):
    import depth_fog
    # Allow the inversion to rise on windward slopes and sag into valleys.
    # Depth keeps nearby columns, foliage and cables crisp through the fog.
    center = depth_fog._SLICES[index][1][0]
    top = center-29
    depth = depth_fog._depth(index).crop((0, top, 400, top+58))
    # The deep-fog pass handles extinction and nearby traffic; leave
    # residual contrast even in the densest crest of this extra layer.
    return top, depth.point(lambda v: v*.82*strength)


@lru_cache(maxsize=4)
def _shadow(index, direction, x):
    # Reuse the existing, UI-safe silhouette; the receiver includes water
    # but excludes the open sky above each engraving. No legacy cloud tiles.
    from sun_shadows import _receiver
    shadow = _rays(direction, True).crop((x, 0, x+400, 84))
    ground = _receiver(index).crop((0, 91, 400, 175))
    return ImageChops.multiply(shadow, ground)


def foreground(im, index, kind, night, t, when, period, weather, options, story, view=None):
    """Apply projected cloud shadows and rolling ridge mist before the camera."""
    if not getattr(options, 'effects', True):
        return
    raw = getattr(weather, 'wind', None)
    wind = 1 if raw is None else max(-2.6, min(2.6, raw/12))
    phase = _phase(t, wind, story)
    index = 11 if view else index
    fog = min(1., max(0., getattr(weather, 'fog', 0.) or 0.))
    if kind == 'fog':
        fog = max(.9, fog)
    if (not night and period != 'twilight' and getattr(options, 'shadows', True)
            and kind in ('partly', 'cloud') and not view and fog <= .01):
        x = round(97*index-7*phase) % _WIDTH
        im.paste(0, (0, 91), _shadow(index, _direction(period), x))
    if fog > .01 and getattr(options, 'deep_fog', True):
        if view:
            top, depth = 75, Image.new('L', (400, 58), round(129*fog))
        else:
            top, depth = _ridge(index, round(fog, 2))
        x = 97*index-10*phase+9*sin(.21*t)
        # Eddies lift the trailing edge as the sea layer spills over a crest.
        lift = round((8 if index in (2, 9, 10, 11) else 4)*sin(.22*t))
        wisps = _sample(_veil(True), x, 400)
        if lift:
            wisps = wisps.crop((0, lift, 400, 58+lift))
        im.paste(115 if night else 204, (0, top), ImageChops.multiply(wisps, depth))
