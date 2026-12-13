"""ROS tests for the WS-1965 receiver. Run only in docker with --network none."""
import time
import urllib.error
import urllib.request

import pytest

rclpy = pytest.importorskip('rclpy')

from rclpy.executors import SingleThreadedExecutor  # noqa: E402
from std_msgs.msg import Float32  # noqa: E402

from ws_core.ws_node import WeatherStation  # noqa: E402


@pytest.fixture(scope='module')
def ros():
    rclpy.init()
    yield
    rclpy.shutdown()


@pytest.fixture
def rig(ros):
    """A receiver on a free port, plus a listener collecting what it publishes."""
    clock = [100.0]
    station = WeatherStation('127.0.0.1', 0, now=lambda: clock[0])
    listener = rclpy.create_node('listener')
    got = {}
    for name in ('temperature', 'humidity', 'age_sec'):
        listener.create_subscription(
            Float32, f'/ws/{name}', lambda m, n=name: got.setdefault(n, []).append(m.data), 10)
    ex = SingleThreadedExecutor()
    ex.add_node(station)
    ex.add_node(listener)

    def until(check, timeout=10.0):
        end = time.monotonic() + timeout
        while not check() and time.monotonic() < end:
            ex.spin_once(timeout_sec=0.1)
        assert check(), got

    until(lambda: listener.count_publishers('/ws/humidity') == 1
          and station.count_subscribers('/ws/humidity') == 1)
    yield station, clock, got, until
    station.close()
    station.destroy_node()
    listener.destroy_node()


def get(station, path):
    return urllib.request.urlopen(f'http://127.0.0.1:{station.port}{path}', timeout=5)


def test_http_reading_is_published(rig):
    station, _, got, until = rig
    assert get(station, '/data/report?tempf=68&humidity=55').status == 200
    until(lambda: 'temperature' in got and 'humidity' in got)
    assert got['temperature'] == [20.0]
    assert got['humidity'] == [55.0]


def test_request_without_readings_gets_400(rig):
    with pytest.raises(urllib.error.HTTPError) as e:
        get(rig[0], '/data/report?foo=1')
    assert e.value.code == 400


def test_age_counts_from_start_then_from_last_reading(rig):
    station, clock, got, until = rig
    clock[0] += 400
    station.publish_age()
    until(lambda: got.get('age_sec') == [400.0])
    get(station, '/data/report?humidity=55')
    clock[0] += 60
    station.publish_age()
    until(lambda: got.get('age_sec') == [400.0, 60.0])


def test_passkey_is_never_printed(rig, capfd):
    get(rig[0], '/data/report?PASSKEY=SECRET123&humidity=55')
    with pytest.raises(urllib.error.HTTPError):
        get(rig[0], '/data/report?PASSKEY=SECRET123')
    out, err = capfd.readouterr()
    assert 'SECRET123' not in out + err
