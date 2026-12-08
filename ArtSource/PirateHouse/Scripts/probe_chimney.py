import bpy

# 找出外壳顶部的烟囱位置（UE 厘米），供炊烟摆放。
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r'D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse/House/Tripo/SM_PirateHouse.fbx')
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    print('CHIM obj %s verts=%d x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]' % (o.name, len(vs), min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    bins = {}
    for v in vs:
        if v.z > 5.5:
            k = (round(v.x * 2) / 2, round(v.y * 2) / 2)
            b = bins.setdefault(k, [v.x, v.x, v.y, v.y, v.z, v.z, 0])
            b[0] = min(b[0], v.x); b[1] = max(b[1], v.x); b[2] = min(b[2], v.y); b[3] = max(b[3], v.y)
            b[4] = min(b[4], v.z); b[5] = max(b[5], v.z); b[6] += 1
    for k, b in sorted(bins.items(), key=lambda kv: -kv[1][5])[:24]:
        print('CHIM bin UE x[%.0f,%.0f] y[%.0f,%.0f] z[%.0f,%.0f] n=%d' % (b[0] * 100, b[1] * 100, -b[3] * 100, -b[2] * 100, b[4] * 100, b[5] * 100, b[6]))
print('CHIM DONE')
