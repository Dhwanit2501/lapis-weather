"""One-minute weather choices, independent of the live reading and rotation."""
from typing import NamedTuple
from rainfall import RAIN_SAMPLES, RainSample

SECONDS=60


class Choice(NamedTuple):
    label: str
    icon: str
    step: int
    sample: RainSample | None = None


CHOICES=(Choice('Sunny','sun',0),Choice('Clear night','moon',1),
         Choice('Drizzle','rain',5,RAIN_SAMPLES[0]),Choice('Rain','rain',5),
         Choice('Heavy rain','rain',5,RAIN_SAMPLES[2]),Choice('Thunderstorm','storm',6),
         Choice('Fog','fog',4),Choice('Snow','snow',7))
