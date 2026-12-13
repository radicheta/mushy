"""Pure parsing tests, no ROS needed."""
import pytest

from ws_core.reading import parse_reading

# Field names as sent by the farm's WS-1965 (firmware WS1965B_V1.1.1), 2026-12-13.
QUERY = ('PASSKEY=SECRET123&stationtype=WS1965B_V1.1.1&dateutc=2026-12-13+15:50:00'
         '&tempf=68.0&humidity=55&windspeedmph=10.0&windgustmph=20.0&maxdailygust=25.0'
         '&winddir=270&winddir_avg10m=265&baromrelin=29.92&baromabsin=29.53'
         '&hourlyrainin=0.1&eventrainin=0.2&dailyrainin=1.0&weeklyrainin=1.0'
         '&monthlyrainin=2.0&yearlyrainin=10.0&totalrainin=10.0'
         '&tempinf=77.0&humidityin=40&battout=1')


def test_converts_to_metric_topics():
    assert parse_reading('/data/report?' + QUERY) == pytest.approx({
        'temperature': 20.0, 'humidity': 55.0,
        'wind': 16.09344, 'gust': 32.18688, 'wind_dir': 270.0,
        'pressure_rel': 1013.2075, 'pressure_abs': 1000.0006,
        'rain_rate': 2.54, 'rain_day': 25.4, 'rain_total': 254.0,
        'indoor_temperature': 25.0, 'indoor_humidity': 40.0, 'battery': 1.0,
    }, abs=1e-3)


def test_accepts_ampersand_where_question_mark_belongs():
    assert parse_reading('/data/report&' + QUERY) == parse_reading('/data/report?' + QUERY)


@pytest.mark.parametrize('bad', ['-9999', 'nan', 'inf', '', '--'])
def test_drops_only_the_unusable_value(bad):
    assert parse_reading(f'/data/report?tempf={bad}&humidity=55') == {'humidity': 55.0}


def test_request_without_readings_is_empty():
    assert parse_reading('/data/report') == {}
    assert parse_reading('/favicon.ico?x=1') == {}
