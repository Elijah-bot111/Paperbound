import bpy, sys, os, math, json
import numpy as np

print("DEN_PROBE_START")
print("VERSION", bpy.app.version_string)
print("HAS_IMPORT_FBX", hasattr(bpy.ops.import_scene, 'fbx'))
print("HAS_EXPORT_FBX", hasattr(bpy.ops.export_scene, 'fbx'))
print("HAS_SMART_PROJECT", hasattr(bpy.ops.uv, 'smart_project'))
print("HAS_SBA", hasattr(bpy.ops.object, 'shade_smooth_by_angle'))
try:
    print("ENGINES", [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items])
except Exception as e:
    print("ENGINE_ENUM_ERR", repr(e))
print("PY", sys.version)

BASE = r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse\House\Tripo'
for fn in ['SM_PirateHouse.fbx','SM_PirateDoorL.fbx','SM_PirateDoorR.fbx']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.import_scene.fbx(filepath=os.path.join(BASE, fn))
    except Exception as e:
        print('IMPORT_FAIL', fn, repr(e))
        continue
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        mw = np.array(ob.matrix_world)
        n = len(ob.data.vertices)
        co = np.empty(n * 3, dtype=np.float32)
        ob.data.vertices.foreach_get('co', co)
        co = co.reshape(n, 3)
        wc = co @ mw[:3, :3].T + mw[:3, 3]
        print('OBJ %s %s verts=%d polys=%d loc=%s rot=%s scale=%s' % (
            fn, ob.name, n, len(ob.data.polygons),
            tuple(round(v, 4) for v in ob.location),
            tuple(round(v, 4) for v in ob.rotation_euler),
            tuple(round(v, 4) for v in ob.scale)))
        print('   WB min=%s max=%s' % ([round(float(v), 4) for v in wc.min(0)],
                                       [round(float(v), 4) for v in wc.max(0)]))
        if 'Door' in fn:
            ys = wc[:, 1]; zs = wc[:, 2]
            print('   DOOR y[%.3f,%.3f] z[%.3f,%.3f] x[%.3f,%.3f]' % (
                ys.min(), ys.max(), zs.min(), zs.max(), wc[:, 0].min(), wc[:, 0].max()))
            for zi in np.arange(zs.min(), zs.max() + 1e-6, 0.08):
                m = np.abs(zs - zi) < 0.05
                if m.sum():
                    print('   Z=%.2f ymin=%.3f ymax=%.3f n=%d' % (zi, ys[m].min(), ys[m].max(), int(m.sum())))
print("DEN_PROBE_END")
