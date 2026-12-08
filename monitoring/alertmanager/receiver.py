import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class AlertHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/alerts":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1_000_000:
                self.send_error(400)
                return

            payload = json.loads(self.rfile.read(length))

            for alert in payload["alerts"]:
                event = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "status": alert["status"],
                    "alertname": alert["labels"]["alertname"],
                    "severity": alert["labels"].get("severity"),
                }
                print(json.dumps(event), flush=True)

        except (ValueError, KeyError, TypeError):
            self.send_error(400)
            return

        self.send_response(200)
        self.end_headers()


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), AlertHandler).serve_forever()
