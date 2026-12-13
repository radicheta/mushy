"""weather_station: receives WS-1965 uploads over HTTP, publishes them on /ws/*.

The display sends one GET about every 60 s to a server we choose. Record and
display only: nothing here drives an actuator (BONE-55).
"""
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Float32

from ws_core.reading import FIELDS, parse_reading

AGE_PERIOD_SEC = 60.0


class WeatherStation(Node):
    """HTTP receiver that republishes each reading as Float32 topics."""

    def __init__(self, bind, port, now=time.monotonic):
        super().__init__('weather_station')
        self._now = now
        # Counts from start until the first reading, so a station that never
        # reports shows a growing age instead of nothing.
        self._last = now()
        topics = [topic for topic, _ in FIELDS.values()] + ['age_sec']
        self._pubs = {t: self.create_publisher(Float32, f'ws/{t}', 10) for t in topics}
        self.create_timer(AGE_PERIOD_SEC, self.publish_age)
        self._server = HTTPServer((bind, port), self._handler())
        self.port = self._server.server_port
        threading.Thread(target=self._server.serve_forever, name='ws-http', daemon=True).start()
        self.get_logger().info(f'listening on {bind}:{self.port}')

    def publish_reading(self, values):
        self._last = self._now()
        for topic, value in values.items():
            self._pubs[topic].publish(Float32(data=value))

    def publish_age(self):
        self._pubs['age_sec'].publish(Float32(data=float(self._now() - self._last)))

    def close(self):
        self._server.shutdown()
        self._server.server_close()

    def _handler(self):
        station = self

        class Handler(BaseHTTPRequestHandler):
            timeout = 10  # a stalled sender must not block the next one

            def do_GET(self):
                values = parse_reading(self.path)
                if values:
                    station.publish_reading(values)
                self.send_response(200 if values else 400)
                self.send_header('Content-Length', '0')
                self.end_headers()

            def log_message(self, *args):
                pass  # the default log line would print the PASSKEY

        return Handler


def main():
    rclpy.init()
    node = WeatherStation(os.environ['WS_BIND'], int(os.environ['WS_PORT']))
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.close()


if __name__ == '__main__':
    main()
