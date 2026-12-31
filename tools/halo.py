# -*- coding: utf-8 -*-
# 头顶的光环：默认是一个微微透视的圆环；角色文件夹里放一张 光环.png（透明底，形状不透明）就用那个形状
import os, numpy as np, cv2
import common as C
W, H, SPAN = 2176, 1664, 1319
def field(a):
    """shape (0..1, W x H) -> distance picture the film reads: red = fine, green = coarse for the glow"""
    m = (a > .5).astype('u1'); d = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5); u = lambda s: np.clip(128 + d / s, 0, 255).round().astype('u1'); return np.dstack([np.zeros_like(m), u(2.6), u(.9)])          # bgr
def ring():
    yy, xx = np.mgrid[:H, :W].astype('f4'); x, y = xx - W / 2, yy - H / 2; f = lambda a, b, dy: (x / a) ** 2 + ((y - dy) / b) ** 2; return ((f(659.5, 212, 0) < 1) & (f(548, 124, -9) > 1)).astype('f4')
def own(path):
    a = C.rd(path); a = a[..., 3] if a.ndim == 3 and a.shape[2] == 4 and a[..., 3].min() < 250 else 255 - cv2.cvtColor(a[..., :3], cv2.COLOR_BGR2GRAY); y, x = np.where(a > 127); a = a[y.min():y.max() + 1, x.min():x.max() + 1]; s = min(SPAN / a.shape[1], (H - 120) / a.shape[0]); a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA); o = np.zeros((H, W), 'f4'); y0, x0 = (H - a.shape[0]) // 2, (W - a.shape[1]) // 2; o[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = a / 255.; return o
def update():
    """makes the shape of the character's own halo when the picture is new"""
    src, dst = os.path.join(C.ROLE, '光环.png'), os.path.join(C.ROLE, '成品', 'hi', 'HALO.png')
    if not os.path.exists(src):
        if os.path.exists(dst): os.remove(dst)
        return False
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst): C.wr(dst, field(own(src))); return True
    return False
