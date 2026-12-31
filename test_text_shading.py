"""The dark backing follows the original lettering, never the screen corners."""
from datetime import datetime
from unittest import TestCase

from PIL import Image, ImageChops, ImageOps

import bay_area_weather as app
from california import SF, Weather
from wallpaper import SIZE, compose, text_layers, text_transmission


NOW = datetime(2026, 12, 29, 12, 5, tzinfo=SF)
READING = (52, 'Rain', 'rain', (59,44), 'Redwood City')


def args(mode='idle', name='Pacifica', reading=READING):
    return NOW, reading, name, 3, 20, mode, None


class TextShading(TestCase):
    def test_header_has_top_clearance_without_moving_the_footer(self):
        for mode in ('full','idle','minimal'):
            ink = text_layers(*args(mode))[0]
            self.assertIsNone(ink.crop((0,0,400,18)).getbbox())
            self.assertTrue(ink.crop((265,18,400,24)).getbbox())
            if mode != 'minimal':
                self.assertTrue(ink.crop((0,18,160,24)).getbbox())
                self.assertEqual(ink.crop((0,160,30,215)).getbbox(), (15,25,28,43))

    def test_only_present_letters_cast_a_short_soft_shadow(self):
        for mode in ('full','idle','minimal'):
            spec = args(mode)
            letters, _ = text_layers(*spec)
            shade = ImageOps.invert(text_transmission(*spec))
            self.assertGreater(sum(shade.histogram(letters)[170:]), .95*letters.histogram()[255])
            self.assertGreater(len(set(shade.tobytes())), 140)
            self.assertLess(sum(shade.histogram()[128:]), 17000)
            for box in ((0,0,400,2),(0,105,400,160),(130,170,260,215),(0,214,400,240)):
                self.assertIsNone(shade.crop(box).getbbox())
            if mode=='minimal':
                self.assertIsNone(shade.crop((0,0,195,240)).getbbox())
                self.assertIsNone(shade.crop((0,110,400,240)).getbbox())

    def test_short_place_and_missing_weather_do_not_occupy_empty_space(self):
        def shade(*a):
            return ImageOps.invert(text_transmission(*a))
        brief = shade(*args())
        long = shade(*args(name='Point Reyes Lighthouse'))
        self.assertFalse(brief.crop((135,175,230,215)).getbbox())
        self.assertTrue(long.crop((135,175,230,215)).getbbox())
        offline = shade(*args(reading=None))
        self.assertIsNone(offline.crop((195,67,400,120)).getbbox())
        hint = shade(*args(reading=(*READING,'May ease in ~20 min')))
        x,y,r,b = ImageChops.difference(brief,hint).getbbox()
        self.assertTrue(x>215 and y>=70 and b<110)

    def test_only_counter_shading_fades_and_glyphs_remain_white(self):
        idle = text_transmission(*args())
        full = text_transmission(*args('full'))
        x,y,r,b = ImageChops.difference(idle,full).getbbox()
        self.assertTrue(x>255 and y>170)
        w = Weather(52,63,True,NOW,{NOW.date():(59,44)},rain=4.)
        p = app.render(NOW.date(),3,w,minute=NOW.timetz(),phase=5.,split=True,seasonal=False)
        p = p._replace(reading=READING)
        original = p.art.copy()
        letters = text_layers(*args())[0]
        for step in (0,15,30):
            frame = p._replace(fade_step=step).finish(p.art,p.t,p.sample)
            self.assertIsNone(ImageChops.subtract(letters,frame.convert('L')).getbbox())
        self.assertEqual(original,p.art)
        self.assertEqual(frame,p._replace(mode='idle').finish(p.art,p.t,p.sample))

    def test_photo_fallback_preserves_unoccupied_corners(self):
        base = Image.new('L',SIZE,224)
        clean = compose(base,*args('photo',reading=None))
        idle = compose(base,*args(reading=None))
        delta = ImageChops.logical_xor(clean,idle)
        self.assertTrue(delta.getbbox())
        self.assertIsNone(delta.crop((112,160,400,215)).getbbox())
        self.assertIsNone(delta.crop((200,72,400,155)).getbbox())
