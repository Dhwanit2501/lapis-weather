"""Offline signal checks, with no device access or recording."""
from math import sqrt
import unittest

from sound_weather import WeatherFX, RATE, _pcm, _DROP_LEN


def block(fx, events=(), *, wind=0, rain=0, snow=0, runoff=0, surface='metal'):
    return fx.render(441, wind, rain, snow, runoff, surface, iter(events))


def rms(samples):
    return sqrt(sum(x*x for x in samples) / len(samples))


def brightness(samples):
    return rms([b-a for a, b in zip(samples, samples[1:])]) / rms(samples)


class WeatherTest(unittest.TestCase):
    def test_idle_and_seed(self):
        fx, twin = WeatherFX(17), WeatherFX(17)
        self.assertEqual(block(fx), [0.] * 441)
        for _ in range(3):
            kwargs = dict(wind=.6, rain=3, snow=.2, runoff=.6)
            self.assertEqual(block(fx, **kwargs), block(twin, **kwargs))
        self.assertEqual(block(fx), [0.] * 441)

    def test_rain_density_and_depth(self):
        def bed(rain):
            fx = WeatherFX(31)
            return [x for _ in range(40) for x in block(fx, rain=rain)]
        mist, steady, heavy = map(bed, (.3, 5, 36))
        self.assertTrue(.001 < rms(mist) < .008)
        self.assertTrue(.018 < rms(steady) < .032)
        self.assertLess(brightness(steady), .74)
        self.assertGreater(rms(heavy), 1.2 * rms(steady))
        # Real drizzle contains fewer bright close splashes than the downpour.
        self.assertLess(brightness(mist), brightness(heavy))
        self.assertLess(brightness(heavy), .75)
        self.assertLess(max(map(abs, heavy)), .32)
        # The recorded impacts are audible but must not become sharp pops.
        hit=block(WeatherFX(9), [('drop',2)],surface='roof')
        self.assertTrue(1.5*rms(steady) < max(map(abs,hit)) < 3*rms(steady))

    def test_field_recording_and_loop(self):
        data=_pcm('rain.wav')
        self.assertEqual(len(data),151*RATE)
        self.assertLess(abs(data[0]-data[-1]),2*rms(data[:RATE]))
        drops=_pcm('drops.wav')
        self.assertEqual(len(drops),9*_DROP_LEN)
        for i in range(9):
            clip=drops[i*_DROP_LEN:(i+1)*_DROP_LEN]
            self.assertEqual((clip[0],clip[-1]),(0,0))
            self.assertTrue(.025 < rms(clip)/32768 < .15)
        a,b=WeatherFX(4),WeatherFX(4)
        a.rain.pos=b.rain.pos=len(data)-217
        one=[0.]*882
        a.rain.mix(one,4)
        two=block(b,rain=4)+block(b,rain=4)
        self.assertEqual(one,two)
        self.assertEqual(a.rain.pos,665)
        self.assertLess(abs(one[217]-one[216]),2*rms(one))

    def test_recorded_rain_suppresses_secondary_noise(self):
        mix,clean=WeatherFX(6),WeatherFX(6)
        rainy=block(mix,rain=5,wind=.4,runoff=.5)
        reference=block(clean,rain=5)
        self.assertLess(rms([x-y for x,y in zip(rainy,reference)]),.16*rms(reference))

    def test_air_layers(self):
        wind, snow, runoff = [block(WeatherFX(3), **{source: 1.})
                              for source in ('wind', 'snow', 'runoff')]
        self.assertTrue(0 < rms(snow) < rms(wind))
        self.assertTrue(0 < rms(runoff) < rms(wind))
        self.assertLess(brightness(wind), brightness(runoff))
        fx = WeatherFX(7)
        gust = [block(fx, wind=.7) for _ in range(100)]
        self.assertNotEqual(gust[0], gust[-1])
        # Persistent filter state: no conspicuous jumps at block seams.
        seams = [a[-1] - b[0] for a, b in zip(gust, gust[1:])]
        self.assertLess(rms(seams), .45 * rms(gust[0]))

    def test_impacts(self):
        hits = {}
        for surface in ('metal', 'leaves', 'roof', 'stone', 'water', 'road'):
            levels = []
            for size in range(3):
                fx = WeatherFX(11)
                hits[surface] = block(fx, [('drop', size)], surface=surface)
                levels.append(rms(hits[surface]))
                for _ in range(8):
                    block(fx)
                self.assertFalse(any(block(fx)))
            self.assertTrue(0 < levels[0] < levels[1] < levels[2])
        self.assertEqual(len({tuple(hit) for hit in hits.values()}), 6)
        self.assertGreater(brightness(hits['metal']), brightness(hits['roof']))
        self.assertGreater(brightness(hits['stone']), brightness(hits['road']))

    def test_thunder(self):
        levels = []
        for distance in ('near', 'middle', 'far'):
            fx = WeatherFX(13)
            samples = block(fx, [('thunder', distance)])
            self.assertTrue(any(samples))
            for _ in range(99):
                samples.extend(block(fx))
            levels.append(rms(samples))
            self.assertLess(max(map(abs, samples)), .7)
            self.assertGreater(rms(samples[-4410:]), .02)
            self.assertLess(brightness(samples), .28)
            if distance == 'near':
                # The softened recorded roll is 5.2 s including both fades.
                for _ in range(160):
                    samples.extend(block(fx))
                self.assertTrue(.045 < rms(samples) < .066)
                self.assertLess(rms(samples[-4410:]),.004)
                self.assertFalse(any(block(fx)))
        self.assertTrue(levels[0] > levels[1] > levels[2])

    def test_overlapping_thunder_is_bounded(self):
        fx = WeatherFX(22)
        events = [('thunder', 'near')] * 2
        samples = block(fx, events)
        for _ in range(20):
            samples.extend(block(fx))
        self.assertLess(max(map(abs, samples)), .7)
        fx.cancel_thunder()
        self.assertFalse(any(block(fx)))

    def test_cancel_only_thunder(self):
        fx, control = WeatherFX(12), WeatherFX(12)
        drop = [('drop', 2)]
        block(fx, drop + [('thunder', 'near'), ('thunder', 'far')], rain=4)
        block(control, drop, rain=4)
        fx.cancel_thunder()
        tail = block(fx)
        self.assertTrue(any(tail))
        self.assertEqual(tail, block(control))
        self.assertEqual(block(fx, rain=4), block(control, rain=4))


if __name__ == '__main__':
    unittest.main()
