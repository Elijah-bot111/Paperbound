import bpy, sys, json, os, math

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

def v3(v):
    return [round(float(x), 5) for x in v]

res = {}
for key, blend in cfg['blends'].items():
    bpy.ops.wm.open_mainfile(filepath=blend)
    d = {}
    d['blend'] = blend
    objs = []
    for ob in bpy.data.objects:
        objs.append({'name': ob.name, 'type': ob.type,
                     'loc': v3(ob.location),
                     'mw': [round(float(x), 4) for row in ob.matrix_world for x in row]})
    d['objects'] = objs
    arm = None
    body = None
    for ob in bpy.data.objects:
        if ob.type == 'ARMATURE' and arm is None:
            arm = ob
        if ob.type == 'MESH' and body is None:
            body = ob
    d['armature'] = arm.name if arm else None
    d['body'] = body.name if body else None
    d['actions'] = [a.name for a in bpy.data.actions]
    d['arm_scale'] = v3(arm.scale) if arm else None
    d['pose_position'] = arm.data.pose_position if arm else None

    bones = {}
    for b in arm.data.bones:
        e = {'parent': b.parent.name if b.parent else None,
             'head': v3(b.head_local), 'tail': v3(b.tail_local),
             'deform': bool(b.use_deform),
             'ml': [round(float(x), 4) for row in b.matrix_local for x in row]}
        cons = []
        for ob2 in arm.pose.bones:
            if ob2.bone.name == b.name:
                for c in ob2.constraints:
                    cons.append({'type': c.type,
                                 'target': getattr(c, 'target', None).name if getattr(c, 'target', None) else None,
                                 'sub': getattr(c, 'subtarget', ''),
                                 'inf': round(float(c.influence), 3),
                                 'mute': bool(c.mute),
                                 'mix': getattr(c, 'mix_mode', ''),
                                 'target_space': getattr(c, 'target_space', ''),
                                 'owner_space': getattr(c, 'owner_space', '')})
        if cons:
            e['cons'] = cons
        bones[b.name] = e
    d['bones'] = bones

    if body:
        zs = [(body.matrix_world @ v.co).z for v in body.data.vertices]
        d['mesh_z_min'] = round(min(zs), 5)
        d['mesh_z_max'] = round(max(zs), 5)
        mods = []
        for m in body.modifiers:
            mods.append({'name': m.name, 'type': m.type,
                         'obj': getattr(m, 'object', None).name if getattr(m, 'object', None) else None})
        d['mods'] = mods
        vgs = [g.name for g in body.vertex_groups]
        d['vgroups_count'] = len(vgs)
        d['vgroups_sample'] = vgs[:10]
    res[key] = d

with open(cfg['out_json'], 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False)

for key, d in res.items():
    print('=====', key, d['blend'])
    print('OBJECTS', [(o['name'], o['type']) for o in d['objects']])
    print('ARMATURE', d['armature'], 'BODY', d['body'], 'ACTIONS', d['actions'], 'POSEPOS', d['pose_position'])
    if 'mesh_z_min' in d:
        print('MESH_Z', d['mesh_z_min'], d['mesh_z_max'], 'MODS', d['mods'], 'VGROUPS', d['vgroups_count'])
    deform = [n for n, e in d['bones'].items() if e['deform']]
    print('DEFORM_COUNT', len(deform))
    print('DEFORM', sorted(deform))
    withcon = {n: e['cons'] for n, e in d['bones'].items() if 'cons' in e}
    print('CONSTRAINT_BONES', len(withcon))
    for n in sorted(withcon):
        print('CONS', n, json.dumps(withcon[n]))
print('PROBE_DONE')
