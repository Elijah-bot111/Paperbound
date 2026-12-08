from pathlib import Path
import sys
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from den_paths import front, window, path_distance

# 强盗屋院子里的泥土地面：作为延迟贴花投到岛上的草甸上。
# 门前土坪接东西向主路，沿屋北另有一条小径走到后窗木台。
OUT = r'D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse/Den'
X0, X1, Y0, Y1 = -480., 1120., -520., 640.
W, H = 2048, 1536
rng = np.random.default_rng(7)

# 泥土的颜色取自旧的 T_DenGround：只统计泥土部分（红明显大于绿）
src = bpy.data.images.load(OUT + '/T_DenGround.png')
src.scale(512, 512)
px = np.empty(512 * 512 * 4, np.float32); src.pixels.foreach_get(px); px = px.reshape(512, 512, 4)
r, g, b = px[..., 0], px[..., 1], px[..., 2]
mask = (r - g) > .04
dirt = px[mask][:, :3].mean(axis=0) if mask.any() else np.array([.46, .36, .26], np.float32)
print('ROAD dirt=%.3f %.3f %.3f ratio=%.3f' % (dirt[0], dirt[1], dirt[2], mask.mean()))

def value_noise(w, h, cells):
    grid = rng.random((cells + 2, cells + 2)).astype(np.float32)
    ys = np.linspace(0., cells, h, endpoint=False); xs = np.linspace(0., cells, w, endpoint=False)
    y0 = ys.astype(int); x0 = xs.astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = grid[y0][:, x0]; bb = grid[y0][:, x0 + 1]; c = grid[y0 + 1][:, x0]; d = grid[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + bb * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm(base, octaves):
    out = np.zeros((H, W), np.float32); amp = 1.; tot = 0.
    for o in range(octaves):
        out += amp * value_noise(W, H, base * 2 ** o); tot += amp; amp *= .5
    return out / tot

xs = X0 + (np.arange(W) + .5) / W * (X1 - X0)
ys = Y0 + (np.arange(H) + .5) / H * (Y1 - Y0)
X, Y = np.meshgrid(xs, ys)

def box_sd(x0, y0, x1, y1):
    return np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0.), np.maximum(np.maximum(y0 - Y, Y - y1), 0.))
def ellipse_sd(cx, cy, rx, ry):
    return np.maximum(0., (np.hypot((X - cx) / rx, (Y - cy) / ry) - 1.) * min(rx, ry))
# 去北坡的原铺石路依旧透出，两条泥路在石头外沿分开。
stone = [(1182,-20,44), (1070,6,38), (955,66,33), (844,141,30),
         (790,214,29), (520,260,34), (300,420,35), (60,750,34)]
d = np.minimum.reduce([box_sd(-158., -340., 250., 334.), box_sd(248., -185., 430., 178.),
                       ellipse_sd(501., 3., 93., 87.),
                       np.maximum(0.,path_distance(X,Y,front)), np.maximum(0.,path_distance(X,Y,window))])
n1 = fbm(6, 5); n2 = fbm(24, 4)
edge = 21. + (n1 - .5) * 25. + (n2 - .5) * 13.
alpha = np.clip(1. - d / edge, 0., 1.)
alpha = alpha * alpha * (3 - 2 * alpha)
stone_edge = np.clip((path_distance(X,Y,stone) + 7.) / 24., 0., 1.)
alpha = np.clip(alpha * (.73 + .31 * n2) * stone_edge, 0., .96)

tone = .84 + .40 * n2 + .20 * (n1 - .5)
rgb = dirt[None, None, :] * tone[..., None]
peb = rng.random((H, W)) > .9985
peb = np.maximum.reduce([np.roll(peb, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
rgb[peb] *= 1.32
rgb = np.clip(rgb, 0., 1.)

# 行 0 写到图像底部，保存后顶行对应 Y0：材质里 V=(Y-Y0)/(Y1-Y0) 正好对上。
out = np.concatenate([rgb, alpha[..., None]], axis=2).astype(np.float32)[::-1]
img = bpy.data.images.new('T_DenRoad', W, H, alpha=True)
img.colorspace_settings.name = 'sRGB'
img.pixels.foreach_set(np.ascontiguousarray(out).ravel())
img.filepath_raw = OUT + '/T_DenRoad.png'; img.file_format = 'PNG'; img.save()
print('ROAD_DONE %dx%d alpha_mean=%.3f' % (W, H, float(alpha.mean())))
