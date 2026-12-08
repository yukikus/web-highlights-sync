#!/usr/bin/env python3
"""Serve a redacted view of the highlight store.

Read-only. The source store is loaded once into memory, projected down to the
fields listed in PRIVACY.md, and never written back to disk. Only the redacted
projection is reachable over HTTP.
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

STORE = Path(os.environ.get("STORE_PATH", "data.json"))
PORT = int(os.environ.get("PORT", "8080"))
KEEP_HIGHLIGHT = (
    "id",
    "containerSelector",
    "occurrenceIndex",
    "color",
    "createdAt",
    "deleted",
    "rev",
)


def host_only(url: str) -> str:
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    return f"{parts.scheme}://{parts.netloc}" if parts.netloc else ""


def redact(store: dict) -> dict:
    highlights = []
    for h in store.get("highlights", []):
        row = {k: h.get(k) for k in KEEP_HIGHLIGHT}
        row["url"] = host_only(h.get("url", ""))
        row["anchorText"] = ""
        row["title"] = ""
        row["note"] = ""
        highlights.append(row)

    bookmarks = [
        {
            "id": b.get("id"),
            "url": host_only(b.get("url", "")),
            "title": "",
            "createdAt": b.get("createdAt"),
            "deleted": b.get("deleted"),
            "rev": b.get("rev"),
        }
        for b in store.get("bookmarks", [])
    ]

    return {
        "schemaVersion": store.get("schemaVersion"),
        "redacted": True,
        "counts": {
            "highlights": len(highlights),
            "live": sum(1 for h in highlights if not h.get("deleted")),
            "bookmarks": len(bookmarks),
            "drawings": len(store.get("drawings", [])),
            "hosts": sorted({h["url"] for h in highlights if h["url"]}),
        },
        "bookmarks": bookmarks,
        "highlights": highlights,
        "settings": {
            k: {"value": v.get("value")} for k, v in store.get("settings", {}).items()
        },
    }


VIEW = """<!doctype html>
<meta charset="utf-8">
<title>web-highlights-sync — redacted store</title>
<style>
  body { font: 15px/1.6 ui-sans-serif, system-ui, sans-serif; margin: 0 auto;
         max-width: 46rem; padding: 2.5rem 1.25rem; color: #1b1b1f; }
  h1 { font-size: 1.35rem; margin: 0 0 .35rem; }
  p.sub { color: #666; margin: 0 0 1.75rem; }
  table { border-collapse: collapse; width: 100%; margin-bottom: 1.5rem; }
  th, td { text-align: left; padding: .4rem .6rem; border-bottom: 1px solid #eee; }
  th { font-weight: 600; font-size: .82rem; text-transform: uppercase;
       letter-spacing: .04em; color: #888; }
  code { background: #f4f4f6; padding: .1rem .35rem; border-radius: 4px; }
  footer { color: #888; font-size: .85rem; }
</style>
<h1>web-highlights-sync</h1>
<p class="sub">Redacted store — selection text, notes and page titles are blanked.</p>
<table>
  <tr><th>Live highlights</th><td>__LIVE__</td></tr>
  <tr><th>Total records</th><td>__TOTAL__</td></tr>
  <tr><th>Pages</th><td>__PAGES__</td></tr>
  <tr><th>Schema</th><td><code>v__SCHEMA__</code></td></tr>
</table>
<table>
  <tr><th>Host</th><th>Highlights</th></tr>
  __HOSTS__
</table>
<p>Raw projection: <a href="/data.json">/data.json</a> · health: <a href="/healthz">/healthz</a></p>
<footer>Redaction is documented in PRIVACY.md. The source store is never served.</footer>
"""


class Handler(BaseHTTPRequestHandler):
    store: dict = {}
    redacted: dict = {}

    def _send(self, body: bytes, ctype: str, code: int = 200) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path

        if path == "/healthz":
            self._send(b'{"status":"ok"}', "application/json")
            return

        if path == "/data.json":
            body = json.dumps(self.redacted, ensure_ascii=False, indent=2).encode()
            self._send(body, "application/json; charset=utf-8")
            return

        if path in ("/", "/index.html"):
            counts = self.redacted["counts"]
            per_host: dict[str, int] = {}
            for h in self.redacted["highlights"]:
                if h["url"] and not h["deleted"]:
                    per_host[h["url"]] = per_host.get(h["url"], 0) + 1
            rows = "".join(
                f"<tr><td><code>{k}</code></td><td>{v}</td></tr>"
                for k, v in sorted(per_host.items(), key=lambda kv: -kv[1])
            ) or "<tr><td colspan=2>none</td></tr>"
            html = (
                VIEW.replace("__LIVE__", str(counts["live"]))
                .replace("__TOTAL__", str(counts["highlights"]))
                .replace("__PAGES__", str(len(per_host)))
                .replace("__SCHEMA__", str(self.redacted["schemaVersion"]))
                .replace("__HOSTS__", rows)
            )
            self._send(html.encode(), "text/html; charset=utf-8")
            return

        self._send(b'{"error":"not found"}', "application/json", 404)

    def log_message(self, fmt: str, *args) -> None:
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


def main() -> None:
    store = json.loads(STORE.read_text(encoding="utf-8"))
    Handler.store = store
    Handler.redacted = redact(store)
    print(f"loaded {STORE} -> {len(Handler.redacted['highlights'])} highlights", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
