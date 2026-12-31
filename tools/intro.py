# -*- coding: utf-8 -*-
# 发布用的简介：从 角色.json 和歌曲信息填好，缺的地方用【】标出来
import os
import common as C, song
def run():
    r, s = C.role(), song.info(); name = r.get('片尾名字') or r.get('名字') or '【角色名】'; src = r.get('作者或出处') or '【发布前请补上角色的作者或出处】'; title = s['title']; artist = ' '.join(s['artist'].split())
    t = f'''【二创PV】{title}　{name}

{s['zh']}

角色：{name}
角色作者 / 出处：{src}
原曲：「{title}」 {artist}
画面：用「月が綺麗ねと言われたい！换角色模板」制作（模板作者 YouBaoWW）
立绘：{r.get('立绘说明') or '【自己画的 / AI 生成 / 谁画的，写清楚】'}

本视频为非营利的同人二次创作。音乐、角色的一切权利归原作者所有。
如有不妥请联系我，会马上处理。
'''
    f = os.path.join(C.OUT, '简介.txt'); os.makedirs(C.OUT, exist_ok=True); open(f, 'w', encoding='utf-8', newline='\n').write(t); print('写好 成片/简介.txt' + ('。里面【】标出的地方，发布前要补上。' if '【发布' in t or '【自己' in t or '【角色' in t else '')); return 0
