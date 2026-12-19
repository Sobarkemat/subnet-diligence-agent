#!/usr/bin/env python3
"""Stdlib web UI: python3 app.py -> http://localhost:8765"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from agent import analyze

PAGE = """<!doctype html><title>Subnet Diligence Agent</title>
<h1>Subnet Diligence Agent</h1>
<p>Track 3: Build with Subnets — routed inference via Chutes SN64 / Targon SN4,
local analyzer fallback. AI-assisted build, disclosed.</p>
<textarea id=t rows=10 cols=80 placeholder="Paste subnet description..."></textarea><br>
<button onclick="go()">Analyze</button><pre id=o></pre>
<script>
async function go(){let r=await fetch('/analyze',{method:'POST',body:document.getElementById('t').value});
document.getElementById('o').textContent=JSON.stringify(await r.json(),null,2);}
</script>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(PAGE.encode())
    def do_POST(self):
        text = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        try:
            out, code = analyze(text), 200
        except ValueError as e:
            out, code = {"error": str(e)}, 400
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps(out).encode())
    def log_message(self, *a): pass

if __name__ == "__main__":
    print("http://localhost:8765")
    HTTPServer(("127.0.0.1", 8765), H).serve_forever()
