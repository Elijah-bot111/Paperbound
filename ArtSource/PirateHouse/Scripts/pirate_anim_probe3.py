import bpy, sys, json, os

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

blend = cfg['blend']
arm_name = cfg['arm']
body_name = cfg['body']
bpy.ops.wm.open_mainfile(filepath=blend)
arm = bpy.data.objects[arm_name]
body = bpy.data.objects[body_name]

print('=== DRIVERS (armature object) ===')
ad = arm.animation_data
drv = []
if ad:
    for f in ad.drivers:
        vs = []
        for v in f.driver.variables:
            tgt = v.targets[0] if len(v.targets) else None
            vs.append({
                'name': v.name, 'type': v.type,
                'id': tgt.id.name if (tgt and tgt.id) else None,
                'id_type': tgt.id_type if tgt else None,
                'path': tgt.data_path if tgt else None,
                'bone': tgt.bone_target if tgt else None,
                'space': (tgt.transform_space if tgt else None),
                'transform': (tgt.transform_type if tgt else None),
            })
        drv.append({'path': f.data_path, 'expr': f.driver.expression, 'type': f.driver.type, 'vars': vs})
print('DRV_COUNT', len(drv))
seen = set()
for d in drv:
    if 'rotFK' in d['path'] or 'IK' in d['path'] or 'ik_fk' in d['path'].lower() or 'switch' in d['path'].lower():
        print('DRV', d['path'], '|', d['expr'], '|', json.dumps(d['vars']))

print('=== DRIVERS (action) ===')
for act in bpy.data.actions:
    aad = act.animation_data if hasattr(act, 'animation_data') else None
    if aad and len(aad.drivers):
        for f in aad.drivers:
            print('ACT_DRV', act.name, f.data_path, f.driver.expression)

print('=== REST ROTATIONS ===')
def rot3(bname):
    b = arm.data.bones.get(bname)
    if not b:
        return None
    m = b.matrix_local
    return [[round(m[r][c], 3) for c in range(3)] for r in range(3)]

names = cfg['rest_bones']
for n in names:
    r = rot3(n)
    print('REST', n, json.dumps(r) if r else 'MISSING')

print('=== VERTEX GROUP WEIGHTS (total) ===')
tot = {}
for v in body.data.vertices:
    for g in v.groups:
        tot[g.name] = tot.get(g.name, 0.0) + g.weight
for k in sorted(tot, key=lambda x: -tot[x]):
    print('VG', k, round(tot[k], 1))

print('=== FBX BONE LIST ===')
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.import_scene.fbx(filepath=cfg['fbx'])
a2 = None
for ob in bpy.data.objects:
    if ob.type == 'ARMATURE':
        a2 = ob
print('FBX_BONES', len(a2.data.bones))
print('FBX_LIST', ','.join(b.name for b in a2.data.bones))
print('PROBE3_DONE')
