"""Fixed artwork coordinates. Never substitute an inferred device location."""
from functools import lru_cache
from zoneinfo import ZoneInfo
from auto_location import City

# Use the subject (not its country's capital) for the forecast and solar clock.
# The representative points for the fjords and Rockies are Geiranger and Banff.
REGIONS = (
    ('US','America/New_York',{'nyc':(40.706,-73.997),'centralpark':(40.782,-73.966)}),
    ('GB','Europe/London',{'london':(51.505,-.075),'bigben':(51.501,-.125)}),
    ('JP','Asia/Tokyo',{'fuji':(35.51,138.76),'tokyo':(35.68,139.69),'kyoto':(35.01,135.77)}),
    ('CH','Europe/Zurich',{'alps':(46.62,8.03)}),
    ('FR','Europe/Paris',{'paris':(48.858,2.294)}),
    ('IT','Europe/Rome',{'venice':(45.436,12.334)}),
    ('AU','Australia/Sydney',{'sydney':(-33.855,151.214)}),
    ('IS','Atlantic/Reykjavik',{'iceland':(64.14,-21.94)}),
    ('AE','Asia/Dubai',{'dubai':(25.2,55.27)}),
    ('GR','Europe/Athens',{'santorini':(36.46,25.38)}),
    ('SG','Asia/Singapore',{'singapore':(1.28,103.86)}),
    ('NO','Europe/Oslo',{'fjords':(62.10,7.20)}),
    ('HK','Asia/Hong_Kong',{'hongkong':(22.29,114.17)}),
    ('CA','America/Edmonton',{'rockies':(51.18,-115.57)}),
    ('NL','Europe/Amsterdam',{'amsterdam':(52.37,4.89)}),
    # One civil time zone from the Andes to the Atlantic, Tierra del Fuego included.
    ('AR','America/Argentina/Buenos_Aires',{
        'obelisco':(-34.604,-58.382),'colon':(-34.601,-58.383),'puertomadero':(-34.608,-58.365),
        'iguazu':(-25.695,-54.437),'mendoza':(-33.04,-68.88),'lanin':(-39.637,-71.503),
        'aconcagua':(-32.653,-70.011),'laslenas':(-35.15,-70.08),'cardones':(-25.17,-65.98),
        'peritomoreno':(-50.496,-73.138),'ushuaia':(-54.871,-68.083),'valdes':(-42.51,-63.94),
        'ischigualasto':(-30.163,-67.842),'bariloche':(-41.056,-71.529),'ibera':(-28.54,-57.18)}),
    ('MV','Indian/Maldives',{'maldives':(4.18,73.51)}),
    ('IN','Asia/Kolkata',{
        'mumbai':(18.94,72.82),'ahmedabad':(23.03,72.58),'gateway':(18.922,72.835),
        'unity':(21.84,73.72),'oldcity':(23.025,72.588),'taj':(27.175,78.042),
        'udaipur':(24.575,73.68),'kutch':(23.84,69.52),'amritsar':(31.62,74.88),
        'varanasi':(25.31,83.01),'jaipur':(26.923,75.826),'kerala':(9.5,76.34),
        'goa':(15.55,73.75),'kashmir':(34.12,74.86),'sealink':(19.03,72.816),
        'bengaluru':(12.98,77.591),'somnath':(20.888,70.402),'gir':(21.17,70.60)}),
    ('US','America/Los_Angeles',{
        'joshua':(34.05,-116.15),'deathvalley':(36.46,-116.87),'shasta':(41.4,-122.2),
        'halfmoon':(37.46,-122.44),'mendocino':(39.31,-123.8),'sequoia':(36.56,-118.75),
        'lakeshasta':(40.76,-122.34),'sandiego':(32.715,-117.17),'griffith':(34.118,-118.30),
        'malibu':(34.03,-118.78),'redwoods':(41.38,-124.02),'carmel':(36.55,-121.93),
        'sanjose':(37.336,-121.89),'oakland':(37.8,-122.27),'berkeley':(37.88,-122.24),
        'mammoth':(37.65,-118.98)}),
)
SITES={key:(country,lat,lon,tz) for country,tz,points in REGIONS for key,(lat,lon) in points.items()}


@lru_cache(maxsize=64)
def station(key):
    country,lat,lon,tz=SITES[key]
    return City(key,country,lat,lon,ZoneInfo(tz))


def fetch(key):
    from california import fetch_weather
    return fetch_weather(station(key))
