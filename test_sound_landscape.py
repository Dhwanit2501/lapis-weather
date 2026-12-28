"""Device-independent checks; no audio driver or wall clock required."""
import unittest

from sound_landscape import LandscapeFX, RATE


BLOCK = RATE // 50
LAYERS = ('surf', 'creek', 'falls', 'leaves', 'crickets', 'city', 'traffic')
EVENTS = ('bird', 'gull', 'sea_lion', 'bell', 'train', 'foghorn', 'car')


def rms(samples):
    return (sum(x*x for x in samples)/len(samples))**.5


class LandscapeTests(unittest.TestCase):
    def test_silence_and_seed(self):
        a, b = LandscapeFX(5), LandscapeFX(5)
        self.assertEqual(a.render(BLOCK, {}, ()), [0.]*441)
        for i in range(6):
            levels = {'creek': .6, 'city': .1, 'leaves': 0}
            events = ('bird', 'car') if i == 0 else ()
            self.assertEqual(a.render(BLOCK, levels, iter(events)),
                             b.render(BLOCK, levels, events))

    def test_independent_linear_layers(self):
        a, b, mix = (LandscapeFX(31) for _ in range(3))
        for i in range(4):
            x = a.render(BLOCK, {'surf': 1}, ())
            y = b.render(BLOCK, {'crickets': 1}, ())
            levels = {'surf': .3, 'crickets': .7}
            z = mix.render(BLOCK, levels, ())
            for u, v, result in zip(x, y, z, strict=True):
                self.assertAlmostEqual(result, .3*u + .7*v)

    def test_layer_headroom_and_motion(self):
        fx = LandscapeFX(9)
        for name in LAYERS:
            with self.subTest(name=name):
                blocks = [fx.render(BLOCK, {name: 1}, ()) for _ in range(65)]
                samples = [v for block in blocks for v in block]
                low, high = (.008,.024) if name=='leaves' else (.021,.059)
                self.assertTrue(low < rms(samples) < high)
                self.assertLess(max(map(abs, samples)), .32)
                self.assertLess(abs(sum(samples)/len(samples)), .003)
                self.assertNotEqual(blocks[0], blocks[-1])

    def test_crickets_rest_and_surf_recedes(self):
        fx=LandscapeFX(9)
        # Longer recorded phrases leave multi-second gaps between clusters.
        bugs=[fx.render(BLOCK,{'crickets':1},()) for _ in range(650)]
        self.assertGreater(sum(not any(block) for block in bugs),35)
        levels=sorted(rms(fx.render(BLOCK,{'surf':1},())) for _ in range(450))
        self.assertGreater(levels[-40],4*levels[40])

    def test_one_shots_and_expiration(self):
        for name in EVENTS:
            with self.subTest(name=name):
                fx = LandscapeFX(22)
                peak = 0
                for i in range(225):
                    block = fx.render(BLOCK, {}, (name,) if not i else ())
                    peak = max(peak, max(map(abs, block)))
                self.assertTrue(.07 < peak < .35)
                self.assertEqual(block, [0.]*BLOCK)

    def test_stop_only_cancels_events(self):
        fx, dry = LandscapeFX(12), LandscapeFX(12)
        levels = {'falls': .7}
        self.assertNotEqual(fx.render(BLOCK, levels, EVENTS), dry.render(BLOCK, levels, ()))
        fx.stop_events()
        self.assertEqual(fx.render(BLOCK, levels, ()), dry.render(BLOCK, levels, ()))
        self.assertEqual(fx.render(BLOCK, {}, ()), [0.]*BLOCK)


if __name__ == '__main__':
    unittest.main()
