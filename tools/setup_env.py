# -*- coding: utf-8 -*-
# 第一次使用：在包里建一个独立的 Python 环境，装三个组件，不影响电脑上别的东西
import os, sys, subprocess, venv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
E = os.path.join(ROOT, '.venv'); PY = os.path.join(E, 'Scripts', 'python.exe') if os.name == 'nt' else os.path.join(E, 'bin', 'python')
def long_ok(): return os.name != 'nt' or len(ROOT) <= 140                         # Windows cannot start programs whose path has more than 260 letters
def main():
    if not long_ok(): print(f'这个文件夹的路径太长（{len(ROOT)} 个字符），组件会装不上。\n请把整个文件夹移到短一点的位置，例如 D:\\PV模板，再重新运行。'); return 1
    print('正在准备运行环境，第一次大约需要几分钟…', flush=True)
    if not os.path.exists(PY): venv.create(E, with_pip=True, clear=True)
    pip = [PY, '-m', 'pip', 'install', '--disable-pip-version-check', '-q', '-r', os.path.join(ROOT, 'requirements.txt')]
    for name, more in (('官方源', []), ('清华镜像', ['-i', 'https://pypi.tuna.tsinghua.edu.cn/simple'])):
        print(f'从{name}下载 numpy、opencv、ffmpeg…', flush=True)
        if subprocess.call(pip + more) == 0: break
        print('没有成功，换一个源再试。', flush=True)
    else: print('下载失败。请检查网络后重新运行「1_安装.cmd」。'); return 1
    print('\n体检：', flush=True); ok = subprocess.call([PY, '-X', 'utf8', os.path.join(ROOT, 'moban.py'), 'doctor']) == 0
    if ok: open(os.path.join(E, 'ready.txt'), 'w').write('ok'); print('\n安装完成。双击「2_工作台.cmd」开始。')
    return 0 if ok else 1
if __name__ == '__main__': sys.exit(main())
