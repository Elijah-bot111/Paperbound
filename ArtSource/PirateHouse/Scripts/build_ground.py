"""强盗屋页的地面贴图。

近处一张（4096x3072，覆盖 x∈[-800,2400]、y∈[-1200,1200]）烘出土路与屋基；
远处一张（1024x1024）只放可平铺的草皮。两张的草皮层来自同一张源图、同一世界尺度
（400 cm 一块）和同一相位，所以两块坡地网格的接缝处颜色一致。
范围与 DenLayout.h、DenStage.cpp 里的坡地网格一致。
"""
import bpy, os
import numpy as np

ROOT = 'D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource'
SRC = ROOT + '/Foliage/MeadowGrass.png'
OUT = ROOT + '/PirateHouse/Den'

X0, X1, Y0, Y1 = -800., 2400., -1200., 1200.
TW, TH = 4096, 3072
TILE_CM = 400.
TILE = int(round(TILE_CM / ((X1 - X0) / TW)))      # 一块草皮在近处贴图里的像素数（512）
YARD_X0, YARD_X1, YARD_HALF = -215., 475., 440.
STEP_X = 460.
FENCE_X = 1526.
DOOR_Y = 3.3


def load_rgb(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(h, w, 4)[:, :, :3].copy()


def area_resize(a, out_h, out_w):
    """精确的面积平均缩放：目标像素取它覆盖到的源像素的加权平均。"""
    def along(a, out_n, axis):
        n = a.shape[axis]
        b = np.arange(out_n + 1) * (n / out_n)
        lo = np.minimum(np.floor(b).astype(np.int64), n)
        fr = (b - lo).astype(np.float32)
        zero = np.zeros_like(np.take(a, [0], axis=axis))
        cs = np.cumsum(np.concatenate([zero, a], axis=axis), axis=axis)
        shape = [1] * a.ndim
        shape[axis] = out_n
        full = np.take(cs, lo[1:], axis=axis) - np.take(cs, lo[:-1], axis=axis)
        head = np.take(a, np.minimum(lo[1:], n - 1), axis=axis) * fr[1:].reshape(shape)
        tail = np.take(a, np.minimum(lo[:-1], n - 1), axis=axis) * fr[:-1].reshape(shape)
        return (full + head - tail) * (out_n / n)
    return along(along(a, out_w, 1), out_h, 0)


rng = np.random.default_rng(20261207)


def value_noise(cells_y, cells_x):
    g = rng.random((cells_y + 2, cells_x + 2)).astype(np.float32)
    ys = (np.arange(TH) + .5) / TH * cells_y
    xs = (np.arange(TW) + .5) / TW * cells_x
    y0 = np.floor(ys).astype(np.int64)
    x0 = np.floor(xs).astype(np.int64)
    fy = (ys - y0).astype(np.float32)
    fx = (xs - x0).astype(np.float32)
    fy = fy * fy * (3 - 2 * fy)
    fx = fx * fx * (3 - 2 * fx)
    a = g[np.ix_(y0, x0)]
    b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]
    d = g[np.ix_(y0 + 1, x0 + 1)]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def fbm(base_cm, octaves):
    out = np.zeros((TH, TW), dtype=np.float32)
    amp, total, cm = 1., 0., base_cm
    for _ in range(octaves):
        out += amp * value_noise(int(round((Y1 - Y0) / cm)), int(round((X1 - X0) / cm)))
        total += amp
        amp *= .5
        cm *= .5
    return out / total


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0., 1.)
    return t * t * (3 - 2 * t)


def save_rgb(arr, path):
    h, w, _ = arr.shape
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(arr, 0., 1.)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    print('GROUND_SAVED', path, w, h)


grass = load_rgb(SRC)
print('GROUND_SRC', grass.shape)
tile = area_resize(grass, TILE, TILE)
shift = int(round((-X0 / TILE_CM) * TILE))
# 行方向翻转：UE 的 V=0 是贴图顶行，Blender 的像素行自下而上。
near_grass = np.roll(np.tile(tile[::-1], (TH // TILE, TW // TILE, 1)), shift, axis=1)

xs = (X0 + (np.arange(TW) + .5) * ((X1 - X0) / TW)).astype(np.float32)
ys = (Y0 + (np.arange(TH) + .5) * ((Y1 - Y0) / TH)).astype(np.float32)
X = np.broadcast_to(xs[None, :], (TH, TW))
Y = np.broadcast_to(ys[:, None], (TH, TW))
n_big = fbm(160., 3)
n_mid = fbm(40., 3)
n_fine = fbm(8., 2)

# 土路：从台阶脚出发，略微蜿蜒，在路口横栏前淡回草地。
meander = 16. * np.sin((X - 520.) / 170.) * sstep(520., 760., X)
yc = DOOR_Y + meander
hw = 64. + .022 * np.clip(X - STEP_X, 0., None)
d = np.abs(Y - yc) / hw + (n_big - .5) * .55 + (n_mid - .5) * .22
path = sstep(1.16, .80, d) * sstep(440., 482., X) * (1. - sstep(FENCE_X - 130., FENCE_X + 30., X))

# 屋基：房屋与门廊周围被踩实的泥地，边缘随噪声起伏。
# 圆角矩形的有向距离，四角收圆，避免屋基看上去是一块方补丁。
R = 230.
qx = np.abs(X - (YARD_X0 + YARD_X1) / 2.) - (YARD_X1 - YARD_X0) / 2. + R
qy = np.abs(Y) - YARD_HALF + R
sd = np.hypot(np.maximum(qx, 0.), np.maximum(qy, 0.)) + np.minimum(np.maximum(qx, qy), 0.) - R
yard = sstep(75., -45., sd + (n_big - .5) * 120. + (n_mid - .5) * 40.)
dirt = np.maximum(path, yard)

base = np.array([.56, .43, .31], dtype=np.float32)
dark = np.array([.40, .29, .20], dtype=np.float32)
light = np.array([.69, .58, .45], dtype=np.float32)
tone = np.clip((n_mid - .5) * 2.2 + .5, 0., 1.)[..., None]
col = dark + (base - dark) * tone
col = col + (light - col) * (np.clip((n_fine - .5) * 3. + .5, 0., 1.)[..., None] * .35)
rut = np.exp(-(((np.abs(Y - yc) - 27.) / 9.) ** 2)) * path
col *= (1. - .17 * rut)[..., None]
peb = sstep(.80, .87, value_noise(400, 533)) * dirt
col = col + (np.array([.72, .67, .60], dtype=np.float32) - col) * (peb * .55)[..., None]

edge = np.clip(dirt * (1. - dirt) * 4., 0., 1.)
out = near_grass * (1. - dirt[..., None]) + col * dirt[..., None]
out *= (1. - .10 * edge)[..., None]
save_rgb(out, OUT + '/T_DenGround.png')
save_rgb(area_resize(grass, 1024, 1024), OUT + '/T_DenGrass.png')
print('GROUND_DONE')
