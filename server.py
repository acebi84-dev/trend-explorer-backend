from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request
import urllib.parse
import urllib.error
import json
import os
import time

PORT = int(os.environ.get('PORT', 8765))

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[{self.address_string()}] {format % args}")

    def send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors()
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/reddit":
            q = params.get("q", [""])[0]
            t = params.get("t", ["week"])[0]
            limit = params.get("limit", ["25"])[0]
            q_clean = q.replace("title:", "").strip()
            url = f"https://www.reddit.com/search.json?q={urllib.parse.quote(q_clean)}&sort=top&t={t}&limit={limit}&raw_json=1&type=link"
            self.proxy(url)

        elif parsed.path == "/reddit/trending":
            t = params.get("t", ["day"])[0]
            limit = params.get("limit", ["15"])[0]
            url = f"https://www.reddit.com/r/all/top.json?t={t}&limit={limit}&raw_json=1"
            self.proxy(url)

        elif parsed.path == "/ping":
            self.respond(200, {"status": "ok"})

        else:
            self.respond(404, {"error": "not found"})

    def proxy(self, url, extra_headers={}):
        headers = {**HEADERS, **extra_headers}
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=10) as res:
                    data = res.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_cors()
                self.end_headers()
                self.wfile.write(data)
                return
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 2:
                    time.sleep(1.5)
                    continue
                self.respond(200, {"data": {"children": []}, "error": f"HTTP {e.code}"})
                return
            except Exception as e:
                if attempt < 2:
                    time.sleep(1)
                    continue
                self.respond(200, {"data": {"children": []}, "error": str(e)})
                return

    def respond(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_cors()
        self.end_headers()
        self.wfile.write(data)

if __name__ == "__main__":
    print(f"")
    print(f"  TrendExplorer Backend")
    print(f"  Çalışıyor: http://localhost:{PORT}")
    print(f"  Durdurmak için: Ctrl + C")
    print(f"")
    httpd = HTTPServer(("0.0.0.0", PORT), Handler)
    httpd.serve_forever()

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[{self.address_string()}] {format % args}")

    def send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors()
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        # /reddit?q=...&t=week&limit=10
        if parsed.path == "/reddit":
            q = params.get("q", [""])[0]
            t = params.get("t", ["week"])[0]
            limit = params.get("limit", ["10"])[0]
            url = f"https://www.reddit.com/search.json?q={urllib.parse.quote(q)}&sort=top&t={t}&limit={limit}&raw_json=1"
            self.proxy(url, {"User-Agent": "TrendExplorer/1.0"})

        # /reddit/trending?t=day&limit=15
        elif parsed.path == "/reddit/trending":
            t = params.get("t", ["day"])[0]
            limit = params.get("limit", ["15"])[0]
            url = f"https://www.reddit.com/r/all/top.json?t={t}&limit={limit}&raw_json=1"
            self.proxy(url, {"User-Agent": "TrendExplorer/1.0"})

        # /vimeo?q=...
        elif parsed.path == "/vimeo":
            q = params.get("q", [""])[0]
            url = f"https://vimeo.com/search?q={urllib.parse.quote(q)}&sort=plays"
            # Use Vimeo's public search via their API without auth
            api_url = f"https://api.vimeo.com/videos?query={urllib.parse.quote(q)}&sort=plays&direction=desc&per_page=10&fields=name,link,pictures.sizes,stats.plays,user.name,metadata.connections.likes.total,metadata.connections.comments.total"
            self.proxy(api_url, {
                "Authorization": "Bearer 89f27763f0c127b88a4dc701b6a0cd5a",
                "Accept": "application/vnd.vimeo.*+json;version=3.4"
            })

        # /vimeo/trending
        elif parsed.path == "/vimeo/trending":
            api_url = "https://api.vimeo.com/channels/staffpicks/videos?per_page=10&fields=name,link,pictures.sizes,stats.plays,user.name,metadata.connections.likes.total"
            self.proxy(api_url, {
                "Authorization": "Bearer 89f27763f0c127b88a4dc701b6a0cd5a",
                "Accept": "application/vnd.vimeo.*+json;version=3.4"
            })

        # health check
        elif parsed.path == "/ping":
            self.respond(200, {"status": "ok"})

        else:
            self.respond(404, {"error": "not found"})

    def proxy(self, url, headers={}):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as res:
                data = res.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_cors()
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self.respond(500, {"error": str(e)})

    def respond(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_cors()
        self.end_headers()
        self.wfile.write(data)

if __name__ == "__main__":
    print(f"")
    print(f"  TrendExplorer Backend")
    print(f"  Çalışıyor: http://localhost:{PORT}")
    print(f"  Durdurmak için: Ctrl + C")
    print(f"")
    httpd = HTTPServer(("0.0.0.0", PORT), Handler)
    httpd.serve_forever()
