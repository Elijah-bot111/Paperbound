import unreal as u

# List the level actors standing in the prologue area (west road, cart, yard gate) so the
# cutscene cameras can be placed where no lantern, signpost or trunk blocks the frame.
ed = u.EditorLevelLibrary
ed.load_level('/Game/Mill/BremenMill')
actors = ed.get_all_level_actors()


def log(msg):
    u.log('PROLOGUEPROBE ' + msg)


X0, Y0, X1, Y1 = -1750., -650., -100., 500.


def overlap(o, e):
    return o.x + e.x >= X0 and o.x - e.x <= X1 and o.y + e.y >= Y0 and o.y - e.y <= Y1


rows, small = [], 0
for a in actors:
    origin, extent = a.get_actor_bounds(False)
    if not overlap(origin, extent):
        continue
    mesh = ''
    if isinstance(a, u.StaticMeshActor):
        sm = a.static_mesh_component.static_mesh
        mesh = sm.get_name() if sm else ''
    row = (origin.x, origin.y, origin.z, extent.x, extent.y, extent.z,
           a.get_class().get_name(), a.get_actor_label(), mesh, ','.join(str(t) for t in a.tags))
    if extent.z >= 30. or extent.x >= 60. or extent.y >= 60.:
        rows.append(row)
    else:
        small += 1

rows.sort(key=lambda r: (r[0], r[1]))
log('COUNT tall=%d small=%d total=%d' % (len(rows), small, len(actors)))
for r in rows:
    log('ROW %.0f,%.0f,%.0f +-%.0f,%.0f,%.0f %s %s %s [%s]' % r)
log('DONE')
