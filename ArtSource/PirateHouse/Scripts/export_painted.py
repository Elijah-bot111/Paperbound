import bpy, sys, json, os

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

rig = bpy.data.objects.get(cfg['armature_name'])
body = bpy.data.objects.get(cfg['body_name'])
if rig is None or body is None:
    print('ERR missing objects', rig, body)
    raise SystemExit(1)

for o in bpy.context.view_layer.objects:
    try:
        o.select_set(False)
    except Exception:
        pass
body.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig

bpy.ops.export_scene.fbx(
    filepath=cfg['out_fbx'],
    use_selection=True,
    object_types={'ARMATURE', 'MESH'},
    mesh_smooth_type='FACE',
    use_mesh_modifiers=True,
    add_leaf_bones=False,
    primary_bone_axis='Y',
    secondary_bone_axis='X',
    use_armature_deform_only=True,
    bake_anim=False,
    apply_scale_options='FBX_SCALE_NONE',
    path_mode='COPY',
    embed_textures=False,
)
print('EXPORTED', cfg['out_fbx'], os.path.getsize(cfg['out_fbx']))
print('UVS', len(body.data.uv_layers), 'MATS', [m.name for m in body.data.materials])
print('DONE')
