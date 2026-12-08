"""资产清单：角色尺寸、岛上可复用的户外资产、关卡演员摆放。输出统一带 INV 前缀。"""
import unreal as u

ed = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary


def log(msg):
    u.log('INV ' + msg)


def box_text(b):
    return 'min=(%.0f,%.0f,%.0f) max=(%.0f,%.0f,%.0f)' % (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)


# 1) 骨骼网格尺寸
for path in ['/Game/Characters/Ahe/SK_TripoAhe', '/Game/Characters/Pirates/SK_PirateChief',
             '/Game/Characters/Pirates/SK_PirateDwarf', '/Game/Characters/Pirates/SK_PirateCloak',
             '/Game/Mill/Animals/OldDonkey/SK_OldDonkey', '/Game/Mill/Animals/LaneHound/SK_LaneHound',
             '/Game/Mill/Animals/LaneRooster/SK_LaneRooster', '/Game/Mill/Animals/Cat/SK_Cat']:
    asset = ed.load_asset(path)
    if not asset:
        log('SK MISSING ' + path)
        continue
    b = asset.get_bounds()
    log('SK %s origin=(%.0f,%.0f,%.0f) extent=(%.0f,%.0f,%.0f)' % (path, b.origin.x, b.origin.y, b.origin.z,
                                                                   b.box_extent.x, b.box_extent.y, b.box_extent.z))

# 2) 可复用静态网格尺寸
for folder in ['/Game/Mill/Tripo', '/Game/Mill/Scenery', '/Game/Mill/Meshes', '/Game/PirateHouse']:
    for asset_path in ed.list_assets(folder, recursive=False):
        asset = ed.load_asset(asset_path.split('.')[0])
        if isinstance(asset, u.StaticMesh):
            log('SM %s tris=%d %s' % (asset_path.split('.')[0], asset.get_num_triangles(0), box_text(asset.get_bounding_box())))

# 3) 关卡演员摆放
sub = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
if sub.load_level('/Game/Mill/BremenMill'):
    for a in actors.get_all_level_actors():
        loc = a.get_actor_location()
        rot = a.get_actor_rotation()
        sc = a.get_actor_scale3d()
        tags = ','.join(str(t) for t in a.tags)
        mesh = ''
        comp = a.get_component_by_class(u.StaticMeshComponent)
        if comp and comp.static_mesh:
            mesh = comp.static_mesh.get_path_name().split('.')[0]
        log('ACTOR %s cls=%s loc=(%.0f,%.0f,%.0f) yaw=%.0f scale=(%.2f,%.2f,%.2f) tags=[%s] mesh=%s' % (
            a.get_actor_label(), a.get_class().get_name(), loc.x, loc.y, loc.z, rot.yaw, sc.x, sc.y, sc.z, tags, mesh))
log('INV_DONE')
