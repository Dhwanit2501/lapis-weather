"""Display formats for temperatures and times. Data and thresholds stay in °F."""
from contextvars import ContextVar
from functools import lru_cache, wraps

# A scene may still be warming on a worker with the previous options.
# Its display preferences must never override those of the live compositor.
_DEFAULT = (False, False)
_format = ContextVar('display_format', default=_DEFAULT)


def use(options):
    value = (options.celsius, options.clock24) if options is not None else _DEFAULT
    if value != _format.get():
        _format.set(value)


def formatted_cache(maxsize):
    """Include display preferences in the key for cached text and its shadows."""
    def decorate(draw):
        @lru_cache(maxsize=maxsize)
        def cached(preferences, *args, **kwargs):
            return draw(*args, **kwargs)

        @wraps(draw)
        def render(*args, **kwargs):
            return cached(_format.get(), *args, **kwargs)
        return render
    return decorate


def clock24():
    return _format.get()[1]


def symbol():
    return 'C' if _format.get()[0] else 'F'


def convert(fahrenheit):
    return (fahrenheit-32)*5/9 if _format.get()[0] else fahrenheit


def difference(delta):
    # A temperature change is a scale conversion, without the 32° offset.
    return round(delta*5/9 if _format.get()[0] else delta)


def degrees(fahrenheit, unit=False):
    return f'{round(convert(fahrenheit))}°' + (symbol() if unit else '')


def clock(dt):
    return f'{dt:%H:%M}' if clock24() else f'{dt:%I:%M %p}'.lstrip('0')


def hour(value):
    return f'{value:02}:00' if clock24() else f'{value%12 or 12} {"AM" if value<12 else "PM"}'
