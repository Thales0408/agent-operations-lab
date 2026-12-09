"""Same-origin browser demo, exposed only by the optional demo server."""
from pathlib import Path
from urllib.parse import urlsplit

from event_api import EventHandler, run

PAGE = Path(__file__).with_name("demo.html")


class DemoHandler(EventHandler):
    def do_GET(self):
        if urlsplit(self.path).path != "/":
            return super().do_GET()
        page = PAGE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
            "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
            "connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(page)


if __name__ == "__main__":
    run(DemoHandler)
