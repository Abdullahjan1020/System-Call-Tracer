# Chhota local server: browser ki command leta hai, ./mytrace --json chalata hai,
# aur events JSON mein wapas deta hai. Sirf Python standard library.
# Chalao:  python3 ui/server.py   phir browser mein http://localhost:8000
import json, os, shlex, subprocess, sys, tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer

UI_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(UI_DIR)
TRACER = os.path.join(PROJECT, "mytrace")
MAX_EVENTS = 20000


def run_tracer(cmd):
    args = shlex.split(cmd)
    if not args:
        return {"error": "Command khali hai"}
    # Trace JSON alag file mein aata hai, taake program ke apne output se mix na ho
    tmp = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False)
    tmp.close()
    try:
        p = subprocess.run([TRACER, "--json", tmp.name] + args, capture_output=True,
                           text=True, errors="replace", timeout=10, cwd=PROJECT)
        with open(tmp.name) as f:
            lines = f.read().splitlines()
    except subprocess.TimeoutExpired:
        return {"error": "10 second se zyada lag gaye, command rok di gayi"}
    finally:
        os.unlink(tmp.name)
    events, summary = [], None
    for line in lines:
        e = json.loads(line)
        if e["type"] == "summary":
            summary = e
        else:
            events.append(e)
    return {"events": events[:MAX_EVENTS], "truncated": len(events) > MAX_EVENTS,
            "summary": summary, "stdout": p.stdout, "stderr": p.stderr}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def host_ok(self):
        # sirf localhost se aane do (doosri websites se misuse na ho)
        return self.headers.get("Host", "").split(":")[0] in ("localhost", "127.0.0.1")

    def do_GET(self):
        if self.path in ("/", "/index.html") and self.host_ok():
            with open(os.path.join(UI_DIR, "index.html"), "rb") as f:
                self.reply(200, f.read(), "text/html; charset=utf-8")
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        ok = (self.path == "/api/run" and self.host_ok() and
              self.headers.get("Content-Type", "").startswith("application/json"))
        if not ok:
            return self.reply(400, {"error": "bad request"})
        size = int(self.headers.get("Content-Length", 0))
        cmd = json.loads(self.rfile.read(size) or b"{}").get("cmd", "")
        self.reply(200, run_tracer(cmd))

    def log_message(self, fmt, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    if not os.path.exists(TRACER):
        sys.exit("mytrace nahi mili. Pehle project folder mein 'make' chalao.")
    print("UI chal rahi hai: http://localhost:%d  (band karne ke liye Ctrl+C)" % port)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
