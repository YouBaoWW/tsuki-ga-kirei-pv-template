# -*- coding: utf-8 -*-
# 路径、设置、读写图片、找浏览器和 ffmpeg
import os, sys, json, shutil, subprocess
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ.setdefault(v, '4')     # many small workers instead of a few that reserve memory for every core
import numpy as np, cv2
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
ENGINE, STAND, SONG, OUT = P('engine'), P('素体'), P('歌曲'), P('成片')
ROLE = os.environ.get('MOBAN_ROLE') or P((lambda s: s.get('角色文件夹') or '角色')(json.load(open(P('设置.json'), encoding='utf-8-sig')) if os.path.exists(P('设置.json')) else {}))
CHECK = P('检查')
ALIAS = {'A6F': 'CH_A6', 'P16H': 'P16'}            # the same drawing under a second name
PARTS = {'SH_N10': 'N10', 'SH_P14': 'P14', 'SH_MOON': 'CH_A1', 'N01HL': 'N01', 'N01HR': 'N01', 'N06F': 'N06', 'PALM': 'N08'}   # loose pieces and the drawing they are cut from

def load(path, default=None):
    try:
        with open(path, encoding='utf-8-sig') as f: return json.load(f)
    except FileNotFoundError: return default
def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f: json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
def rd(path, flag=cv2.IMREAD_UNCHANGED):           # cv2 cannot open paths with Chinese letters by itself
    if not os.path.exists(path): return None
    return cv2.imdecode(np.fromfile(path, 'u1'), flag)
def wr(path, im, q=2):
    os.makedirs(os.path.dirname(path), exist_ok=True); e = os.path.splitext(path)[1].lower()
    ok, b = cv2.imencode(e, im, [cv2.IMWRITE_PNG_COMPRESSION, q] if e == '.png' else [cv2.IMWRITE_WEBP_QUALITY, q] if e == '.webp' else [cv2.IMWRITE_JPEG_QUALITY, 90]); assert ok; b.tofile(path)

def role(): return load(os.path.join(ROLE, '角色.json'), {}) or {}
def settings(): return load(P('设置.json'), {}) or {}

def ffmpeg():
    f = settings().get('ffmpeg') or shutil.which('ffmpeg')
    if f: return f
    try:                                                                         # the one that came with the setup
        import glob, imageio_ffmpeg; f = [x for x in glob.glob(os.path.join(glob.escape(os.path.dirname(imageio_ffmpeg.__file__)), 'binaries', 'ffmpeg*')) if not x.endswith('.md')][0]; return short(f)
    except Exception:
        try: return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception: raise SystemExit('没有找到 ffmpeg。请先运行「1_安装.cmd」。')
def short(f):
    """Windows cannot start a program whose path has more than 260 letters: then its short name is used"""
    if os.name != 'nt' or len(f) < 250: return f
    import ctypes; b = ctypes.create_unicode_buffer(1000); n = ctypes.windll.kernel32.GetShortPathNameW('\\\\?\\' + os.path.abspath(f), b, 1000); return b.value.replace('\\\\?\\', '') if n else f
def browser():
    s = settings().get('浏览器'); c = [s] if s else []
    for b in (os.environ.get('ProgramFiles'), os.environ.get('ProgramFiles(x86)'), os.environ.get('LOCALAPPDATA')):
        if b: c += [os.path.join(b, 'Google', 'Chrome', 'Application', 'chrome.exe')]
    for b in (os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles')):
        if b: c += [os.path.join(b, 'Microsoft', 'Edge', 'Application', 'msedge.exe')]
    c += ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'] + [x for x in map(shutil.which, ('google-chrome', 'chromium', 'chrome', 'msedge')) if x]
    for x in c:
        if x and os.path.exists(x): return x
    raise SystemExit('没有找到 Chrome 或 Edge 浏览器。请安装其中一个，或在「设置.json」里写明路径。')
def free_gb():
    """memory that is still free"""
    try:
        if os.name == 'nt':
            import ctypes
            class M(ctypes.Structure): _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(x, ctypes.c_ulonglong) for x in ('tp', 'ap', 'tc', 'ac', 'tv', 'av', 'ax')]
            m = M(); m.n = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return min(m.ap, m.ac) / 2 ** 30
        return os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 2 ** 30
    except Exception: return 4.
def workers(each=1.3): return max(1, min(6, (os.cpu_count() or 4) // 3, int((free_gb() - .8) / each)))
def run(cmd, **k): return subprocess.run(cmd, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), **k)

# ---- which set a drawing comes from: the user's own one if it has been processed, else the stand-in
def points(base):
    """the points of a set. a drawing of the character without a face (a broken entry) does not count: the stand-in is shown instead"""
    p = load(os.path.join(base, '成品', '点位.json'), {}) or {}
    return p if base == STAND else {k: q for k, q in p.items() if 'f' in q or k in ('HAND_V', 'N08')}
def src(name):
    """(folder of the set, name in it) for a drawing or one of its pieces; None = not a drawing"""
    k = ALIAS.get(name, name); own = PARTS.get(k, k)
    if name == 'HALO': return next(((b, k) for b in (ROLE,) if os.path.exists(os.path.join(b, '成品', 'hi', 'HALO.png'))), None)
    for b in (ROLE, STAND):
        if own in points(b): return b, k
    return None
def art(name, kind='hi'):
    s = src(name)
    if not s: return None
    b, k = s
    for e in ('.png', '.webp'):
        f = os.path.join(b, '成品', kind, k + e)
        if os.path.exists(f): return f
    return None
def art_of(base, k):
    for e in ('.png', '.webp'):
        f = os.path.join(base, '成品', 'hi', k + e)
        if os.path.exists(f): return f
