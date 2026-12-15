import json
import os
import time
from threading import Lock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from novamarket.commandes import page

class Handler(BaseHTTPRequestHandler):
    attempts = set()
    lock = Lock()

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path
        if path == "/orders":
            status, data, headers, delay = page(url.query, self.attempts, self.lock)
            time.sleep(delay)
            self.send_json(status, data, headers)
            return
        batches = {"initial": range(1, 4), "suite": range(4, 6), "incident": range(6, 7)}
        batch = batches.get(path.removeprefix("/events/")) if path.startswith("/events/") else None
        if batch is None:
            self.send_error(404)
            return
        self.send_json(200, [
            {"event_id": f"evt-{i}", "order_id": f"ord-{i}", "type": "order.created",
             "total_cents": 1290 + 100 * i, "currency": "EUR"}
            for i in batch
        ], {})

    def send_json(self, status, data, headers):
        body = json.dumps(data).encode()
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", int(os.environ["API_PORT"])), Handler) as server:
        print("API NovaMarket démarrée (S3 + S4)", flush=True)
        server.serve_forever()
