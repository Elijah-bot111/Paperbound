"""把原拱桥的 Tripo 游戏网格导出至 UE，并在真实铺石上采样人物脚底高度。"""
from pathlib import Path
import math, sys
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import numpy as np

art = Path(__file__).resolve().parent
project = art.parents[1]
sys.path.insert(0, str(art))
from bridge_layout import center, scale, deck_x, deck_start, deck_step, deck_count, model_name

source = project / 'Saved/TripoChecks/Bridge_game.glb'
# 冷启动时可直接由原 GLB 生成保留 UV 和贴图的游戏网格。
if not source.exists():
    import subprocess
    optimizer = project / 'Saved/MillWork/gltfpack/gltfpack.exe'
    subprocess.run([str(optimizer), '-i', str(art/'Bridge/Bridge_Source.glb'),
                    '-o', str(source), '-si', '.022', '-noq'], check=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
bridge = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
transform = bridge.matrix_world.copy()
bridge.parent = None
bridge.data.transform(transform)
bridge.matrix_world = Matrix.Identity(4)
bridge.name = model_name
bridge.data.name = model_name
bpy.ops.object.select_all(action='DESELECT')
bridge.select_set(True)
bpy.context.view_layer.objects.active = bridge
bpy.ops.export_scene.fbx(filepath=str(art/'Bridge'/(model_name+'.fbx')),use_selection=True,
                         axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',
                         add_leaf_bones=False,path_mode='STRIP')

# 世界坐标绕轴转换和 UE 的 FBX 导入设置一致。桥面的非对称坡度直接来自铺石。
m = bridge.data
m.calc_loop_triangles()
vertices = np.array([tuple(v.co) for v in m.vertices]) * [100*scale, -100*scale, 100*scale] + center
surface = BVHTree.FromPolygons(vertices, [tuple(t.vertices) for t in m.loop_triangles], all_triangles=True)
rows = []
for dx in deck_x:
    heights = []
    for j in range(deck_count):
        dy = deck_start + j*deck_step
        # 在鞋底范围内取中位数，石缝不会让相机和脚步上下颠簸。
        taps = [surface.ray_cast((center[0]+dx+i,center[1]+dy+k,280),(0,0,-1))[0]
                for i in (-2.5,0.,2.5) for k in (-2.5,0.,2.5)]
        heights.append(np.median([p.z for p in taps if p is not None]) if any(p is not None for p in taps) else -100.)
    rows.append(np.round(heights,2).tolist())
out = ['// 按原始 Tripo 拱桥实际桥面采样。单位为厘米，由 original_bridge.py 生成。',
       'constexpr double CenterX=%.3f, CenterY=%.3f, StartY=%.1f, StepY=%.1f;' %
       (center[0],center[1],deck_start,deck_step),
       'constexpr double StartX=%.1f, StepX=%.1f;' % (deck_x[0],deck_x[1]-deck_x[0]),
       'constexpr int Rows=%d, Cols=%d;' % (len(rows),deck_count),
       'constexpr float Deck[Rows][Cols]={']
out += ['    {'+', '.join('%.2ff'%val for val in row)+'},' for row in rows]
out += ['};','']
(project/'Source/Paperbound/MillBridgeDeck.inl').write_text('\n'.join(out),encoding='utf8')
print('ORIGINAL_STONE_ARCH', len(m.loop_triangles), 'triangles, crown', max(rows[2]))

