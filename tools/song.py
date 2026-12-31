# -*- coding: utf-8 -*-
# 歌曲和歌词。包里没有歌曲，也没有歌词；这里把用户自己放进「歌曲」文件夹的音频和 LRC 对到片子的时间轴上。
import os, re, glob, functools
import numpy as np
import common as C
DONE = C.P('歌曲', '成品'); JA, ZH, WAV = (os.path.join(DONE, n) for n in ('lyrics.lrc', 'lyrics_zh.lrc', 'song.wav'))
SIGN = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff\u3400-\u4dbf]'); KANA = re.compile(r'[\u3040-\u30ff]')

@functools.lru_cache(1)
def table(): return C.load(C.P('engine', 'data', 'timing.json'))
def info():
    t = table(); s = C.settings().get('歌曲', {}) or {}; return {'title': s.get('歌名') or t['title'], 'artist': s.get('作者') or t['artist'], 'zh': s.get('中文标题') or '想听你说「月色真美」！', 'length': t['length']}
def has_lyrics(): return os.path.exists(JA)
def audio(): return WAV if os.path.exists(WAV) else None
def stamp(t): return f'[{int(t // 60):02d}:{t % 60:05.2f}]'
def fill(shape, signs): k = iter(signs); return ''.join(next(k) if c == 'x' else c for c in shape)
def lrc(kind):
    f = JA if kind == 'ja' else ZH
    if os.path.exists(f): return open(f, encoding='utf-8').read()
    r = [f'[ti:{info()["title"]}]']                                               # no lyrics yet: every sign is a stand-in too
    for l in table()['lines']:
        ja = fill(l['shape'], '歌詞' * 20); r.append(stamp(l['t']) + ja + ('' if kind == 'ja' else f' / 第 {l["n"]} 句的中文字幕'))
    return '\n'.join(r) + '\n'

# ---- lyrics
def rows(text):
    """[(time, words)] of an .lrc, all stamps of a row, the offset tag included"""
    o = re.search(r'\[offset:\s*([+-]?\d+)\s*\]', text); off = -int(o[1]) / 1000 if o else 0; r = []
    for l in text.replace('\r', '').split('\n'):
        m = re.match(r'^((?:\s*\[\d+:\d+(?:[.:]\d+)?\])+)(.*)$', l)
        if m:
            w = re.sub(r'<\d+:\d+(?:\.\d+)?>', '', m[2]).strip()
            for a, b in re.findall(r'\[(\d+):(\d+(?:[.:]\d+)?)\]', m[1]): r.append((int(a) * 60 + float(b.replace(':', '.')) + off, w))
    return sorted((x for x in r if x[1]), key=lambda x: x[0])
def read(f):
    b = open(f, 'rb').read()
    for e in ('utf-8-sig', 'utf-16', 'gb18030', 'shift_jis'):
        try: return b.decode(e)
        except UnicodeError: pass
    raise SystemExit(f'读不懂这个文件的编码：{os.path.basename(f)}')
def split(r):
    """rows of one or two files -> (japanese rows, chinese rows)"""
    ja, zh, last, seen = [], [], None, set(); sg = lambda w: ''.join(c for c in w if SIGN.match(c))
    def add(t, w):                                                                # the same row may stand in both files
        k = (round(t, 1), sg(w))
        if k not in seen: seen.add(k); ja.append((t, w))
    for t, w in r:
        m = re.split(r'\s*[/／|｜]\s*', w, maxsplit=1)
        if len(m) == 2 and KANA.search(m[0]) and not KANA.search(m[1]): add(t, m[0]); zh.append((t, m[1])); last = t; continue
        if re.match(r'^\s*(作?[词詞曲]|作曲|作词|编曲|編曲|歌|唄|演唱|调教|混音|曲绘|映像|Lyrics|Music|Vocal)\s*[:：・]', w): continue     # who made what
        if last is not None and abs(t - last) < .06 and not KANA.search(w) and len(ja) > len(zh): zh.append((t, w)); continue
        if KANA.search(w): add(t, w); last = t
        elif sg(w) and not any(abs(t - x) < .06 for x, _ in ja) and not zh: add(t, w); last = t
        else: zh.append((t, w))
    return ja, zh
def import_lyrics(files):
    """returns (ok, messages)"""
    r = []; [r.extend(rows(read(f))) for f in files]; r.sort(key=lambda x: x[0]); ja, zh = split(r); L = table()['lines']; msg = []
    if not ja: return False, ['没有在文件里找到日文歌词行。需要带时间的 LRC。']
    # rows can be cut differently in another file: what counts is the run of signs
    run_ = [(c, t) for t, w in ja for c in w if SIGN.match(c)]; want = sum(len(l['g']) for l in L)
    if len(run_) == want: k = iter(run_); signs = [[next(k)[0] for _ in l['g']] for l in L]
    else:
        T = np.array([t for t, _ in ja]); sh = min((float(np.median([np.abs(T + d - l['t']).min() for l in L])), abs(d), d) for d in np.arange(-6, 6.01, .1))[2]; used = {}
        for t, w in ja: i = int(np.argmin([abs(t + sh - l['t']) for l in L])); used.setdefault(i, []).extend(c for c in w if SIGN.match(c))
        signs = []
        for i, l in enumerate(L):
            s = used.get(i, []); n = len(l['g'])
            if len(s) != n: msg.append(f'第 {i + 1} 句（{stamp(l["t"])[1:-1]}）应有 {n} 个字，文件里是 {len(s)} 个')
            signs.append((s + ['…'] * n)[:n])
        if len(msg) > 12: return False, [f'歌词和这支片子对不上：一共应有 {len(L)} 句 {want} 个字（只数假名和汉字），文件里是 {len(run_)} 个字。'] + msg[:12]
    Z = {}
    for t, w in zh: i = int(np.argmin([abs(t - l['t']) for l in L])); Z[i] = (Z[i] + ' ' + w) if i in Z else w
    os.makedirs(DONE, exist_ok=True); head = f'[ti:{info()["title"]}]\n'
    J = [fill(l['shape'], s) for l, s in zip(L, signs)]
    open(JA, 'w', encoding='utf-8', newline='\n').write(head + ''.join(stamp(l['t']) + j + '\n' for l, j in zip(L, J)))
    open(ZH, 'w', encoding='utf-8', newline='\n').write(head + ''.join(f'{stamp(l["t"])}{j} / {Z.get(i, "")}\n' for i, (l, j) in enumerate(zip(L, J))))
    if not Z: msg.append('文件里没有中文翻译，片子下方不会有中文字幕。')
    elif len(Z) < len(L): msg.append(f'有 {len(L) - len(Z)} 句没有中文翻译。')
    return True, msg

# ---- sound
def pcm(f, sr=11025):
    r = C.run([C.ffmpeg(), '-v', 'error', '-i', f, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True)
    if r.returncode or not r.stdout: raise SystemExit('ffmpeg 读不了这个音频：' + r.stderr.decode('utf-8', 'replace')[:200])
    return np.frombuffer(r.stdout, '<f4')
def onsets(x, sr=11025, hop=110):
    """how strongly the sound sets in, about 100 values a second"""
    n = 512; x = np.concatenate([np.zeros(n // 2, 'f4'), x, np.zeros(n, 'f4')]); k = (len(x) - n) // hop; w = np.hanning(n).astype('f4'); out = np.zeros(k, 'f4'); prev = None
    for a in range(0, k, 2000):
        i = np.arange(a, min(k, a + 2000))[:, None] * hop + np.arange(n); m = np.log1p(200 * np.abs(np.fft.rfft(x[i] * w, axis=1))).astype('f4'); d = np.diff(np.vstack([m[:1] if prev is None else prev, m]), axis=0); out[a:a + len(m)] = np.maximum(0, d).mean(1); prev = m[-1:]
    return out
FPR = 11025 / 110
def import_audio(f):
    """finds where the song starts in the file, writes 歌曲/成品/song.wav on the time line of the film. returns (ok, messages)"""
    ref = np.load(C.P('engine', 'data', 'onset.npy')).astype('f4'); e = onsets(pcm(f)); a = ref - ref.mean(); b = e - e.mean(); n = 1 << int(np.ceil(np.log2(len(a) + len(b)))); c = np.fft.irfft(np.fft.rfft(b, n) * np.conj(np.fft.rfft(a, n)), n); lag = int(np.argmax(c)); lag = lag - n if lag > n // 2 else lag
    i = np.arange(len(a)); j = i + lag; ok = (j >= 0) & (j < len(b)); q = float(np.corrcoef(a[ok], b[j[ok]])[0, 1]) if ok.sum() > 2000 else 0
    y = c[[(lag - 1) % n, lag % n, (lag + 1) % n]]; den = y[0] - 2 * y[1] + y[2]; off = (lag + (.5 * (y[0] - y[2]) / den if den else 0)) / FPR
    if q < .5: return False, [f'这个音频和片子的节拍对不上（相似度 {q:.2f}，应在 0.8 以上）。请确认是同一首歌的原版，不是翻唱、变速或剪短过的版本。']
    os.makedirs(DONE, exist_ok=True); flt = (f'atrim=start={off:.5f},asetpts=PTS-STARTPTS' if off > 0 else f'adelay={-off * 1000:.2f}:all=1') + f',apad,atrim=end={table()["length"]}'
    if abs(off) < .004: flt = f'apad,atrim=end={table()["length"]}'
    r = C.run([C.ffmpeg(), '-v', 'error', '-y', '-i', f, '-vn', '-af', flt, '-ac', '2', '-ar', '48000', '-c:a', 'pcm_s16le', WAV], capture_output=True)
    if r.returncode: return False, ['写入音频失败：' + r.stderr.decode('utf-8', 'replace')[:200]]
    return True, [f'音频已对齐：开头偏移 {off * 1000:+.0f} 毫秒，相似度 {q:.2f}。'] + ([] if q > .8 else ['相似度偏低，出片前请在预览里听一下前后是否对拍。'])
def scan():
    """looks into the folder 歌曲 and imports what is new. returns messages"""
    m = []; fs = [f for f in glob.glob(C.P('歌曲', '*')) if os.path.isfile(f)]; au = [f for f in fs if os.path.splitext(f)[1].lower() in ('.wav', '.flac', '.mp3', '.m4a', '.aac', '.ogg', '.opus', '.ape')]; ly = [f for f in fs if f.lower().endswith('.lrc')]
    newer = lambda a, b: not os.path.exists(b) or any(os.path.getmtime(x) > os.path.getmtime(b) for x in a)
    if au and newer(au[:1], WAV): ok, s = import_audio(au[0]); m += [os.path.basename(au[0]) + '：' + x for x in s]
    if ly and newer(ly, JA): ok, s = import_lyrics(ly); m += (['歌词已读入，46 句字数全部对上。'] if ok and not [x for x in s if '应有' in x] else ['歌词已读入，但有几句字数不对：'] if ok else []) + s
    if not au and not audio(): m.append('「歌曲」文件夹里还没有音频，预览和成片会没有声音。')
    if not ly and not has_lyrics(): m.append('「歌曲」文件夹里还没有 LRC，画面里的字先用「歌詞」占位。')
    return m
