"""One useful, optional HUD line from the existing short-range forecasts.

The 15-minute feed describes the *preceding* quarter hour. Do not make
minute-level claims from hourly probabilities or infer dry weather across a gap.
"""
from datetime import datetime
from math import ceil
import units
from california import conditions

WET=('storm','rain','snow')


def _arrival(what,when,stamp,*,hourly=False):
    seconds=stamp-when.timestamp()
    if seconds<=7200:
        if hourly:
            # A coarse hourly report cannot support e.g. “in 5 min”.
            for hours in (1,2):
                if abs(seconds-3600*hours)<=900:
                    return f'{what} in {hours} hour'+('s' if hours>1 else '')
        else:
            minutes=max(5,5*int(seconds/300+.5))
            h,m=divmod(minutes,60)
            if not h:
                return f'{what} in {m} min'
            if m:
                return f'{what} in {h} hr {m} min'
            return f'{what} in {h} hour'+('s' if h>1 else '')
    local=datetime.fromtimestamp(stamp,when.tzinfo)
    clock=units.clock(local) if local.minute else units.hour(local.hour)
    return f'{what} at {clock}'


def _showers(when,periods,wet):
    """Return the first hint and its time, or the end of contiguous coverage."""
    now=when.timestamp()
    covered=now
    stops=None
    for end,amount,snow in periods:
        if end<=now:
            continue
        start=end-900
        if start>covered or start>now+12*3600:
            break
        if end<=covered:
            continue
        covered=end
        if amount>0 or snow:
            stops=None
            if not wet:
                what='Snow' if snow else 'Rain'
                if start<=now:
                    # The forecast slot is already open, but the current
                    # report is dry. Never count down to a past start.
                    return f'{what} within {ceil((end-now)/300)*5} min',covered
                return _arrival(what,when,start),start
        elif wet:
            if stops is None:
                stops=max(now,start)
            if end-stops>=1800 and stops-now<3600:
                if stops<=now+300:
                    return 'May ease soon',covered
                return f'May ease in ~{round((stops-now)/300)*5} min',covered
    return '',covered


def describe(when,w,outlook=None,window=None):
    if not w:
        return ''
    now=when.timestamp()
    if not 0<=now-w.fetched.timestamp()<5400:
        return ''
    kind=conditions(w.code,w.is_day)[1]
    wet=kind in WET
    later,covered=_showers(when,outlook.periods if outlook else (),wet)
    if later and covered<=now+7200:
        return later
    # Prefer the quarter-hour feed over an overlapping hourly prediction.
    # Distant rain should not displace more immediate weather changes.
    if not wet and not later:
        for stamp,_,sky,chance in w.hourly:
            at=stamp.timestamp()
            if at<=covered or at>now+12*3600 or sky not in WET or chance is None or chance<60:
                continue
            what='Snow' if sky=='snow' else 'Rain'
            later=_arrival(what,when,at,hourly=True)
            if at<=now+7200:
                return later
            break
    upcoming=[r for r in w.hourly if 0<r[0].timestamp()-now<=3600]
    hours=window.hours if window and window.station==w.station else ()
    for row in hours:
        if not now-3600<row.start<now+3600:
            continue
        if (row.gust or 0)>=35 or (row.wind or 0)>=24:
            return 'Strong gusts likely' if (row.gust or 0)>=35 else 'Strong wind likely'
    if upcoming:
        stamp,temp,sky,chance=upcoming[0]
        if not wet and kind in ('fog','cloud') and sky in ('sun','moon','partly'):
            return 'Clearing by '+units.hour(stamp.astimezone(when.tzinfo).hour)
        delta=temp-w.temperature
        if abs(delta)>=5:
            clock=units.hour(stamp.astimezone(when.tzinfo).hour)
            return ('Falling' if delta<0 else 'Rising')+f' ~{round(abs(units.convert(temp)-units.convert(w.temperature)))}° by '+clock
    sun=w.sun.get(when.date())
    if sun and sun[0]<sun[1]:
        for label,event in zip(('Sunrise','Sunset'),sun):
            minutes=ceil((event.timestamp()-now)/60)
            if 0<minutes<=30:
                return f'{label} in {minutes} min'
    if later:
        return later
    # A dry spell is worth mentioning after rain, not on every sunny day.
    if not wet and w.wet>.12 and hours:
        covered=now
        for row in hours:
            if row.start+3600<=now:
                continue
            if (row.start>covered or row.chance is None or row.chance>15 or
                    row.precip!=0 or row.code is None or row.code>=50):
                break
            covered=row.start+3600
            if covered>=now+10800:
                return 'Likely dry for 3 hr'
    return ''
