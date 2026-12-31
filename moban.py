# -*- coding: utf-8 -*-
"""「月が綺麗ねと言われたい！」换角色模板。用法：python moban.py <命令> [图号 ...] [--选项 值]

  工作台            打开网页工作台（平时只用这个就够）
  处理 [图号…]      把 角色/原图 里的图做成片子能用的成品
  提示词            写出每张图的提示词：角色/提示词/图号.txt
  画图 [图号…]      用本机的 Codex CLI 自动画图（--同时 4）；不写图号就画还没有的
  歌曲              读入「歌曲」文件夹里的音频和 LRC
  总览              整支片的缩略图：检查/总览.jpg
  出片              渲染整支片（--宽 1920；--段 3,4 只做某几段；--无人物 1）
  检查 [视频]       露边检查；给出视频时再查帧数、闪烁和声音
  封面              生成封面图
  简介              生成发布用的简介.txt
  体检              看看电脑上缺什么
  打包              做一个可以分享的压缩包（不含歌曲、歌词和你的角色）
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
NAMES = {'工作台': 'bench', '处理': 'process', '提示词': 'prompts', '画图': 'draw', '歌曲': 'song', '总览': 'overview', '出片': 'render', '检查': 'check', '封面': 'cover', '简介': 'intro', '体检': 'doctor', '打包': 'pack'}
OPTS = {'宽': 'w', '段': 'parts', '同时': 'jobs', '无人物': 'empty', '名字': 'name', '端口': 'port', '不打开': 'quiet', '强制': 'force'}

def main(a):
    cmd = NAMES.get(a[0], a[0]) if a else 'help'; rest, o = [], {}; i = 1
    while i < len(a):
        if a[i].startswith('--'): k = a[i][2:]; o[OPTS.get(k, k)] = a[i + 1] if i + 1 < len(a) else '1'; i += 2
        else: rest.append(a[i]); i += 1
    if o.get('empty', '0') not in ('0', '否'): os.environ['MOBAN_EMPTY'] = '1'
    if cmd not in NAMES.values(): print(__doc__); return 0 if cmd in ('help', '-h', '--help') else 2
    if cmd == 'doctor': import doctor; return 0 if doctor.run() else 1
    import common as C
    from pictures import ALL
    ids = [k.upper() for k in rest if k.upper() in ALL + ['COVER']]; wrong = [k for k in rest if k.upper() not in ALL + ['COVER'] and cmd in ('process', 'draw')]
    if wrong: print('没有这个图号：' + '、'.join(wrong)); return 2
    if cmd == 'bench': import bench; return bench.run(int(o.get('port', 0)), o.get('quiet') is None)
    if cmd == 'process':
        import pic; r = pic.process(only=ids or None, force='force' in o); bad = [k for k, n in r.items() if any('出错' in x for x in n)]
        if bad: print('这些图没有处理成功，片子里先用素体代替：' + '、'.join(bad))
        return 1 if bad else 0
    if cmd == 'prompts':
        import draw; d = os.path.join(C.ROLE, '提示词'); os.makedirs(d, exist_ok=True)
        for k in ALL + ['COVER']: open(os.path.join(d, k + '.txt'), 'w', encoding='utf-8', newline='\n').write(draw.brief(k))
        print(f'写好 {len(ALL) + 1} 份提示词：{os.path.relpath(d, C.ROOT)}'); return 0
    if cmd == 'draw':
        import draw, pic; have = pic.raws(C.ROLE); ids = ids or [k for k in ALL if k not in have]
        if not ids: print('46 张图都已经有了。要重画请写明图号。'); return 0
        print(f'用 Codex 画 {len(ids)} 张，会占用你自己的 Codex 额度…', flush=True); bad = draw.many(ids, int(o.get('jobs', 4)), lambda s: print(s, flush=True)); ok = [k for k in ids if k not in bad and k != 'COVER']
        if ok: pic.process(only=ok, say=lambda s: print(s, flush=True))
        return 1 if bad else 0
    if cmd == 'song': import song; m = song.scan(); print('\n'.join(m) if m else '歌曲和歌词都是最新的。'); return 0
    if cmd == 'overview':
        import film; T = [.8, 2.7, 4.4, 9.2, 12, 14.4, 17, 20, 22.6, 24.4, 26, 28.2, 29.7, 30.5, 33, 36, 38.8, 39.6, 40.5, 42.2, 44, 47.4, 50.5, 52.5, 55.6, 60, 62, 64.6, 67.5, 70, 74, 76, 78.6, 83, 86, 88, 92.5, 96, 97.6, 101, 102.4, 105.4, 107.8, 110, 112.5, 116, 119, 122, 123.8, 124.8, 126, 129, 131, 134, 137.5, 141, 144.2, 146, 148.5, 150.4]
        film.sheet([{'ts': T, 'cols': 6, 'cw': 480, 'out': '检查/总览.jpg'}]); print('写好 检查/总览.jpg'); return 0
    if cmd == 'render':
        import film, song; [print(m, flush=True) for m in song.scan()]; p = [int(x) for x in o['parts'].replace('，', ',').split(',')] if 'parts' in o else None; f = film.film(int(o.get('w', 1920)), p, o.get('name'), lambda s: print(s, flush=True))
        if f: import check; print('检查成片…', flush=True); return 0 if check.movie(f, lambda s: print('  ' + s, flush=True)) else 1
        return 0
    if cmd == 'check':
        import check
        if rest and os.path.exists(rest[0]): return 0 if check.movie(rest[0]) else 1
        r = check.edges(); [print(f'  {check.mmss(e["a"])}–{check.mmss(e["b"])}  {e["id"]} 的{check.SIDE[e["s"]]}被画布切断，露出一条约 {e["len"]} 像素长的直边') for e in r]; print('没有露边。' if not r else '这些地方请在预览里看一眼：如果看得出一条直边，就把那张图的这一侧画满到画布边缘，或者让头发、衣服不要碰到这一侧。'); return 0
    if cmd == 'cover': import cover; return cover.run(lambda s: print(s, flush=True))
    if cmd == 'intro': import intro; return intro.run()
    if cmd == 'pack': import pack; return pack.run()

if __name__ == '__main__':
    try: sys.exit(main(sys.argv[1:]) or 0)
    except KeyboardInterrupt: print('已停止。'); sys.exit(1)
    except Exception as e:
        import traceback, time; d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '检查'); os.makedirs(d, exist_ok=True); f = os.path.join(d, '出错记录.txt'); open(f, 'a', encoding='utf-8').write(time.strftime('%Y-%m-%d %H:%M:%S  ') + ' '.join(sys.argv[1:]) + '\n' + traceback.format_exc() + '\n'); print('出错了：' + (str(e).strip().split('\n')[0] or type(e).__name__) + '\n详细记录在 检查/出错记录.txt，求助时把它发过去。'); sys.exit(1)
