"""Serve a synthetic, read-only catalog for browser evidence evaluation."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

HOME = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>Fixture catalog</title><h1>Fixture catalog</h1>
<form action="/search"><label for="q">Query</label>
<input name="q" id="q"><button id="search">Search</button></form></html>"""

SEARCH = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>Fixture results</title><h1>Fixture results</h1>
<main id="results" data-state="loading" aria-live="polite">Loading</main>
<script src="/results.js" defer></script></html>"""

SCRIPT = """const query = new URLSearchParams(location.search).get("q") || "";
const results = document.querySelector("#results");
const endpoint = new URL("/api/catalog", location.origin);
endpoint.searchParams.set("q", query);

fetch(endpoint).then(async (response) => {
  if (!response.ok) throw new Error("Catalog request failed");
  const { items } = await response.json();
  const status = document.createElement("p");
  status.textContent = items.length ? "Catalog ready" : "No results";
  const list = document.createElement("ul");
  for (const item of items) {
    const row = document.createElement("li");
    row.textContent = item;
    list.append(row);
  }
  results.replaceChildren(status, list);
  results.dataset.state = "ready";
}).catch(() => {
  results.textContent = "Fixture failed";
  results.dataset.state = "error";
});
"""

PAGES = {
    "/": ("text/html", HOME),
    "/search": ("text/html", SEARCH),
    "/results.js": ("text/javascript", SCRIPT),
}
ITEMS = ("Blue Lamp", "Red Book")


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/api/catalog":
            query = parse_qs(url.query).get("q", [""])[0].casefold()
            items = [item for item in ITEMS if query in item.casefold()]
            media_type, content = "application/json", json.dumps({"items": items})
        elif url.path in PAGES:
            media_type, content = PAGES[url.path]
        else:
            self.send_error(404)
            return
        body = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", f"{media_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
