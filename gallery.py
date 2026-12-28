"""One-bit landscape carousel. Build its contact sheet offline, never at startup."""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from wallpaper import SIZE, label
from weather_effects import monochrome


_WIDTH, _HEIGHT = 200, 120
_COLUMNS = 4


def _origin(index):
    return (index % _COLUMNS * _WIDTH, index // _COLUMNS * _HEIGHT)


def build(render_func, names, directory):
    """Bake clean photo-mode frames into gallery.png in scene order."""
    rows = (len(names) + _COLUMNS - 1) // _COLUMNS
    sheet = Image.new('1', (_COLUMNS * _WIDTH, rows * _HEIGHT))
    for index in range(len(names)):
        # Average out the original stipple, restore fine linework, then
        # apply the wallpaper's pixel screen at the new resolution.
        gray = render_func(index).convert('L').resize((_WIDTH, _HEIGHT), Image.Resampling.LANCZOS)
        sharp = gray.filter(ImageFilter.UnsharpMask(1, 80, 10))
        sheet.paste(monochrome(sharp.point(lambda v: 128 + (v - 128) * 1.18)), _origin(index))
    sheet.save(Path(directory) / 'gallery.png', optimize=True)
    _atlas.cache_clear()
    _page.cache_clear()


@lru_cache(maxsize=1)
def _atlas():
    with Image.open(Path(__file__).with_name('gallery.png')) as sheet:
        return sheet.copy()


def _heart(d, x, y, filled):
    for cx in (x-5, x+5):
        d.ellipse((cx-5, y-5, cx+5, y+5), fill=255)
    d.polygon([(x-9, y+3), (x, y+13), (x+9, y+3), (x, y)], fill=255)
    if not filled:
        for cx in (x-5, x+5):
            d.ellipse((cx-3, y-3, cx+3, y+3), fill=0)
        d.polygon([(x-7, y+2), (x, y+10), (x+7, y+2), (x+3, y-1),
                   (x, y+3), (x-3, y-1)], fill=0)


@lru_cache(maxsize=2)
def _footer(favorite):
    strip = Image.new('L', (SIZE[0], 35))
    d = ImageDraw.Draw(strip)
    d.line((16, 0, 383, 0), fill=255)
    for x, w, key, action in ((16, 26, '↔', 'Browse'), (111, 21, 'A', 'Apply'),
                              (190, 21, '↑', 'Unfavorite' if favorite else 'Favorite'),
                              (302, 34, 'Tap', 'Close')):
        d.rounded_rectangle((x, 8, x+w, 28), 6, outline=255)
        label(d, (x+w//2, 18), key, 16 if key in ('↔', '↑') else 13, 680, 'mm')
        label(d, (x+w+6, 18), action, 15, 570, 'lm')
    return strip


@lru_cache(maxsize=20)
def _page(index, favorites, names):
    layer = Image.new('L', SIZE)
    d = ImageDraw.Draw(layer)
    favorite = index in favorites
    _heart(d, 26, 19, favorite)
    label(d, (46, 22), names[index], 23, 660, 'lm')
    label(d, (384, 23), f'{index+1:02} / {len(names):02}', 17, 610, 'rm')
    label(d, (200, 174), '↓  Collections', 12, 610, 'mm')

    sheet = _atlas()
    for side in (-1, 1):
        neighbor = (index + side) % len(names)
        x, y = _origin(neighbor)
        left = 0 if side == -1 else 330
        layer.paste(sheet.crop((x+65, y+14, x+135, y+106)), (left, 62))
        d.rectangle((left-2, 60, left+71, 155), outline=255)
        if neighbor in favorites:
            cx = left + (56 if side == -1 else 13)
            d.rounded_rectangle((cx-10, 66, cx+10, 85), 5, fill=0, outline=255)
            d.ellipse((cx-6, 70, cx, 76), fill=255)
            d.ellipse((cx, 70, cx+6, 76), fill=255)
            d.polygon([(cx-6, 74), (cx, 81), (cx+6, 74)], fill=255)
        cx = 200 + side*117
        d.line([(cx-side*3, 101), (cx+side*3, 108), (cx-side*3, 115)], fill=255, width=3)

    x, y = _origin(index)
    d.rounded_rectangle((95, 36, 304, 165), 6, outline=255, width=3)
    layer.paste(sheet.crop((x, y, x+_WIDTH, y+_HEIGHT)), (100, 41))
    layer.paste(_footer(favorite).crop((0,3,400,35)), (0, 183))
    return layer.point([0]*110 + [255]*146, '1')


def render(index: int, favorites: tuple[int, ...], names: tuple[str, ...]) -> Image.Image:
    """Return an independent frame for the selected scene."""
    return _page(index % len(names), favorites, names).copy()
