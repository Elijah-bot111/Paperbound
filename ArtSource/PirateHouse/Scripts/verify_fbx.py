import bpy, sys, json, os

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=cfg['fbx'])
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print('ARMATURES', [(o.name, len(o.data.bones)) for o in arms])
print('MESHES', [(o.name, len(o.data.vertices), len(o.data.polygons)) for o in meshes])
for m in meshes:
    print('MESH_DETAIL', m.name, 'uv', len(m.data.uv_layers), 'groups', len(m.vertex_groups),
          'mats', [mm.name for mm in m.data.materials],
          'arm', m.find_armature().name if m.find_armature() else None)
    for mod in m.modifiers:
        print('MOD', mod.type, getattr(mod, 'object', None))
    if m.vertex_groups:
        unw = 0
        for v in m.data.vertices:
            if not v.groups:
                unw += 1
        print('UNWEIGHTED', unw, 'of', len(m.data.vertices))
        tot = {}
        for v in m.data.vertices:
            for ge in v.groups:
                n = m.vertex_groups[ge.group].name
                tot[n] = tot.get(n, 0.0) + ge.weight
        top = sorted(tot.items(), key=lambda kv: -kv[1])[:8]
        print('TOP_GROUPS', [(k, round(v, 1)) for k, v in top])
        print('GROUP_TOTAL', round(sum(tot.values()), 1))
if arms:
    a = arms[0]
    print('ROOT_BONES', [b.name for b in a.data.bones if b.parent is None])
    zs = [ (a.matrix_world @ b.head_local).z for b in a.data.bones ]
    print('BONE_Z_RANGE', round(min(zs), 3), round(max(zs), 3))
print('DONE')
