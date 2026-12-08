import unreal as u

# 检查磨坊岛关卡里落在强盗屋区域内的演员：外壳、门廊与台阶的占地内不该有岛上的东西。
ed = u.EditorLevelLibrary
ed.load_level('/Game/Mill/BremenMill')
actors = ed.get_all_level_actors()


def log(msg):
    u.log('DENPROBE ' + msg)


def overlap(o, e, x0, y0, x1, y1):
    return o.x + e.x >= x0 and o.x - e.x <= x1 and o.y + e.y >= y0 and o.y - e.y <= y1


HOUSE = (-2345., -390., -1735., 390.)      # 外壳 + 门廊 + 台阶
REGION = (-2540., -640., -1720., 640.)     # Den::InRegion
house, region = [], []
for a in actors:
    origin, extent = a.get_actor_bounds(False)
    if overlap(origin, extent, *HOUSE):
        house.append((a, origin, extent))
    elif overlap(origin, extent, *REGION):
        region.append((a, origin, extent))


def describe(a, o, e):
    mesh = ''
    if isinstance(a, u.StaticMeshActor):
        sm = a.static_mesh_component.static_mesh
        mesh = sm.get_name() if sm else ''
    return '%s %s (%.0f,%.0f,%.0f)+-(%.0f,%.0f,%.0f) %s [%s]' % (
        a.get_class().get_name(), a.get_actor_label(), o.x, o.y, o.z, e.x, e.y, e.z, mesh, ','.join(str(t) for t in a.tags))


log('HOUSE %d' % len(house))
for a, o, e in house[:40]:
    log('HOUSE ' + describe(a, o, e))
log('REGION %d' % len(region))
for a, o, e in region[:40]:
    log('REGION ' + describe(a, o, e))
log('TOTAL %d' % len(actors))
