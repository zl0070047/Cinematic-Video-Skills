"""Single-use loopback origin serving only a pinned Three.js build and a shader."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import time
import webbrowser
import zipfile


def modules(package):
    names = ('three.webgpu.min.js','three.tsl.min.js','three.core.min.js')
    if not package:
        raise ValueError('Missing package')
    if package.is_file():
        try:
            with zipfile.ZipFile(package) as archive:
                data = {name:archive.read('build/'+name) for name in names}
        except zipfile.BadZipFile as exc:
            raise ValueError('Invalid Three.js bundle') from exc
    else:
        data = {name:(package/'build'/name).read_bytes() for name in names}
    if b'const t="180"' not in data['three.core.min.js'][:180]:
        raise ValueError('Use Three.js r180')
    return data


def bake(package,out,open_browser=True):
    data = modules(package)
    if out.exists():
        raise ValueError('Keep previous texture, create a new revision')
    token = '/'+secrets.token_urlsafe(24)+'/'
    data[''] = Path(__file__).with_name('surface.html').read_bytes()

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
            tmp = out.with_suffix('.part')
            with tmp.open('xb') as f:
                f.write(body)
            tmp.rename(out)
            self.send_response(201)
            self.end_headers()

    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        origin = 'http://127.0.0.1:'+str(server.server_port)
        server.timeout = 1
        print(origin+token,flush=True)
        if open_browser:
            webbrowser.open(origin+token)
        end = time.monotonic()+90
        while not out.exists() and time.monotonic()<end:
            server.handle_request()
    if not out.exists():
        raise ValueError('WebGPU bake did not finish')
    return dict(texture=str(out),size=2048)
