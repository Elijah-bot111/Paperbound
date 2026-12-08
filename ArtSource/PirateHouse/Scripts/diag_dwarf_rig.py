import bpy
ob = bpy.data.objects.get('PirateDwarf_body')
print('BODY', ob.name if ob else None)
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
deform = set(b.name for b in rig.data.bones if b.use_deform)
print('DEFORM', len(deform))
gnames = [g.name for g in ob.vertex_groups]
print('GROUP_COUNT', len(gnames))
print('GROUPS', gnames)
print('GROUPS_NOT_DEFORM', [n for n in gnames if n not in deform])
print('DEFORM_NOT_GROUP', [n for n in deform if n not in gnames])
mods = [(m.name, m.type, m.object.name if getattr(m, 'object', None) else None) for m in ob.modifiers]
print('MODS', mods)
print('ARM', ob.find_armature().name if ob.find_armature() else None)
def categorize(n):
    n = n.lower()
    if any(k in n for k in ['hand', 'thumb', 'index', 'middle', 'ring', 'pinky']):
        return 'hand'
    if 'arm' in n:
        return 'arm'
    if 'thigh' in n or n.startswith('leg') or 'leg_' in n:
        return 'leg'
    if 'foot' in n or 'toes' in n:
        return 'foot'
    if 'head' in n or 'neck' in n:
        return 'head'
    return 'torso'
gcat = {g.index: categorize(g.name) for g in ob.vertex_groups if g.name in deform}
tot = {}
for v in ob.data.vertices:
    d = {}
    for ge in v.groups:
        c = gcat.get(ge.group)
        if c:
            d[c] = d.get(c, 0.0) + ge.weight
    for c, w in d.items():
        tot[c] = tot.get(c, 0.0) + w
print('CAT_TOTAL', {k: round(v, 1) for k, v in tot.items()})
