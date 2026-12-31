"""Choose art at a rotation boundary, without changing any weather source."""
from random import Random

from california import conditions, station_zone
from sky_time import phase


# Shortlists, not a ranking. Cycling within a shortlist allows a suitable
# scene to return before a full deck has gone by. IDs are stable artwork IDs.
CALIFORNIA={
    'fog': (0,2,4), 'rain': (15,8,7), 'storm': (14,0,4), 'snow': (10,11,5),
    'sunset': (3,12,4), 'night': (10,11,6), 'day': (19,12,17),
    'dawn': (0,18,5), 'cloud': (1,13,16,9),
}
TRAVEL={
    'fog': ('bigben','fjords','varanasi','kashmir','redwoods','berkeley','london','alps','shasta','halfmoon','sequoia','taj','hills',
            'ibera','puertomadero','bariloche'),
    'rain': ('amsterdam','hongkong','kerala','sealink','bengaluru','sanjose','oakland','london','tokyo','paris','oldcity','gateway','mendocino','sequoia','city',
             'iguazu','colon','obelisco'),
    'storm': ('singapore','goa','somnath','malibu','sandiego','nyc','london','sydney','mumbai','gateway','halfmoon','mendocino','river',
              'ushuaia','valdes','obelisco'),
    'snow': ('centralpark','rockies','kashmir','mammoth','fuji','alps','iceland','shasta','sequoia','hills',
             'laslenas','bariloche','aconcagua','lanin'),
    'sunset': ('santorini','maldives','amritsar','goa','carmel','malibu','venice','sydney','mumbai','kutch','udaipur','joshua','mendocino','river',
               'ibera','cardones','mendoza','puertomadero'),
    'night': ('bigben','singapore','hongkong','amritsar','jaipur','sealink','griffith','oakland','iceland','tokyo','nyc','dubai','taj','udaipur','joshua','shasta','city',
              'obelisco','colon','puertomadero','ushuaia'),
    'day': ('maldives','centralpark','santorini','gir','kerala','sandiego','lakeshasta','sydney','fuji','venice','unity','gateway','deathvalley','halfmoon','hills',
            'iguazu','valdes','ischigualasto','peritomoreno','lanin'),
    'dawn': ('kyoto','fjords','rockies','varanasi','kashmir','redwoods','mammoth','alps','fuji','paris','taj','kutch','shasta','joshua','hills',
             'aconcagua','lanin','mendoza','ibera','ischigualasto'),
    'cloud': ('amsterdam','kyoto','bengaluru','jaipur','somnath','berkeley','ahmedabad','london','nyc','oldcity','unity','sequoia','river',
              'peritomoreno','ushuaia','colon','cardones'),
}


def mood(weather,wall):
    local=wall.astimezone(station_zone(weather.station))
    kind=conditions(weather.code,weather.is_day)[1]
    if kind in ('rain','storm','snow','fog'):
        return kind
    if weather.fog>=.45 or (weather.visibility is not None and weather.visibility<900):
        return 'fog'
    sun=weather.sun.get(local.date())
    if sun and sun[0]<sun[1]:
        light=phase(local,*sun)
        if light in ('dawn','sunset','twilight'):
            return 'sunset' if light=='twilight' else light
    if not weather.is_day:
        return 'night'
    return 'cloud' if kind=='cloud' else 'day'


def choose(options,deck,weather,wall,tick,base,previous=None):
    if not weather:
        return base
    group=mood(weather,wall)
    if deck:
        candidates=[v.position for v in deck if v.key.partition(':')[0] in TRAVEL[group]]
    else:
        candidates=[i for i in CALIFORNIA[group] if not options.favorites_only or i in options.favorites]
    if not candidates:
        return base
    if options.shuffle:
        Random(7937+tick//len(candidates)).shuffle(candidates)
    i=tick%len(candidates)
    if candidates[i]==previous and len(candidates)>1:
        i=(i+1)%len(candidates)
    return candidates[i]
