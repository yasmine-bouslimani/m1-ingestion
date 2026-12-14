import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        lots = {"initial": range(1, 4), "suite": range(4, 6),
                "incident": range(6, 7)}
        numeros = lots.get(path.removeprefix("/events/")) if path.startswith("/events/") else None
        if numeros is None:
            self.send_error(404)
            return
        events = [{"event_id": f"evt-{i}", "order_id": f"ord-{i}",
                   "type": "order.created", "total_cents": 1290 + 100*i,
                   "currency": "EUR"} for i in numeros]
        body = json.dumps(events).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", int(os.environ["API_PORT"])), Handler) as server:
        print("API NovaMarket démarrée", flush=True)
        server.serve_forever()
