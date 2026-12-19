#!/usr/bin/env python3
"""Web UI (stdlib only): python3 app.py -> http://localhost:8765

Endpoints:
  GET  /                      single-page UI
  GET  /api/subnet/<netuid>   live analysis of one subnet
  GET  /api/compare?ids=64,4  ranked comparison
  GET  /api/top?n=10          leaderboard across all subnets
  POST /analyze               free-text description analysis
"""
import json
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from agent import analyze, analyze_subnet, compare, leaderboard

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Subnet Diligence Agent — Bittensor</title>
<style>
:root{--bg:#0b0f17;--card:#131a29;--line:#24314d;--txt:#e8eefc;--dim:#93a4c4;
--good:#2ecc71;--warn:#f5b041;--bad:#e74c3c;--acc:#5b8cff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);
font:16px/1.5 system-ui,Segoe UI,Roboto,sans-serif}
main{max-width:920px;margin:0 auto;padding:32px 18px 64px}
h1{font-size:34px;margin:0 0 4px}h1 span{color:var(--acc)}
.sub{color:var(--dim);margin:0 0 24px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;
padding:20px;margin:16px 0}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
input,textarea{background:#0d1422;color:var(--txt);border:1px solid var(--line);
border-radius:9px;padding:10px 12px;font:inherit}
input{width:130px}textarea{width:100%;min-height:84px}
button{background:var(--acc);color:#fff;border:0;border-radius:9px;
padding:10px 16px;font:inherit;font-weight:600;cursor:pointer}
button.ghost{background:transparent;border:1px solid var(--line);color:var(--txt)}
button:disabled{opacity:.5;cursor:wait}
.score{font-size:56px;font-weight:800;line-height:1}
.verdict{font-weight:700;letter-spacing:.06em}
.bar{height:10px;background:#0d1422;border-radius:6px;overflow:hidden;margin:6px 0 14px}
.bar i{display:block;height:100%}
.comp{display:grid;grid-template-columns:190px 1fr 74px;gap:10px;align-items:center;
padding:5px 0;border-bottom:1px dashed var(--line);font-size:14px}
.comp .bar{margin:0;height:7px}.comp small{color:var(--dim);display:block}
ul{margin:6px 0;padding-left:20px}.good{color:var(--good)}.warn{color:var(--warn)}
.bad{color:var(--bad)}.dim{color:var(--dim);font-size:14px}
table{width:100%;border-collapse:collapse;font-size:15px}
td,th{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left}
a{color:var(--acc)}pre{white-space:pre-wrap}
</style></head><body><main>
<h1>Subnet <span>Diligence</span> Agent</h1>
<p class="sub">Due diligence on any Bittensor subnet from live on-chain data —
transparent 0–100 rubric, qualitative review routed through inference
subnets (Chutes SN64 → Targon SN4). Track 3: Build with Subnets.</p>

<div class="card"><div class="row">
<label>Netuid <input id="netuid" type="number" value="64" min="0"></label>
<button id="go">Analyze subnet</button>
<button class="ghost" data-cmp="64,4,1">Compare SN64 · SN4 · SN1</button>
<button class="ghost" id="top">Top 10 leaderboard</button>
</div></div>

<div class="card">
<textarea id="text" placeholder="…or paste any subnet description for a qualitative review"></textarea>
<div class="row" style="margin-top:10px"><button class="ghost" id="gotext">Analyze text</button></div>
</div>

<div id="out"></div>
<p class="dim">Data: free Taoswap public API (api.taoswap.org), no key.
Built with AI assistance, disclosed. Research aid, not financial advice.</p>
</main><script>
const out=document.getElementById('out');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const cls=v=>v==='PROMISING'?'good':v==='WATCH'?'warn':'bad';
const col=v=>v==='PROMISING'?'var(--good)':v==='WATCH'?'var(--warn)':'var(--bad)';
async function load(url,opts){out.innerHTML='<div class="card">Analyzing live subnet data…</div>';
 try{const r=await fetch(url,opts);const d=await r.json();
 if(!r.ok)throw new Error(d.error||r.status);return d}
 catch(e){out.innerHTML='<div class="card bad">Error: '+esc(e.message)+'</div>';throw e}}
function renderOne(d){const m=d.metrics||{};
 out.innerHTML=`<div class="card"><div class="row" style="justify-content:space-between">
 <div><div class="score ${cls(d.verdict)}">${d.score}</div>
 <div class="verdict ${cls(d.verdict)}">${esc(d.verdict)}</div></div>
 <div><h2 style="margin:0">SN${d.netuid} — ${esc(d.name)}</h2>
 <p class="dim" style="margin:4px 0">${esc(d.description)}</p>
 ${d.github?`<a href="${esc(d.github)}">${esc(d.github)}</a>`:''}</div></div>
 <div class="bar"><i style="width:${d.score}%;background:${col(d.verdict)}"></i></div>
 ${(d.components||[]).map(c=>`<div class="comp"><div>${esc(c.name)}<small>${esc(c.note)}</small></div>
 <div class="bar"><i style="width:${100*c.points/c.max}%;background:var(--acc)"></i></div>
 <div>${c.points} / ${c.max}</div></div>`).join('')}
 <h3 class="good">Strengths</h3><ul>${(d.strengths||[]).map(s=>`<li>${esc(s)}</li>`).join('')||'<li class="dim">none detected</li>'}</ul>
 <h3 class="bad">Risks</h3><ul>${(d.risks||[]).map(s=>`<li>${esc(s)}</li>`).join('')||'<li class="dim">none detected</li>'}</ul>
 <p class="dim">Emission ${(+m.emission_percent).toFixed(2)}% · Market cap ${Math.round(m.market_cap_tao).toLocaleString()} TAO ·
 Holders ${Math.round(m.holders).toLocaleString()} · Pool ${Math.round(m.pool_tao).toLocaleString()} TAO ·
 30d trend ${(+m.price_trend_30d_pct).toFixed(1)}%<br>${esc(d.provider)} · source: ${esc(d.data_source)}</p></div>`}
function renderRows(rows,title){out.innerHTML=`<div class="card"><h2>${title}</h2><table>
 <tr><th>Subnet</th><th>Score</th><th>Verdict</th><th>Emission</th><th>Market cap (TAO)</th></tr>
 ${rows.map(r=>`<tr><td>SN${r.netuid} ${esc(r.name)}</td><td><b>${r.score}</b></td>
 <td class="${cls(r.verdict)}">${esc(r.verdict)}</td>
 <td>${(+r.emission_percent).toFixed(2)}%</td>
 <td>${Math.round(r.market_cap_tao).toLocaleString()}</td></tr>`).join('')}</table></div>`}
document.getElementById('go').onclick=async()=>{
 renderOne(await load('/api/subnet/'+document.getElementById('netuid').value))};
document.querySelector('[data-cmp]').onclick=async e=>{
 renderRows(await load('/api/compare?ids='+e.target.dataset.cmp),'Head-to-head comparison')};
document.getElementById('top').onclick=async()=>{
 renderRows(await load('/api/top?n=10'),'Top 10 subnets by diligence score (live)')};
document.getElementById('gotext').onclick=async()=>{
 const d=await load('/analyze',{method:'POST',body:document.getElementById('text').value});
 out.innerHTML=`<div class="card"><div class="score ${cls(d.verdict)}">${d.score}</div>
 <div class="verdict ${cls(d.verdict)}">${esc(d.verdict)}</div>
 <h3 class="good">Strengths</h3><ul>${d.strengths.map(s=>`<li>${esc(s)}</li>`).join('')}</ul>
 <h3 class="bad">Risks</h3><ul>${d.risks.map(s=>`<li>${esc(s)}</li>`).join('')}</ul>
 <p class="dim">${esc(d.provider)}</p></div>`};
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        u = urlparse(self.path)
        try:
            if u.path == "/":
                self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            elif u.path.startswith("/api/subnet/"):
                self._send(200, analyze_subnet(u.path.rsplit("/", 1)[1]))
            elif u.path == "/api/compare":
                ids = parse_qs(u.query).get("ids", [""])[0]
                self._send(200, compare([int(x) for x in ids.split(",") if x.strip()]))
            elif u.path == "/api/top":
                n = int(parse_qs(u.query).get("n", ["10"])[0])
                self._send(200, leaderboard(max(1, min(n, 50))))
            elif u.path == "/health":
                self._send(200, {"ok": True})
            else:
                self._send(404, {"error": "not found"})
        except ValueError as e:
            self._send(400, {"error": str(e)})
        except urllib.error.URLError as e:
            self._send(502, {"error": f"upstream data API unreachable: {e.reason}"})

    def do_POST(self):
        if urlparse(self.path).path != "/analyze":
            return self._send(404, {"error": "not found"})
        text = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        try:
            self._send(200, analyze(text))
        except ValueError as e:
            self._send(400, {"error": str(e)})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("Subnet Diligence Agent -> http://localhost:8765")
    HTTPServer(("127.0.0.1", 8765), H).serve_forever()
