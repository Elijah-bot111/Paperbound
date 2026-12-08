"""探测海盗骨骼网格在 UE 里的骨骼位置与朝向。"""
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
    for n in ['root.x', 'hand.l', 'hand.r', 'foot.l', 'foot.r', 'toes_01.l', 'head.x',
              'arm_stretch.l', 'forearm_stretch.l', 'thigh_stretch.l', 'leg_stretch.l', 'spine_03.x']:
        full = prefix + n
        try:
            p = comp.get_socket_location(full)
            u.log('PROBE %s %s (%.2f, %.2f, %.2f)' % (who, n, p.x, p.y, p.z))
        except Exception as e:
            u.log('PROBE_ERR %s %s %s' % (who, full, e))
    try:
        names = [str(s) for s in comp.get_all_socket_names()]
        u.log('PROBE_BONES %s count=%d %s' % (who, len(names), names))
    except Exception as e:
        u.log('PROBE_BONES_ERR %s %s' % (who, e))
    actor.destroy_actor()
u.log('PROBE_DONE')
