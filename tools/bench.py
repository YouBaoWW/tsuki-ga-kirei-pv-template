# -*- coding: utf-8 -*-
# 网页工作台的后台：状态、上传、点位、提示词，以及一次只跑一个的任务（处理 / 画图 / 出片 / 检查……）
import os, sys, re, json, time, threading, subprocess, webbrowser
import numpy as np, cv2
import common as C, server, pic, points, song, draw
from pictures import PIC, EDIT, ALL, COVER

THUMB = {}
def thumb(path, w=420):
    s = os.stat(path); k = (path, s.st_mtime_ns, w)
    if k not in THUMB:
        a = C.rd(path); a = a[..., :3] if a.shape[2] == 4 and a[..., 3].min() > 250 else a
        if a.shape[2] == 4: al = a[..., 3:] / 255.; a = (a[..., :3] * al + np.array([96, 74, 70]) * (1 - al)).astype('u1')
        a = cv2.resize(a, (w, round(a.shape[0] * w / a.shape[1])), interpolation=cv2.INTER_AREA); THUMB[k] = cv2.imencode('.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tobytes()
        if len(THUMB) > 400: THUMB.pop(next(iter(THUMB)))
    return THUMB[k]
def rel(f):
    if not f: return None
    f = os.path.abspath(f); r = os.path.abspath(C.ROLE); return '/role/' + os.path.relpath(f, r).replace('\\', '/') if f.startswith(r + os.sep) else '/files/' + os.path.relpath(f, C.ROOT).replace('\\', '/')

class Job:
    """one long task at a time, as a process of its own, so that it can be stopped"""
    def __init__(self): self.p = None; self.lines = []; self.name = ''; self.code = None; self.t0 = 0; self.lock = threading.Lock()
    def busy(self): return self.p is not None and self.p.poll() is None
    def start(self, name, args, env=None):
        with self.lock:
            if self.busy(): return False
            self.name, self.lines, self.code, self.t0 = name, [], None, time.time()
            self.p = subprocess.Popen([sys.executable, '-X', 'utf8', '-u', C.P('moban.py'), *args], cwd=C.ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, 'PYTHONIOENCODING': 'utf-8', **(env or {})}, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0))
            threading.Thread(target=self.read, args=(self.p,), daemon=True).start(); return True
    def read(self, p):
        for l in p.stdout:
            l = l.decode('utf-8', 'replace').rstrip()
            if l: self.lines.append(l)
            if len(self.lines) > 600: del self.lines[:200]
        self.code = p.wait()
    def stop(self):
        if self.busy():
            if os.name == 'nt': C.run(['taskkill', '/F', '/T', '/PID', str(self.p.pid)], capture_output=True)
            else: self.p.kill()
            self.lines.append('已停止。')
    def state(self):
        t = '\n'.join(self.lines[-60:]); m = re.findall(r'(\d+)/(\d+)', t); return {'busy': self.busy(), 'name': self.name, 'code': self.code, 'lines': self.lines[-200:], 'sec': round(time.time() - self.t0) if self.t0 else 0, 'part': [int(v) for v in m[-1]] if m else None}
JOB = Job()

def state():
    R, P, S, st, r = pic.raws(C.ROLE), C.points(C.ROLE), C.load(os.path.join(C.ROLE, '成品', '记录.json'), {}) or {}, C.points(C.STAND), C.role(); hand = C.load(os.path.join(C.ROLE, '手动点位.json'), {}) or {}; halo = bool(r.get('光环') and r['光环'].get('开', True)); when = C.load(C.P('engine', 'data', 'when.json'), {}) or {}; L = []
    for k in ALL:
        e = k in EDIT; d = EDIT[k] if e else PIC[k]; own = k in R; s = S.get(k, {}); new = own and (s.get('raw', '')[:-2] != pic.stamp(R[k]) and not s.get('raw', '').startswith(pic.stamp(R[k])))
        L.append({'id': k, 'zh': d[2], 'check': d[3], 'when': when.get(k) or d[1], 'base': d[0] if e else None, 'tall': (PIC[d[0]][0] if e else d[0])[1] > 1200, 'own': own, 'ready': own and k in P and not s.get('error'), 'todo': bool(new), 'note': s.get('note', []) if own else [], 'raw': rel(R.get(k)), 'v': pic.stamp(R[k]) if own else '', 'stand': f'/thumb/s/{k}.jpg', 'thumb': f'/thumb/r/{k}.jpg?{pic.stamp(R[k])}' if own else None, 'big': rel(R.get(k) or draw.standin(k)), 'hand': k in hand, 'pts': points.handles(k, P.get(k) or st.get(k, {}), halo) if k in st else []})
    cov = next((f for f in (os.path.join(C.ROLE, '原图', 'COVER' + e) for e in draw.IMG) if os.path.exists(f)), None); outs = sorted((f for f in os.listdir(C.OUT) if f.lower().endswith(('.mp4', '.jpg', '.png'))), key=lambda f: -os.path.getmtime(os.path.join(C.OUT, f))) if os.path.isdir(C.OUT) else []
    return {'role': r, 'sheets': [rel(f) + f'?{int(os.path.getmtime(f))}' for f in draw.sheets()], 'pics': L, 'cover': {'own': rel(cov), 'stand': '/thumb/s/COVER.jpg', 'zh': COVER[2], 'check': COVER[3]}, 'song': bool(song.audio()), 'lyrics': song.has_lyrics(), 'songmsg': SONGMSG[-6:], 'codex': bool(draw.codex()), 'halopic': os.path.exists(os.path.join(C.ROLE, '光环.png')), 'outs': [{'n': f, 'u': rel(os.path.join(C.OUT, f)), 'mb': round(os.path.getsize(os.path.join(C.OUT, f)) / 1e6, 1)} for f in outs[:12]], 'length': song.table()['length'], 'job': JOB.state(), 'folder': os.path.basename(C.ROLE)}
SONGMSG = []
def upload(kind, k, name, b):
    e = os.path.splitext(name)[1].lower()
    if kind in ('picture', 'sheet', 'halo', 'cover'):
        if e not in draw.IMG: return '请放 png、jpg 或 webp 图片'
        if cv2.imdecode(np.frombuffer(b, 'u1'), -1) is None: return '这个文件不是能读的图片'
    if kind in ('picture', 'cover'):
        if kind == 'cover': k = 'COVER'
        elif k not in ALL: return '没有这个图号'
        d = os.path.join(C.ROLE, '原图'); os.makedirs(d, exist_ok=True)
        for x in draw.IMG:
            o = os.path.join(d, k + x)
            if os.path.exists(o): z = os.path.join(C.ROLE, '旧图'); os.makedirs(z, exist_ok=True); os.replace(o, os.path.join(z, f'{k}_{time.strftime("%m%d_%H%M%S")}{x}'))
        f = os.path.join(d, k + e)
    elif kind == 'sheet': n = len(draw.sheets()); f = os.path.join(C.ROLE, f'设定图{n + 1 if n else ""}{e}')
    elif kind == 'halo': f = os.path.join(C.ROLE, '光环.png')
    elif kind == 'song' and e in ('.wav', '.flac', '.mp3', '.m4a', '.aac', '.ogg', '.opus') or kind == 'lyrics' and e == '.lrc':
        for o in os.listdir(C.SONG):
            x = os.path.splitext(o)[1].lower()
            if os.path.isfile(os.path.join(C.SONG, o)) and ((kind == 'song' and x in ('.wav', '.flac', '.mp3', '.m4a', '.aac', '.ogg', '.opus')) or (kind == 'lyrics' and x == '.lrc' and o == os.path.basename(name))): os.remove(os.path.join(C.SONG, o))
        f = os.path.join(C.SONG, os.path.basename(name))
    else: return '这里放不了这种文件'
    os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'wb').write(b)
    if kind in ('song', 'lyrics'):
        try: SONGMSG[:] = song.scan()
        except SystemExit as x: SONGMSG[:] = [str(x)]
    return None

def api(h, p, q, body):
    if p == '/' and body is None: h.file(C.P('engine', 'bench.html')); return True
    if p.startswith('/thumb/') and body is None:
        s, k = p[7:].split('/'); k = os.path.splitext(k)[0]; f = (draw.standin(k) if s == 's' else pic.raws(C.ROLE).get(k)) if k in ALL or k == 'COVER' else None
        if not f: h.out(404); return True
        h.out(200, thumb(f), 'image/jpeg'); return True
    if not p.startswith('/api/'): return False
    a = p[5:]; ok = lambda **k: (h.out(200, {'ok': True, **k}), True)[1]; no = lambda m: (h.out(200, {'ok': False, 'why': m}), True)[1]
    if body is None:
        if a == 'state': h.out(200, state()); return True
        if a == 'job': h.out(200, JOB.state()); return True
        if a == 'prompt': k = q.get('id', ''); h.out(200, {'text': draw.brief(k)}); return True
        return False
    J = lambda: json.loads(bytes(body).decode('utf-8') or '{}')
    if a == 'role': C.save(os.path.join(C.ROLE, '角色.json'), J()); return ok()
    if a == 'upload': w = upload(q.get('kind'), q.get('id'), q.get('name', ''), bytes(body)); return no(w) if w else ok(msg=SONGMSG)
    if a == 'remove':
        k = q.get('id'); f = pic.raws(C.ROLE).get(k) or (draw.drawn('COVER') if k == 'COVER' else None)
        if f: z = os.path.join(C.ROLE, '旧图'); os.makedirs(z, exist_ok=True); os.replace(f, os.path.join(z, f'{k}_{time.strftime("%m%d_%H%M%S")}{os.path.splitext(f)[1]}'))
        elif q.get('kind') == 'sheet':
            for f in draw.sheets(): z = os.path.join(C.ROLE, '旧图'); os.makedirs(z, exist_ok=True); os.replace(f, os.path.join(z, os.path.basename(f)))
        elif q.get('kind') == 'halo' and os.path.exists(os.path.join(C.ROLE, '光环.png')): os.remove(os.path.join(C.ROLE, '光环.png'))
        JOB.start('收尾', ['process']) if k in ALL else None; return ok()
    if a == 'points':
        k = q.get('id'); f = os.path.join(C.ROLE, '手动点位.json'); H = C.load(f, {}) or {}
        if k not in ALL: return no('没有这个图号')
        if JOB.busy(): return no('正在忙别的，等它做完再保存')
        d = J()
        if d: H[k] = {**H.get(k, {}), **d}
        else: H.pop(k, None)
        C.save(f, H); JOB.start('更新点位', ['process', k]); return ok()
    if a == 'run':
        c = q.get('cmd'); ids = [k for k in q.get('ids', '').split(',') if k in ALL + ['COVER']]; w = q.get('w', '1920'); go = {'process': ('处理图片', ['process', *ids]), 'draw': ('Codex 画图', ['draw', *ids, '--jobs', q.get('jobs', '4')]), 'render': ('出片', ['render', '--w', w if w in ('960', '1280', '1920', '2560', '3840') else '1920'] + (['--empty', '1', '--name', f'无人物_{int(w) * 9 // 16}p60.mp4'] if q.get('empty') else [])), 'check': ('检查', ['check']), 'overview': ('总览图', ['overview']), 'cover': ('封面', ['cover']), 'intro': ('简介', ['intro'])}.get(c)
        if not go: return no('没有这个命令')
        return ok() if JOB.start(*go) else no('正在忙：' + JOB.name)
    if a == 'stop': JOB.stop(); return ok()
    if a == 'open':
        if os.name == 'nt': os.startfile(C.OUT if q.get('what') == 'out' else C.ROLE)
        return ok()
    return False

def run(port=0, show=True):
    os.makedirs(os.path.join(C.ROLE, '原图'), exist_ok=True); os.makedirs(C.OUT, exist_ok=True); os.makedirs(C.SONG, exist_ok=True)
    try: SONGMSG[:] = song.scan()
    except SystemExit as x: SONGMSG[:] = [str(x)]
    s = server.serve(api, port); print(f'工作台已打开：{s.base}\n关掉这个窗口，工作台就停止。', flush=True)
    if show and not os.environ.get('MOBAN_QUIET'): webbrowser.open(s.base)
    try:
        while True: time.sleep(3600)
    except KeyboardInterrupt: JOB.stop(); s.shutdown()
    return 0
