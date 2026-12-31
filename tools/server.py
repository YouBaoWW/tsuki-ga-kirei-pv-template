# -*- coding: utf-8 -*-
# 本机小服务：把引擎、素体、角色图和歌曲拼成一个网站给浏览器看，只监听 127.0.0.1
import os, re, json, threading, time, subprocess, tempfile, shutil, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import unquote, urlparse, parse_qs
import common as C, song

MIME = {'.js': 'text/javascript', '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.ttf': 'font/ttf', '.woff2': 'font/woff2', '.css': 'text/css', '.lrc': 'text/plain; charset=utf-8', '.wav': 'audio/wav', '.mp4': 'video/mp4', '.m4a': 'audio/mp4', '.svg': 'image/svg+xml'}

def rgb(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
def data_js():
    """everything the engine needs to know about the drawings and the words, as a module"""
    r = C.role(); pts = dict(C.points(C.STAND)); pts.update(C.points(C.ROLE)); face, ball, ring, eye, pt = {}, {}, {}, {}, {}
    for k, q in pts.items():
        face[k] = {a: q[a] for a in ('f', 'w', 'h', 'z', 'full') if a in q}
        if 'ball' in q: ball[k] = q['ball']
        if 'ring' in q: ring[k] = q['ring']
        if q.get('eyes'): eye[k] = q['eyes']
        pt[k] = {a: v for a, v in q.items() if a not in ('f', 'w', 'h', 'z', 'full', 'ball', 'ring', 'eyes', 'k', 'hands', 'score')}
    for a, k in C.ALIAS.items():
        if k in face:
            face[a] = dict(face[k]); pt[a] = pt[k]
            for d in (ring, eye):
                if k in d: d[a] = d[k]
    pt['COVER'] = {'face': [975, 505], 'moon': [968, 913], 'lamp': [234, 563], **(r.get('封面点位') or {})}
    h = r.get('光环'); opt = {'halo': None, 'empty': bool(os.environ.get('MOBAN_EMPTY') or r.get('不显示人物'))}
    if h and h.get('开', True):
        c = rgb(h.get('颜色', '#FF6E86')); top = max(c); lamp = [v / top for v in c]
        opt['halo'] = {'c0': h.get('颜色', '#FF6E86'), 'c1': h.get('亮部颜色', '#FFB9C4'), 'cg': h.get('光晕颜色') or '#%02X%02X%02X' % tuple(round(255 * v) for v in lamp), 'lamp': h.get('灯光') or lamp}
    s = song.info(); text = {'title': s['title'], 'artist': s['artist'], 'credit': r.get('片尾名字') or r.get('名字') or '素体', 'cover': r.get('封面署名') or f"{s['artist'].replace('  ', ' ')}　{r.get('片尾名字') or r.get('名字') or '素体'} 二创PV", 'zh': s['zh'], 'rows': r.get('片尾') or [['曲・詞', 'カササギ'], ['歌', '初音ミク'], ['角色', r.get('片尾名字') or r.get('名字') or '素体'], ['二创 PV', '非营利同人作品']]}
    own = {k: 1 for k in C.points(C.ROLE)}; own.update({a: 1 for a, k in C.ALIAS.items() if k in own}); d = dict(OWN=own, FACE=face, BALL=ball, RING=ring, EYE=eye, PT=pt, OPT=opt, TEXT=text)
    return '// made by tools/server.py from 点位.json and 角色.json\n' + '\n'.join(f'export const {k} = {json.dumps(v, ensure_ascii=False)};' for k, v in d.items()) + '\n'

def resolve(p):
    """path of a request -> file on disk"""
    m = re.match(r'^/assets/hi/([A-Za-z0-9_]+)\.png$', p)
    if m and C.art(m[1]): return C.art(m[1])
    m = re.match(r'^/assets/maps/([A-Za-z0-9_]+?)(_n|_r|_m|_sdf)\.png$', p)
    if m:
        s = C.src(m[1])
        if s:
            for e in ('.png', '.webp'):
                f = os.path.join(s[0], '成品', 'maps', s[1] + m[2] + e)
                if os.path.exists(f): return f
    if p == '/assets/cover/art.png': return next((f for b in (C.ROLE, C.STAND) for f in (os.path.join(b, '成品', 'cover.png'), os.path.join(b, '成品', 'cover.webp')) if os.path.exists(f)), None)
    if p.startswith('/role/'): f = os.path.abspath(os.path.join(C.ROLE, p[6:])); return f if f.startswith(os.path.abspath(C.ROLE) + os.sep) else None
    if p.startswith('/files/'):                                                  # drawings, contact sheets and films, for the workbench
        f = os.path.abspath(C.P(p[7:])); ok = [C.ROLE, C.STAND, C.OUT, C.CHECK, C.SONG]
        return f if any(f.startswith(os.path.abspath(b) + os.sep) for b in ok) else None
    f = os.path.abspath(C.ENGINE + p)
    if not f.startswith(os.path.abspath(C.ENGINE) + os.sep): return None
    return f[:-4] + '.webp' if f.endswith('.png') and not os.path.exists(f) and os.path.exists(f[:-4] + '.webp') else f                       # the pictures of the shared package are webp

class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def out(self, code, body=b'', mime='application/json', extra=()):
        if isinstance(body, str): body = body.encode('utf-8')
        elif not isinstance(body, (bytes, bytearray)): body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(code); self.send_header('Content-Type', mime); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store')
        for a, b in extra: self.send_header(a, b)
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(body)
    def file(self, f):
        if not f or not os.path.isfile(f): return self.out(404, {'error': 'missing'})
        n = os.path.getsize(f); a, b, code = 0, n - 1, 200; m = re.match(r'bytes=(\d*)-(\d*)', self.headers.get('Range', ''))
        if m and (m[1] or m[2]):
            a, b = (int(m[1]), int(m[2]) if m[2] else n - 1) if m[1] else (n - int(m[2]), n - 1); b = min(b, n - 1); code = 206
        self.send_response(code); self.send_header('Content-Type', MIME.get(os.path.splitext(f)[1].lower()) or mimetypes.guess_type(f)[0] or 'application/octet-stream'); self.send_header('Content-Length', str(b - a + 1)); self.send_header('Accept-Ranges', 'bytes'); self.send_header('Cache-Control', 'no-store')
        if code == 206: self.send_header('Content-Range', f'bytes {a}-{b}/{n}')
        self.end_headers()
        if self.command == 'HEAD': return
        with open(f, 'rb') as h:
            h.seek(a); left = b - a + 1
            while left > 0:
                c = h.read(min(1 << 20, left))
                if not c: break
                self.wfile.write(c); left -= len(c)
    def body(self):
        n = int(self.headers.get('Content-Length') or 0); b = bytearray(n); v = memoryview(b); i = 0
        while i < n:
            k = self.rfile.readinto(v[i:])
            if not k: raise ConnectionError('body cut off')
            i += k
        return b
    def local(self):                                                             # only pages of this very server may talk to it
        h = (self.headers.get('Host') or '').split(':')[0]; o = self.headers.get('Origin')
        return h in ('127.0.0.1', 'localhost') and (not o or o == f'http://{self.headers.get("Host")}')
    def handle_one(self):
        u = urlparse(self.path); p = unquote(u.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if not self.local(): return self.out(403, {'error': 'local only'})
        x = self.server.extra
        if self.command == 'POST': return x(self, p, q, self.body()) or self.out(404, {'error': 'unknown'})
        if x(self, p, q, None): return
        if p == '/data.js': return self.out(200, data_js(), 'text/javascript')
        if p == '/assets/lyrics/lyrics.lrc': return self.out(200, song.lrc('ja'), 'text/plain; charset=utf-8')
        if p == '/assets/lyrics/lyrics_zh.lrc': return self.out(200, song.lrc('zh'), 'text/plain; charset=utf-8')
        if p == '/song': return self.file(song.audio())
        return self.file(resolve(p))
    def do_GET(self):
        try: self.handle_one()
        except (ConnectionError, BrokenPipeError): pass
        except Exception as e:
            try: self.out(500, {'error': f'{type(e).__name__}: {e}'})
            except Exception: pass
    do_POST = do_HEAD = do_GET

class Server(ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = False
    def handle_error(self, request, client): pass
def serve(extra=lambda *a: False, port=0):
    s = Server(('127.0.0.1', port), Handler); s.extra = extra; threading.Thread(target=s.serve_forever, daemon=True).start(); s.base = f'http://127.0.0.1:{s.server_address[1]}/'; return s

FLAGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--no-first-run', '--no-default-browser-check', '--mute-audio', '--window-size=1000,700'] + (['--use-angle=d3d11'] if os.name == 'nt' else [])
class Page:
    """a headless browser that opens one page of the engine and works off one job; the page fetches it from /_job and sends back frames or pictures"""
    def __init__(self, url, job, sink=None, stall=60, page='film.html'):
        self.job, self.sink, self.bad, self.done, self.beat, self.result = job, sink, None, threading.Event(), time.time() + 60, None
        self.srv = serve(self.answer); self.dir = tempfile.mkdtemp(prefix='moban-'); self.stall = stall
        self.ps = subprocess.Popen([C.browser(), '--headless=new', '--user-data-dir=' + self.dir, *FLAGS, self.srv.base + url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    def answer(self, h, p, q, body):
        if p == '/_job': h.out(200, self.job); return True
        if body is None: return False
        if p == '/_v':
            if self.bad is None:
                try: self.sink(body)
                except Exception as e: self.bad = f'写入失败：{e}'; self.done.set()
            self.beat = time.time(); h.out(204); return True
        if p in ('/_fail', '/_done'):
            s = bytes(body).decode('utf-8', 'replace')
            if p == '/_fail': self.bad = self.bad or s
            else: self.result = s
            h.out(204); self.done.set(); return True
        if p == '/_beat': self.beat = time.time(); h.out(204); return True
        if p.startswith('/_save/'):
            f = os.path.abspath(C.P(p[7:]))
            if not any(f.startswith(os.path.abspath(b) + os.sep) for b in (C.CHECK, C.OUT)): h.out(403); return True
            os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'wb').write(body); self.beat = time.time(); h.out(204); return True
        return False
    def wait(self, tick=None):
        while not self.done.wait(1):
            if tick: tick()
            if self.ps.poll() is not None and not self.done.wait(3): self.bad = self.bad or f'浏览器意外退出（{self.ps.returncode}）'; break
            if time.time() - self.beat > self.stall: self.bad = self.bad or '浏览器长时间没有反应'; break
        self.close()
        if self.bad: raise RuntimeError(self.bad)
        return self.result
    def close(self):
        if self.ps.poll() is None:
            if os.name == 'nt': C.run(['taskkill', '/F', '/T', '/PID', str(self.ps.pid)], capture_output=True)
            else: self.ps.kill()
        try: self.ps.wait(10)
        except Exception: pass
        self.srv.shutdown(); self.srv.server_close()
        for _ in range(8):
            shutil.rmtree(self.dir, ignore_errors=True)
            if not os.path.exists(self.dir): break
            time.sleep(.4)
