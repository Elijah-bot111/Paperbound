"""探测海盗骨骼网格在 UE 里的骨骼位置（UE 把骨名里的点换成下划线）。"""
import unreal as u

ed = u.EditorAssetLibrary
for who in ['PirateChief', 'PirateDwarf', 'PirateCloak']:
    mesh = ed.load_asset('/Game/Characters/Pirates/SK_' + who)
    if not mesh:
        u.log('PROBE_MISSING ' + who)
        continue
    actor = u.EditorLevelLibrary.spawn_actor_from_class(u.SkeletalMeshActor, u.Vector(0, 0, 0))
    comp = actor.skeletal_mesh_component
    comp.set_skeletal_mesh_asset(mesh)
    prefix = {'PirateChief': 'Chief_', 'PirateDwarf': 'Dwarf_', 'PirateCloak': 'Cloak_'}[who]
    for n in ['root_x', 'hand_l', 'hand_r', 'foot_l', 'foot_r', 'toes_01_l', 'head_x', 'neck_x',
              'arm_stretch_l', 'forearm_stretch_l', 'hand_l', 'thigh_stretch_l', 'leg_stretch_l',
              'spine_01_x', 'spine_03_x', 'shoulder_l', 'c_index1_l']:
        full = prefix + n
        try:
            p = comp.get_socket_location(full)
            t = comp.get_socket_transform(full, u.RelativeTransformSpace.RTS_COMPONENT)
            r = t.rotation.rotator()
            u.log('PROBE %s %s pos=(%.2f, %.2f, %.2f) rot=(%.1f, %.1f, %.1f)' % (who, n, p.x, p.y, p.z, r.pitch, r.yaw, r.roll))
        except Exception as e:
            u.log('PROBE_ERR %s %s %s' % (who, full, e))
    actor.destroy_actor()
u.log('PROBE_DONE')
