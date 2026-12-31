"""Offline render checks for the post-camera, pre-HUD panorama pass."""
from unittest import TestCase

from PIL import Image, ImageDraw, ImageOps

import ambient
from california import Options
import panorama
import travel


def render(scene=0, tilt=0., pitch=0., *, src=None, t=3., night=False,
           kind='sun', options=None):
    options = options or Options()
    im = Image.new('L',(400,240),14 if night else 156) if src is None else src.copy()
    view = travel.View(scene,scene,0,1) if isinstance(scene,str) else None
    index = 0 if view else scene
    im = ambient.camera(im,t,-6 if options.cinematic else 0,round(28*tilt))
    im = ambient.pitch_camera(im,round(19*pitch))
    panorama.draw(im,index,view,tilt,pitch,t,night,kind,options)
    return im


class PanoramaTests(TestCase):
    def test_neutral_is_bit_exact_even_in_cinematic_mode(self):
        im = Image.linear_gradient('L').resize((400,240))
        options = Options(cinematic=True)
        for key in (0,5,'tokyo','hills:IN:Udaipur'):
            self.assertEqual(render(key,src=im,options=options),ambient.camera(im,3.,-6))

    def test_small_angles_during_cinematic_drift(self):
        # These straddle the first nonzero panorama step, including angles
        # where the ambient camera moves the opposite way or rounds to zero.
        opts = Options(cinematic=True)
        for t in (1.,18.,55.):
            for x,y in ((.02,.025),(-.06,-.01),(.04,-.2),(-.04,.2)):
                a = render(tilt=x,pitch=y,t=t,options=opts)
                self.assertEqual(a.crop((130,90,240,140)).getextrema(),(156,156))

    def test_tracking_is_monotone_and_native_resolution(self):
        offsets = [panorama.displacement(x/220,x/220) for x in range(-220,221)]
        self.assertEqual(offsets[220],(0,0))
        self.assertGreaterEqual(offsets[-1][0],85)
        self.assertGreater(offsets[-1][1],25)
        self.assertEqual(offsets[-1],panorama.displacement(2,2))
        for (a,b),(x,y) in zip(offsets,offsets[1:]):
            self.assertIn(x-a,(0,1))
            self.assertIn(y-b,(0,1))
        src = Image.new('L',(400,240))
        ImageDraw.Draw(src).rectangle((186,96,214,126),255)
        for x,y in ((-.64,1),(1,-1),(-1,0),(.33,.28),(0,-.48)):
            pan,lift = panorama.displacement(x,y)
            u,v = round(28*x)+pan,round(19*y)+lift
            self.assertEqual(render(0,x,y,src=src).crop((185+u,95+v,216+u,128+v)),
                             src.crop((185,95,216,128)))

    def test_wings_are_world_locked_not_stretched_or_mirrored(self):
        a,b = render(tilt=1),render(tilt=.8)
        offset = 134-(round(28*.8)+panorama.displacement(.8,0)[0])
        self.assertEqual(a.crop((offset,0,122,240)),b.crop((0,0,122-offset,240)))
        self.assertNotEqual(a.crop((0,0,110,240)),
                            ImageOps.mirror(render(tilt=-1)).crop((0,0,110,240)))
        for sign in (-1,1):
            a,b = render(tilt=sign,t=1),render(tilt=sign,t=2)
            x = 0 if sign>0 else 296
            band = (x,116,x+104,213)
            self.assertNotEqual(a.crop(band),b.crop(band))
            self.assertEqual(a,render(tilt=sign,t=1))
            self.assertNotEqual(a.crop(band),render(tilt=sign,t=1,options=Options(traffic=False)).crop(band))

    def test_real_overhead_survives_without_vertical_streaks(self):
        im = Image.new('L',(400,240),102)
        d = ImageDraw.Draw(im)
        d.line((77,0,77,14),255,3)
        d.ellipse((196,-8,224,20),255,0)
        d.point((128,2),241)
        for kind in ('sun','moon','partly'):
            a = im.copy()
            panorama.draw(a,0,None,0,1,4,kind=='moon',kind,Options())
            lift = panorama.displacement(0,1)[1]
            self.assertEqual(a.crop((0,lift,400,240)), im.crop((0,0,400,240-lift)))
            # The new zenith must not contain a solid column above the ray.
            self.assertLess(min(a.crop((77,0,78,30)).tobytes()),230)
            self.assertNotEqual(a.crop((0,0,400,30)),a.crop((0,5,400,35)))

    def test_no_old_frame_leaks_into_diagonal_corners(self):
        # The first pitch overscan and the larger panorama move are different.
        # Filling only the second one can leave a rectangle of the prior frame.
        src = Image.new('L',(400,240),147)
        ImageDraw.Draw(src).rectangle((0,46,399,66),253)
        for x in (-1,1):
            a = render(0,x,1,src=src)
            left = 0 if x>0 else 320
            self.assertNotIn(253,a.crop((left,48,left+80,67)).tobytes())

    def test_foreshore_follows_subject(self):
        a,b = render(pitch=-1),render(pitch=-1,t=4)
        self.assertNotEqual(a.crop((120,164,275,213)),b.crop((120,164,275,213)))
        temple = render('amritsar',pitch=-1)
        for x in (15,370):
            marble = temple.crop((x,180,x+15,213))
            self.assertGreater(marble.histogram()[254],310)
            self.assertGreater(marble.histogram()[0],0)

    def test_collections_and_local_keys(self):
        keys = [key for book in travel.BOOKS.values() for key,_ in book]
        for key in [*range(20),*keys,'city:CA:Toronto','river:GB:Y','hills:IN:X']:
            with self.subTest(key=key):
                for side in (-1,1):
                    a = render(key,side,0,night=side<0,kind='moon' if side<0 else 'sun')
                    x = 0 if side>0 else 300
                    wing = a.crop((x,40,x+100,215))
                    self.assertEqual((a.size,a.mode),((400,240),'L'))
                    lo,hi = wing.getextrema()
                    self.assertGreater(hi-lo,90)
                    self.assertNotEqual(wing,ImageOps.mirror(wing))
        self.assertNotEqual(render('city:GB:Y',1),render('city:GB:X',1))
