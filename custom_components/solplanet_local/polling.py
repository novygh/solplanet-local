"""Pure, conservative solar polling policy; no device or HA state writes."""
from datetime import datetime, timedelta

FAST = 10
NIGHT = 60
BUFFER = timedelta(minutes=30)


def choose_interval(now, sunrise, sunset, power, *, fast=FAST, night=NIGHT, adaptive=True):
    """Return seconds and reason. Unknown conditions always use fast polling."""
    if not adaptive:
        return fast, 'fixed_interval'
    if type(power) not in (int, float):
        return fast, 'unknown_power'
    if power != 0:
        return fast, 'nonzero_power'
    if not all(isinstance(t, datetime) and t.utcoffset() is not None
               for t in (now, sunrise, sunset)):
        return fast, 'unknown_solar_window'
    if sunrise >= sunset:
        return fast, 'unknown_solar_window'
    if sunrise - BUFFER <= now <= sunset + BUFFER:
        return fast, 'daylight_window'
    return night, 'night_zero_power'
