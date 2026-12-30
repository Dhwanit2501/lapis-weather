"""Display formats for temperatures and times. Data and thresholds stay in °F."""
celsius = clock24 = False


def use(options):
    global celsius, clock24
    celsius, clock24 = options.celsius, options.clock24


def symbol():
    return 'C' if celsius else 'F'


def convert(fahrenheit):
    return (fahrenheit-32)*5/9 if celsius else fahrenheit


def degrees(fahrenheit, unit=False):
    return f'{round(convert(fahrenheit))}°' + (symbol() if unit else '')


def clock(dt):
    return f'{dt:%H:%M}' if clock24 else f'{dt:%I:%M %p}'.lstrip('0')


def hour(value):
    return f'{value:02}:00' if clock24 else f'{value%12 or 12} {"AM" if value<12 else "PM"}'
