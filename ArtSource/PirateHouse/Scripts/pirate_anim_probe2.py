import bpy, sys, json, os

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

def drv_map(obj):
    ad = getattr(obj, 'animation_data', None)
    if not ad or not len(ad.drivers):
        return {}
    return {f.data_path: f.driver.expression for f in ad.drivers}

out = {}
for key, blend in cfg['blends'].items():
    bpy.ops.wm.open_mainfile(filepath=blend)
    d = {}
    body = bpy.data.objects.get(cfg['bodies'][key])
    arm = bpy.data.objects.get(cfg['arms'][key])
    d['body'] = body.name
    d['arm'] = arm.name
    d['body_parent'] = body.parent.name if body.parent else None
    d['body_mw'] = [round(float(x), 4) for row in body.matrix_world for x in row]
    d['arm_mw'] = [round(float(x), 4) for row in arm.matrix_world for x in row]
    d['arm_loc'] = [round(float(x), 4) for x in arm.location]
    d['arm_scale'] = [round(float(x), 4) for x in arm.scale]
    d['mods'] = [{'type': m.type, 'obj': (getattr(m, 'object', None).name if getattr(m, 'object', None) else None),
                  'name': m.name} for m in body.modifiers]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    mw = body.matrix_world
    zs = [(mw @ v.co).z for v in me.vertices]
    xs = [(mw @ v.co).x for v in me.vertices]
    ys = [(mw @ v.co).y for v in me.vertices]
    d['eval_z_min'] = round(min(zs), 5); d['eval_z_max'] = round(max(zs), 5)
    d['eval_x_min'] = round(min(xs), 5); d['eval_x_max'] = round(max(xs), 5)
    d['eval_y_min'] = round(min(ys), 5); d['eval_y_max'] = round(max(ys), 5)
    ev.to_mesh_clear()
    d['vgroups'] = [g.name for g in body.vertex_groups]

    tree = {}
    for b in arm.data.bones:
        tree[b.name] = b.parent.name if b.parent else None
    d['tree'] = tree

    cons = {}
    for pb in arm.pose.bones:
        cl = []
        for c in pb.constraints:
            cl.append({'type': c.type, 'sub': getattr(c, 'subtarget', ''),
                       'inf': round(float(c.influence), 3), 'mute': bool(c.mute),
                       'mix': getattr(c, 'mix_mode', ''),
                       'ts': getattr(c, 'target_space', ''), 'os': getattr(c, 'owner_space', '')})
        if cl:
            cons[pb.name] = cl
    d['cons'] = cons

    d['arm_drivers'] = drv_map(arm)
    d['action_drivers'] = drv_map(bpy.data.actions) if False else {}
    pdrv = {}
    props = {}
    for pb in arm.pose.bones:
        if len(pb.keys()):
            props[pb.name] = {k: pb[k] for k in pb.keys() if k != '_RNA_UI'}
    d['pose_props'] = props
    out[key] = d

fbxinfo = {}
for key, fbx in cfg['fbx'].items():
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
    arm = None
    for ob in bpy.data.objects:
        if ob.type == 'ARMATURE':
            arm = ob
            break
    fbxinfo[key] = {
        'arm': arm.name if arm else None,
        'bones': [b.name for b in arm.data.bones] if arm else [],
        'n_bones': len(arm.data.bones) if arm else 0,
        'tree': {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones} if arm else {},
    }
out['_fbx'] = fbxinfo

with open(cfg['out_json'], 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False)

for key in out:
    if key == '_fbx':
        continue
    d = out[key]
    print('=====', key)
    print('BODY', d['body'], 'parent', d['body_parent'], 'MODS', d['mods'])
    print('Z', d['eval_z_min'], d['eval_z_max'], 'X', d['eval_x_min'], d['eval_x_max'], 'Y', d['eval_y_min'], d['eval_y_max'])
    print('ARM_LOC', d['arm_loc'], 'ARM_SCALE', d['arm_scale'])
    print('ARM_MW', d['arm_mw'])
    print('VGROUPS', len(d['vgroups']))
    print('ARM_DRIVERS', json.dumps(d['arm_drivers'])[:4000])
    print('POSE_PROPS', json.dumps(d['pose_props'])[:4000])
for key, d in out['_fbx'].items():
    print('FBXBONES', key, d['n_bones'])
    print('FBXBONE_LIST', key, ','.join(d['bones']))
print('PROBE2_DONE')
