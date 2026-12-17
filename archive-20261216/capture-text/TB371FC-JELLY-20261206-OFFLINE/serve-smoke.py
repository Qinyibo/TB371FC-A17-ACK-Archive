"""Serve only the Jelly local fixture. Launch on PC, not on tablet."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse
from pathlib import Path
from urllib.parse import urlsplit
PAGE=Path(__file__).with_name("external-link-smoke.html").read_bytes()
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path).path
        if path in ("/","/external-link-smoke.html"):
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(PAGE)))
            self.end_headers()
            self.wfile.write(PAGE)
        elif path in ("/r-http","/r-external"):
            self.send_response(302)
            self.send_header("Cache-Control","no-store")
            self.send_header("Location","/external-link-smoke.html" if path=="/r-http" else "tb371fc-jelly-test://missing/redirect")
            self.end_headers()
        else:
            self.send_error(404)
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--bind",default="127.0.0.1")
    ap.add_argument("--port",default=8786,type=int)
    a=ap.parse_args()
    print(f"http://{a.bind}:{a.port}/",flush=True)
    with ThreadingHTTPServer((a.bind,a.port),Handler) as server: server.serve_forever()

