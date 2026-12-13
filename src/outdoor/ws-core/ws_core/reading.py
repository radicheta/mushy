"""Turn one WS-1965 upload into metric values (no ROS imports)."""
import math
from urllib.parse import parse_qsl


def _same(v):
    return v


def _f_to_c(v):
    return (v - 32) * 5 / 9


def _mph_to_kmh(v):
    return v * 1.609344


def _inhg_to_hpa(v):
    return v * 33.8638866667


def _inch_to_mm(v):
    return v * 25.4


# Field sent by the display -> (topic under /ws/, conversion). Anything else in
# the request, the PASSKEY included, is ignored. Week, month and year rain are
# left out: they can be worked out from rain_total.
FIELDS = {
    'tempf': ('temperature', _f_to_c),
    'humidity': ('humidity', _same),
    'windspeedmph': ('wind', _mph_to_kmh),
    'windgustmph': ('gust', _mph_to_kmh),
    'winddir': ('wind_dir', _same),
    'baromrelin': ('pressure_rel', _inhg_to_hpa),
    'baromabsin': ('pressure_abs', _inhg_to_hpa),
    'hourlyrainin': ('rain_rate', _inch_to_mm),
    'dailyrainin': ('rain_day', _inch_to_mm),
    'totalrainin': ('rain_total', _inch_to_mm),
    'tempinf': ('indoor_temperature', _f_to_c),
    'humidityin': ('indoor_humidity', _same),
    'battout': ('battery', _same),
}


def parse_reading(path):
    """Return {topic: metric value} for a request path, {} if it has none.

    Some firmware sends /data/report&PASSKEY=... with '&' where '?' belongs,
    so the query starts at whichever comes first.
    """
    query = path.replace('?', '&', 1).partition('&')[2]
    values = {}
    for name, text in parse_qsl(query):
        if name not in FIELDS:
            continue
        topic, convert = FIELDS[name]
        try:
            value = float(text)
        except ValueError:
            continue
        # -9999 is the usual "sensor missing" marker.
        if math.isfinite(value) and value > -9000:
            values[topic] = convert(value)
    return values
