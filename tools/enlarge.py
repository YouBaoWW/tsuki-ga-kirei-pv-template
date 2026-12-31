# -*- coding: utf-8 -*-
# 把线稿图放大到两倍，线条保持干净。权重是用本项目自己的图训练的小网络（约 6 万个参数），只用 numpy 计算。
import functools, numpy as np, cv2
import common as C

@functools.lru_cache(1)
def net():
    z = np.load(C.P('engine', 'data', 'line2x.npz')); n = len(z.files) // 2
    return [([z[f'w{i}'][:, :, k // 3, k % 3].T.astype('f4').copy() for k in range(9)], z[f'b{i}'].astype('f4')) for i in range(n)]      # nine matrices (in, out), one per neighbour
def conv(x, L, W):
    """x: pixels of a tile in one run, W: its width. a neighbour is the same run shifted, so nothing has to be copied. the outermost ring of the tile becomes wrong with every layer"""
    w, b = L; n = len(x) - 2 * W - 2; y = np.zeros((len(x), len(b)), 'f4'); v = y[W + 1:W + 1 + n]; t = np.empty((n, len(b)), 'f4')
    for k in range(9): a = (k // 3) * W + k % 3; np.dot(x[a:a + n], w[k], out=t); v += t
    v += b; return y
def twice(im):
    """uint8 picture (h, w, 3) -> float32 0..255 (2h, 2w, 3)"""
    x = im.astype('f4') / 255; H, W = x.shape[:2]; out = cv2.resize(x, (W * 2, H * 2), interpolation=cv2.INTER_LINEAR); T, P = 128, 9; L = net(); X = np.pad(x, ((P, P + T), (P, P + T), (0, 0)), 'edge')
    for y in range(0, H, T):
        for z in range(0, W, T):
            v = X[y:y + T + 2 * P, z:z + T + 2 * P]
            if np.ptp(v.reshape(-1, 3), 0).max() < .012: continue                      # an even colour needs no work
            h, w, S = min(T, H - y), min(T, W - z), T + 2 * P; v = (v - .5).reshape(-1, 3)
            for l in L[:-1]: v = conv(v, l, S); np.maximum(v, v * .1, out=v)
            v = conv(v, L[-1], S).reshape(S, S, 3, 2, 2)[P:P + h, P:P + w]; out[y * 2:(y + h) * 2, z * 2:(z + w) * 2] += v.transpose(0, 3, 1, 4, 2).reshape(h * 2, w * 2, 3)
    return np.clip(out * 255, 0, 255)
