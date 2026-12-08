import bpy, sys, bmesh, math
import numpy as np
args = sys.argv[sys.argv.index('--')+1:]
fbx = args[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
for o in bpy.context.selected_objects:
    if o.type != 'MESH': continue
    me = o.data
    print('OBJ', o.name, 'verts', len(me.vertices), 'polys', len(me.polygons), flush=True)
    print('UV_LAYERS', [u.name for u in me.uv_layers], flush=True)
    print('COLOR_ATTRS', [(c.name, c.domain, c.data_type) for c in me.color_attributes], flush=True)
    print('MATERIALS', [m.name if m else None for m in me.materials], flush=True)
    print('MAT_INDEX_SET', sorted(set(p.material_index for p in me.polygons)), flush=True)
    if me.uv_layers:
        uv = np.array([list(q.uv) for q in me.uv_layers.active.data])
        print('UV_RANGE', uv.min(0).round(3).tolist(), uv.max(0).round(3).tolist(), flush=True)
        # UV 岛数量：按共享 UV 坐标的连通性粗略统计
        key = {}
        for p in me.polygons:
            ls = list(p.loop_indices)
            k = tuple(sorted(tuple(np.round(uv[l], 4)) for l in ls))
            key.setdefault(k, 0)
            key[k] += 1
        print('UV_DISTINCT_FACE_KEYS', len(key), flush=True)
print('UV_DIAG_DONE', flush=True)
