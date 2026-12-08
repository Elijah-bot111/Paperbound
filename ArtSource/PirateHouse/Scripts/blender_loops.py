import bpy, bmesh, json, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
outdir = cfg['out']
for item in cfg['files']:
    name = item['name']
    bpy.ops.wm.open_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    ob = bpy.data.objects[name]
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    # component id per vertex
    comp = {}; cid = 0
    for v in bm.verts:
        if v.index in comp: continue
        stack=[v]; comp[v.index]=cid
        while stack:
            cur=stack.pop()
            for e in cur.link_edges:
                o=e.other_vert(cur)
                if o.index not in comp:
                    comp[o.index]=cid; stack.append(o)
        cid += 1
    # boundary loops
    bedges = [e for e in bm.edges if e.is_boundary]
    adj = {}
    for e in bedges:
        for v in e.verts:
            adj.setdefault(v.index, []).append(e)
    used = set(); loops = []
    for e in bedges:
        if e.index in used: continue
        stack=[e]; used.add(e.index); group=[]
        while stack:
            cur=stack.pop(); group.append(cur)
            for v in cur.verts:
                for nxt in adj[v.index]:
                    if nxt.index not in used:
                        used.add(nxt.index); stack.append(nxt)
        loops.append(group)
    print('MODEL ' + name + '  boundary_edges=%d loops=%d components=%d' % (len(bedges), len(loops), cid))
    rows = []
    for g in loops:
        vs = set()
        for e in g: vs.update(v.index for v in e.verts)
        pts = [bm.verts[i].co for i in vs]
        per = sum(e.calc_length() for e in g)
        cx = sum(p.x for p in pts)/len(pts); cy = sum(p.y for p in pts)/len(pts); cz = sum(p.z for p in pts)/len(pts)
        zmin = min(p.z for p in pts); zmax = max(p.z for p in pts)
        closed = all(len(adj[i]) == 2 for i in vs)
        comps = sorted(set(comp[i] for i in vs))
        rows.append(dict(edges=len(g), per=round(per,4), c=[round(cx,3),round(cy,3),round(cz,3)],
                         z=[round(zmin,3),round(zmax,3)], closed=closed, comp=comps))
    rows.sort(key=lambda r: -r['per'])
    for i, r in enumerate(rows[:40]):
        print('  LOOP%02d edges=%3d per=%.4f c=%s z=%s closed=%s comp=%s' % (i, r['edges'], r['per'], r['c'], r['z'], r['closed'], r['comp']))
    if len(rows) > 40:
        print('  ... %d more loops' % (len(rows)-40))
    # per-component boundary counts
    from collections import Counter
    c = Counter(comp[e.verts[0].index] for e in bedges)
    sizes = Counter(comp.values())
    print('  COMP boundary_edges per component: ' + ', '.join('c%d(%dv)=%d' % (k, sizes[k], v) for k, v in sorted(c.items())))
    bm.free()
print('DONE')