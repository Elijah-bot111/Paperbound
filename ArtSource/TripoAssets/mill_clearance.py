"""用实际磨坊入口为基准调整底层尺寸，并从可见模型烘焙行走障碍。用 Blender 后台运行。"""
from pathlib import Path
from math import sin, cos, radians
import sys
import bpy
import numpy as np
from mathutils import Matrix

art = Path(__file__).resolve().parent
project = art.parent.parent
sys.path.insert(0, str(art))
sys.path.insert(0, str(project / 'Saved/MillWork/lib'))
from PIL import Image, ImageDraw
from scipy.ndimage import binary_fill_holes, distance_transform_edt
from mill_lane import ground, oak_position, oak_scale, sample_lanes
from mill_scale import mill_origin,mill_unit,gatehouse_origin,gatehouse_scale
from bridge_layout import center as bridge_center, scale as bridge_scale, model_name as bridge_name

def open_mesh(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=str(path))
    return next(obj for obj in bpy.context.scene.objects if obj.type == 'MESH')

def build_mill():
    obj = open_mesh(art.parent / 'Mill/TripoMill/SM_TripoMill.fbx')
    mesh = obj.data
    mesh.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    for vert in mesh.vertices:
        x, y, z = vert.co
        # 门槛位置与通往它的小路相接。只在底层增加明显的层高，保留上部木塔的轮廓。
        vert.co = (-1.17 + (x + 1.17) * 1.34, -.18 + (y + .18) * 1.52,
                   min(z, 1.0) * 2.23 + max(0., z - 1.0) * .90)
    mesh.update()
    obj.name = 'SM_MillFacade'
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(art / 'SM_MillFacade.fbx'), use_selection=True,
                             axis_forward='-Y', axis_up='Z', add_leaf_bones=False,
                             mesh_smooth_type='FACE', path_mode='STRIP')

# 用 4 厘米网格保存脚底到帽顶之间的实际网格投影。按行合并连续格子，运行时无需加载美术网格。
cell = 4
x_min, x_max, y_min, y_max = -2720, 3632, -2828, 2876
shape = ((x_max - x_min) // cell + 1, (y_max - y_min) // cell + 1)
mask = np.zeros((shape[1], shape[0]), dtype=bool)
# 小石块顶面相对地面的高度（厘米）：不烘成障碍，改成可以踩上去的表面。
step = np.zeros((shape[1], shape[0]), dtype=np.float32)

def stamp(path, location, scale, yaw=0, bridge=False):
    obj = open_mesh(path)
    mesh = obj.data
    mesh.calc_loop_triangles()
    pos = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * [100,-100,100] * scale
    a = radians(yaw)
    pos[:, :2] = pos[:, :2] @ np.array([[cos(a), sin(a)],[-sin(a), cos(a)]])
    pos += location
    indices = np.array([tuple(t.vertices) for t in mesh.loop_triangles])
    if bridge:
        # 护沿的高度相对于同一截面的真实铺石计算，避免把原桥拱顶当成障碍。
        from mathutils.bvhtree import BVHTree
        surface = BVHTree.FromPolygons(pos, indices, all_triangles=True)
        offsets = np.arange(-250.,251.,3.)
        heights = []
        for dy in offsets:
            hits = [surface.ray_cast((bridge_center[0]+dx,bridge_center[1]+dy,280.),(0,0,-1))[0] for dx in (-24.,0.,24.)]
            contact = [h.z for h in hits if h is not None]
            heights.append(np.median(contact) if contact else ground(bridge_center[0],bridge_center[1]+dy))
        floors = np.interp(pos[:,1]-bridge_center[1],offsets,heights)
    else:
        floors = np.array([ground(x,y) for x,y in pos[:,:2]])
    relative = (pos[:,2]-floors)[indices]
    relevant = (relative.max(axis=1) > (9 if bridge else 4)) & (relative.min(axis=1) < 130)
    if bridge:
        relevant &= np.abs(pos[:,0][indices]-610.).mean(axis=1)>55.
    px = np.rint((pos[:,:2] - (x_min,y_min))/cell).astype(int)
    layer = Image.new('1',shape)
    pen = ImageDraw.Draw(layer)
    for pts in px[indices[relevant]].tolist():
        pen.polygon([tuple(p) for p in pts],fill=1)
    stamped = np.asarray(layer, dtype=bool)
    if path.stem in ('SM_MillFacade','SM_GatehouseClose','SM_FieldOak'):
        stamped = binary_fill_holes(stamped)
    mask[:] |= stamped

def stamp_stones(path, location, scale, yaw=0, obstacle_radius=15.):
    """大地标石仍烘成障碍；小石块改成可踩的表面，逐格记录顶面相对地面的高度。"""
    from mathutils.bvhtree import BVHTree
    obj = open_mesh(path)
    mesh = obj.data
    mesh.calc_loop_triangles()
    pos = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * [100,-100,100] * scale
    a = radians(yaw)
    pos[:, :2] = pos[:, :2] @ np.array([[cos(a), sin(a)],[-sin(a), cos(a)]])
    pos += location
    indices = np.array([tuple(t.vertices) for t in mesh.loop_triangles])
    parent = np.arange(len(pos))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for t in indices:
        root = find(int(t[0]))
        parent[find(int(t[1]))] = root
        parent[find(int(t[2]))] = root
    roots = np.array([find(i) for i in range(len(pos))])
    tri_root = roots[indices[:, 0]]
    relative = pos[:, 2] - np.array([ground(x, y) for x, y in pos[:, :2]])
    px = np.rint((pos[:, :2] - (x_min, y_min)) / cell).astype(int)
    layer = Image.new('1', shape)
    pen = ImageDraw.Draw(layer)
    stepped = 0
    for root in np.unique(tri_root):
        tri = indices[tri_root == root]
        uniq, inverse = np.unique(tri, return_inverse=True)
        pts = pos[uniq]
        centre = pts[:, :2].mean(axis=0)
        radius = float(np.hypot(pts[:, 0] - centre[0], pts[:, 1] - centre[1]).max())
        if radius >= obstacle_radius:
            relevant = (relative[tri].max(axis=1) > 4) & (relative[tri].min(axis=1) < 130)
            for polygon in px[tri[relevant]].tolist():
                pen.polygon([tuple(p) for p in polygon], fill=1)
            continue
        if relative[uniq].max() < 1.:
            continue
        surface = BVHTree.FromPolygons([tuple(p) for p in pts],
                                       [tuple(int(v) for v in t) for t in inverse.reshape(-1, 3)], all_triangles=True)
        top = float(pts[:, 2].max()) + 5.
        x0 = max(0, int(np.floor((pts[:, 0].min() - x_min) / cell)))
        x1 = min(shape[0] - 1, int(np.ceil((pts[:, 0].max() - x_min) / cell)))
        y0 = max(0, int(np.floor((pts[:, 1].min() - y_min) / cell)))
        y1 = min(shape[1] - 1, int(np.ceil((pts[:, 1].max() - y_min) / cell)))
        for j in range(y0, y1 + 1):
            for i in range(x0, x1 + 1):
                wx, wy = x_min + i * cell, y_min + j * cell
                hit = surface.ray_cast((wx, wy, top), (0, 0, -1))[0]
                if hit is None:
                    continue
                height = float(hit.z - ground(wx, wy))
                if height > step[j, i]:
                    step[j, i] = height
        stepped += 1
    mask[:] |= np.asarray(layer, dtype=bool)
    print('STONES stepped', stepped, flush=True)

def export_spans(blocked, filename):
    starts, spans = [], []
    for row in blocked:
        starts.append(len(spans))
        edges = np.flatnonzero(np.diff(np.r_[0,row.astype(int),0]))
        spans.extend(zip(edges[::2],edges[1::2]-1))
    starts.append(len(spans))
    rows = [', '.join(str(n) for n in starts[i:i+16]) for i in range(0,len(starts),16)]
    lines = [', '.join('{%d, %d}'%s for s in spans[i:i+8]) for i in range(0,len(spans),8)]
    header = ('// 由 ArtSource/TripoAssets/mill_clearance.py 按场景网格生成。\n'
              f'constexpr int OriginX={x_min}, OriginY={y_min}, Cell={cell}, Rows={len(starts)-1};\n'
              'constexpr uint16 RowStart[]={\n    '+',\n    '.join(rows)+'\n};\n'
              'constexpr uint16 Spans[][2]={\n    '+',\n    '.join(lines)+'\n};\n')
    (project/'Source/Paperbound'/filename).write_text(header,encoding='utf-8')
    print(filename,len(spans),'row runs',flush=True)

def export_steps(height, filename):
    """可踩小石块的顶面高度按行合并成连续格子，运行时不必加载美术网格。"""
    starts, spans = [], []
    quant = np.rint(height).astype(np.int32)
    for row in quant:
        starts.append(len(spans))
        if not row.any():
            continue
        edges = np.flatnonzero(np.diff(np.r_[0, (row > 0).astype(int), 0]))
        for begin, end in zip(edges[::2], edges[1::2] - 1):
            segment = row[begin:end + 1]
            cuts = np.r_[0, np.flatnonzero(np.diff(segment)) + 1, len(segment)]
            for a, b in zip(cuts[:-1], cuts[1:]):
                spans.append((begin + a, begin + b - 1, int(segment[a])))
    starts.append(len(spans))
    rows = [', '.join(str(n) for n in starts[i:i+16]) for i in range(0, len(starts), 16)]
    lines = [', '.join('{%d, %d, %d}' % s for s in spans[i:i+8]) for i in range(0, len(spans), 8)]
    if not spans:
        lines = ['{0, 0, 0}']
    header = ('// 由 ArtSource/TripoAssets/mill_clearance.py 按小石块顶面生成：相对地面的高度（厘米）。\n'
              f'constexpr int OriginX={x_min}, OriginY={y_min}, Cell={cell}, Rows={len(starts)-1};\n'
              'constexpr uint16 RowStart[]={\n    ' + ',\n    '.join(rows) + '\n};\n'
              'constexpr uint16 Spans[][3]={\n    ' + ',\n    '.join(lines) + '\n};\n')
    (project/'Source/Paperbound'/filename).write_text(header, encoding='utf-8')
    print(filename, len(spans), 'row runs', flush=True)

if '--roads-only' not in sys.argv:
    if '--navigation-only' not in sys.argv:
        build_mill()
    stamp(art/'SM_MillFacade.fbx', mill_origin, [mill_unit]*3)
    stamp(art/'Gatehouse/SM_GatehouseClose.fbx', gatehouse_origin, gatehouse_scale,-148)
    stamp(art/'HillTree/SM_FieldOak.fbx', oak_position, oak_scale)
    # 灯臂沿门房墙面方向（224°），不再以头顶高度横在通往门房的路中线上。
    stamp(art/'SM_GateLantern.fbx', [37,304,-1], [.83]*3,224)
    stamp(art/'Bridge'/(bridge_name+'.fbx'), bridge_center, [bridge_scale]*3, bridge=True)
    stamp(art/'SM_MillEntryFence.fbx', [0,0,0], [1]*3)
    stamp(art/'SM_YardGateRails.fbx', [0,0,0], [1]*3)
    stamp_stones(art/'SM_LaneRiverStones.fbx', [0,0,0], [1]*3)
    from mill_provision_layout import sites as provision_sites,location as provision_location
    for name,(_x,_y,yaw) in provision_sites.items():
        stamp(art.parent/'Mill/Provisions'/('SM_'+name+'.fbx'),provision_location(name),[1]*3,yaw)
    # 椅、货摊、补网架与蜂箱都从关卡使用的同一份实心网格取样，脚下小花和路边卵石允许跨过。
    sys.path.insert(0,str(art.parent/'Mill'))
    from west_river_sites import sites as western_sites
    from mill_apiary_sites import sites as apiary_sites, origin as apiary_origin
    for _label,name,(x,y) in western_sites[:3]:
        stamp(art.parent/'Mill/WestRiver'/(name+'.fbx'),[x,y,ground(x,y)],[1]*3)
    for name,(_x,_y,yaw,_) in apiary_sites.items():
        stamp(art.parent/'Mill/Apiary'/('SM_'+name+'.fbx'),apiary_origin(name),[1]*3,yaw)
    from mill_trees import groups
    far_sites,copse_sites=groups()
    nearby=[(x,y,s*max(1.03,.86+.11*t)) for x,y,s,t in far_sites]+list(copse_sites)
    for x,y,size in nearby:
        cx,cy=(x-x_min)/cell,(y-y_min)/cell
        yy,xx=np.ogrid[:mask.shape[0],:mask.shape[1]]
        mask |= (xx-cx)**2+(yy-cy)**2<(size*15/cell)**2
    # 留出衣袖及挎包宽度。彩绘路沿略宽于导航路沿，人物不会沿着草皮边缘切弯。
    export_spans(distance_transform_edt(~mask)*cell <= 30 + cell*.71,'MillObstacleRuns.inl')
    export_steps(step,'MillStepRuns.inl')
from scipy.spatial import cKDTree
yy,xx=np.indices(mask.shape)
points=np.column_stack((x_min+xx.ravel()*cell,y_min+yy.ravel()*cell))
roads=np.zeros(len(points),dtype=bool)
for samples in sample_lanes(2):
    # 只查询包住本段路的窗口，外围环路扩展后避免全岛重复搜索。
    low=samples[:,:2].min(axis=0)-samples[:,2].max()
    high=samples[:,:2].max(axis=0)+samples[:,2].max()
    selected=np.flatnonzero(((points>=low)&(points<=high)).all(axis=1))
    dist,nearest=cKDTree(samples[:,:2]).query(points[selected])
    roads[selected] |= dist < samples[nearest,2]-10.

# 与原有石板路取并集。泥路使用贴花的中线，门廊和窗边木台继续沿实物通向任务停点。
sys.path.insert(0,str(project/'ArtSource/PirateHouse/Scripts'))
from den_paths import anchor, front_to_door, window_to_sill, path_distance
for lane in (front_to_door, window_to_sill):
    samples=np.asarray(lane,dtype=float)
    centers=samples[:,:2]+anchor
    widths=samples[:,2,None]
    low=(centers-widths).min(axis=0)
    high=(centers+widths).max(axis=0)
    selected=np.flatnonzero(((points>=low)&(points<=high)).all(axis=1))
    local=points[selected]-anchor
    roads[selected] |= path_distance(local[:,0],local[:,1],lane)<-10.
export_spans(roads.reshape(mask.shape),'MillRoadRuns.inl')
