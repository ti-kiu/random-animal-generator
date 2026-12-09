#!/usr/bin/env python3
"""Local preview server for the W1 static site.

Maps /privacy and /terms (no trailing slash) to the HTML files,
and serves 404.html with a 404 status for unknown paths.
Does not deploy or bind a public domain.
"""
from __future__ import annotations

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ROUTES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/privacy": "privacy.html",
    "/privacy/": "privacy.html",
    "/terms": "terms.html",
    "/terms/": "terms.html",
    "/robots.txt": "robots.txt",
    "/sitemap.xml": "sitemap.xml",
    "/wheel": "wheel/index.html",
    "/wheel/": "wheel/index.html",
    "/mammals": "mammals/index.html",
    "/mammals/": "mammals/index.html",
    "/birds": "birds/index.html",
    "/birds/": "birds/index.html",
    "/ocean": "ocean/index.html",
    "/ocean/": "ocean/index.html",
    "/reptiles": "reptiles/index.html",
    "/reptiles/": "reptiles/index.html",
    "/extinct": "extinct/index.html",
    "/extinct/": "extinct/index.html",
    "/animals": "animals/index.html",
    "/animals/": "animals/index.html",
}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ROUTES:
            self.path = "/" + ROUTES[path]
            return super().do_GET()
        # Existing static files (css, js, assets, data, fonts)
        candidate = (ROOT / path.lstrip("/")).resolve()
        try:
            candidate.relative_to(ROOT.resolve())
        except ValueError:
            return self.send_not_found()
        if candidate.is_file():
            return super().do_GET()
        return self.send_not_found()

    def send_not_found(self):
        body = (ROOT / "404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        sys_stdout = __import__("sys").stdout
        sys_stdout.write("%s - %s\n" % (self.address_string(), fmt % args))
        sys_stdout.flush()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Preview: http://{args.host}:{args.port}/")
    print("Stop with Ctrl+C. This is a local preview only; it does not deploy the site.")
    server.serve_forever()


if __name__ == "__main__":
    main()
