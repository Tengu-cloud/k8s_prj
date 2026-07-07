import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)


class SRV(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        started = time.perf_counter()

        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"ok\n")
            status = "200"
        elif self.path == "/metrics":
            payload = generate_latest()
            self.send_response(200)
            self.send_header("Content-type", CONTENT_TYPE_LATEST)
            self.end_headers()
            self.wfile.write(payload)
            status = "200"
        else:
            self.send_response(200)
            self.send_header("Content-type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Hello from Effective Mobile!\n")
            status = "200"

        elapsed = time.perf_counter() - started
        path = self.path.split("?", 1)[0]
        REQUEST_COUNT.labels(self.command, path, status).inc()
        REQUEST_LATENCY.labels(self.command, path).observe(elapsed)


server = HTTPServer(("0.0.0.0", 8080), SRV)


def shutdown(signum, frame):
    server.shutdown()
    sys.exit(0)


signal.signal(signal.SIGTERM, shutdown)
signal.signal(signal.SIGINT, shutdown)
server.serve_forever()
