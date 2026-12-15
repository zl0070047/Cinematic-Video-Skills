"""Single-use loopback origin serving only a pinned Three.js build and a shader."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import secrets
import time
import webbrowser


def bake(package,out):
    package = package.resolve()
    if b'const t="180"' not in (package/'build/three.core.min.js').read_bytes()[:180]:
        raise ValueError('Use the Three.js 0.180.0 package directory')
    if out.exists():
        raise ValueError('Keep previous texture, create a new revision')
    token = '/'+secrets.token_urlsafe(24)+'/'
    files = {name:package/'build'/name for name in ('three.webgpu.min.js','three.core.min.js','three.tsl.min.js')}
    files[''] = Path(__file__).with_name('surface.html')
    data = {name:path.read_bytes() for name,path in files.items()}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_GET(self):
            if not self.path.startswith(token) or self.path[len(token):] not in data:
                return self.send_error(404)
            name = self.path[len(token):]
            self.send_response(200)
            self.send_header('Content-Type','application/javascript' if name else 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(data[name])

        def do_POST(self):
            size = int(self.headers.get('Content-Length','0'))
            if self.path!=token+'result' or self.headers.get('Origin')!=origin or not 0<size<=20971520:
                return self.send_error(403)
            self.connection.settimeout(8)
            body = self.rfile.read(size)
            if body[:8]!=b'\x89PNG\r\n\x1a\n' or body[16:24]!=bytes.fromhex('0000080000000800') or not body.endswith(bytes.fromhex('49454e44ae426082')):
                return self.send_error(400)
            out.parent.mkdir(exist_ok=True)
            with out.open('xb') as f:
                f.write(body)
            self.send_response(201)
            self.end_headers()

    with HTTPServer(('127.0.0.1',0),Handler) as server:
        origin = 'http://127.0.0.1:'+str(server.server_port)
        server.timeout = 1
        print(origin+token,flush=True)
        webbrowser.open(origin+token)
        end = time.monotonic()+90
        while not out.exists() and time.monotonic()<end:
            server.handle_request()
    if not out.exists():
        raise ValueError('WebGPU bake did not finish')
    return dict(texture=str(out),size=2048)
