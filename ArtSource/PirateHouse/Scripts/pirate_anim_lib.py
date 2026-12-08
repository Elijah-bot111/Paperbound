"""Paperbound 强盗骨骼动画引擎（Blender 5.3 / 无 Python 环境，用 Blender 自带解释器）。

思路
----
ARP 骨架的形变骨被 IK/FK 约束与驱动覆盖，直接写 pose_bone.rotation_quaternion
会被约束抹掉。本引擎绕开约束系统：

1. 载入 final.blend 后把整具骨架的所有约束 mute 掉。
2. 用 armature 空间的解析 FK 链自己算出每个"要控制"的骨的世界矩阵：
       M_child = T(pos) @ (R_delta @ M_parent @ Rel)
   其中 Rel = rest(parent)^-1 @ rest(child)。
3. 手臂/腿用解析双骨 IK 求肘/膝位置，再把骨轴对准目标方向。
4. 把目标世界矩阵换算成 basis 四元数 + location，写进 pose bone 并打关键帧。

这样导出的 FBX 只含干净的骨骼动画，与现有 SK_Pirate*.fbx 骨表一致。
"""

import bpy, math, os
from mathutils import Matrix, Vector, Euler

# ---------------------------------------------------------------- 角色配置
CHARS = {
    'PirateChief': dict(prefix='Chief', blend='PirateChief_final.blend',
                        arm='SK_PirateChief', body='PirateChief_body'),
    'PirateCloak': dict(prefix='Cloak', blend='PirateCloak_final.blend',
                        arm='SK_PirateCloak', body='PirateCloak_body'),
    'PirateDwarf': dict(prefix='Dwarf', blend='PirateDwarf_final.blend',
                        arm='SK_PirateDwarf', body='PirateDwarf_body'),
}

# ---------------------------------------------------------------- 语义 FK 链
# 未加角色前缀的骨骼名 -> 语义父骨
CHAIN = {
    'root.x': None,
    'spine_01.x': 'root.x',
    'spine_02.x': 'spine_01.x',
    'spine_03.x': 'spine_02.x',
    'neck.x': 'spine_03.x',
    'head.x': 'neck.x',
    'c_shoulder.l': 'spine_03.x',
    'shoulder.l': 'c_shoulder.l',
    'arm.l': 'c_shoulder.l',
    'forearm.l': 'arm.l',
    'hand.l': 'forearm.l',
    'thigh.l': 'root.x',
    'leg.l': 'thigh.l',
    'foot.l': 'leg.l',
    'toes_01.l': 'foot.l',
}
for _s in ('r',):
    pass
for _side in ('r',):
    CHAIN['c_shoulder.' + _side] = 'spine_03.x'
    CHAIN['shoulder.' + _side] = 'c_shoulder.' + _side
    CHAIN['arm.' + _side] = 'c_shoulder.' + _side
    CHAIN['forearm.' + _side] = 'arm.' + _side
    CHAIN['hand.' + _side] = 'forearm.' + _side
    CHAIN['thigh.' + _side] = 'root.x'
    CHAIN['leg.' + _side] = 'thigh.' + _side
    CHAIN['foot.' + _side] = 'leg.' + _side
    CHAIN['toes_01.' + _side] = 'foot.' + _side

# 跟随骨：完全刚性跟随驱动骨
FOLLOW = {
    'arm_stretch.l': 'arm.l',
    'arm_twist.l': 'arm.l',
    'c_arm_twist_offset.l': 'arm.l',
    'forearm_stretch.l': 'forearm.l',
    'forearm_twist.l': 'forearm.l',
    'thigh_stretch.l': 'thigh.l',
    'thigh_twist.l': 'thigh.l',
    'leg_stretch.l': 'leg.l',
    'leg_twist.l': 'leg.l',
}
for _side in ('r',):
    FOLLOW['arm_stretch.' + _side] = 'arm.' + _side
    FOLLOW['arm_twist.' + _side] = 'arm.' + _side
    FOLLOW['c_arm_twist_offset.' + _side] = 'arm.' + _side
    FOLLOW['forearm_stretch.' + _side] = 'forearm.' + _side
    FOLLOW['forearm_twist.' + _side] = 'forearm.' + _side
    FOLLOW['thigh_stretch.' + _side] = 'thigh.' + _side
    FOLLOW['thigh_twist.' + _side] = 'thigh.' + _side
    FOLLOW['leg_stretch.' + _side] = 'leg.' + _side
    FOLLOW['leg_twist.' + _side] = 'leg.' + _side

# 会被写 basis 并打关键帧的骨（链骨 + 跟随骨）
DRIVEN = list(CHAIN.keys()) + list(FOLLOW.keys())


def _rot3(rx, ry, rz):
    return Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ').to_matrix()


class Rig(object):
    """一个角色的骨骼动画工作副本。"""

    def __init__(self, art_root, char_name, rig_dir=None):
        cfg = CHARS[char_name]
        self.char = char_name
        self.prefix = cfg['prefix']
        self.arm_name = cfg['arm']
        self.body_name = cfg['body']
        blend = os.path.join(art_root, 'Rig', cfg['blend'])
        bpy.ops.wm.open_mainfile(filepath=blend)
        self.arm = bpy.data.objects[self.arm_name]
        self.body = bpy.data.objects[self.body_name]
        self.arm.data.pose_position = 'POSE'
        self._mute_constraints()
        self._read_rest()

    # ------------------------------------------------------------ 基础信息
    def _mute_constraints(self):
        n = 0
        for pb in self.arm.pose.bones:
            for c in pb.constraints:
                c.mute = True
                n += 1
        print('MUTED_CONSTRAINTS', n)

    def _read_rest(self):
        self.rest = {}
        self.arm_parent = {}
        for b in self.arm.data.bones:
            self.rest[b.name] = b.matrix_local.copy()
            self.arm_parent[b.name] = b.parent.name if b.parent else None
        self.n = self.prefix + '_'
        self.p = lambda name: self.n + name
        self.driven = [self.p(x) for x in DRIVEN]
        self.driven_set = set(self.driven)
        # 每个骨最近的"被驱动祖先"（用于计算辅助控制骨的世界矩阵）
        self.driven_anc = {}
        for name in self.rest:
            a = self.arm_parent.get(name)
            anc = None
            while a:
                if a in self.driven_set:
                    anc = a
                    break
                a = self.arm_parent.get(a)
            self.driven_anc[name] = anc
        # 骨骼朝向信息（角色朝向：面朝 -Y，+X 为角色左手侧）
        self.face_dir = Vector((0.0, -1.0, 0.0))
        self.left_dir = Vector((1.0, 0.0, 0.0))

    # ------------------------------------------------------------ 工具
    def bone_len(self, name):
        b = self.arm.data.bones[self.p(name)]
        return (b.tail_local - b.head_local).length

    def head_pos(self, name):
        return self.arm.data.bones[self.p(name)].head_local.copy()

    def tail_pos(self, name):
        return self.arm.data.bones[self.p(name)].tail_local.copy()

    def mid_pos(self, name):
        b = self.arm.data.bones[self.p(name)]
        return (b.head_local + b.tail_local) * 0.5

    # ------------------------------------------------------------ 解析 IK
    def _solve_two_bone(self, S, T, L1, L2, pole):
        """返回 (E, T_reach)。E = 肘/膝位置。pole: 极向量（世界空间）。"""
        S = Vector(S)
        T = Vector(T)
        d = (T - S).length
        d = max(d, 1e-5)
        a = (L1 * L1 - L2 * L2 + d * d) / (2.0 * d)
        h2 = L1 * L1 - a * a
        h = math.sqrt(h2) if h2 > 0.0 else 0.0
        if d > L1 + L2:
            # 够不到：把目标拉回可达范围
            T = S + (T - S).normalized() * (L1 + L2) * 0.999
            d = (T - S).length
            a = (L1 * L1 - L2 * L2 + d * d) / (2.0 * d)
            h = math.sqrt(max(L1 * L1 - a * a, 0.0))
        axis = (T - S).normalized()
        pole = Vector(pole)
        perp = pole - axis * pole.dot(axis)
        if perp.length < 1e-6:
            perp = Vector((1.0, 0.0, 0.0)) - axis * axis.x
        perp.normalize()
        E = S + axis * a + perp * h
        return E, T

    def _aim_matrix(self, cur_rot, direction, up_ref):
        """返回把 cur_rot 的 Y 轴对准 direction 的旋转矩阵（3x3）。"""
        d = Vector(direction).normalized()
        y = (cur_rot @ Vector((0.0, 1.0, 0.0))).normalized()
        # 绕 y 轴把当前 X 轴转到 up_ref 在垂直于 d 平面上的投影
        up = Vector(up_ref)
        up = up - d * up.dot(d)
        if up.length < 1e-6:
            up = y - d * y.dot(d)
        if up.length < 1e-6:
            up = Vector((0.0, 0.0, 1.0)) - d * d.z
        up.normalize()
        x = up.cross(d).normalized()
        z = d.cross(x).normalized()
        target = Matrix((x, y, d)).transposed().to_3x3()
        return target @ cur_rot.inverted()

    # ------------------------------------------------------------ 姿态求解
    def solve(self, spec):
        """spec:
             rot     : {bone: (rx,ry,rz)}  关节角度增量（armature 空间欧拉）
             root_off: (dx,dy,dz) 骨盆平移
             arm_ik  : {'l': {...}, 'r': {...}}  目标腕部世界坐标 + 可选手部朝向
             leg_ik  : {'l': {...}, 'r': {...}}  目标踝部世界坐标 + 可选脚部朝向
        """
        rest = self.rest
        rot = spec.get('rot', {})
        root_off = Vector(spec.get('root_off', (0.0, 0.0, 0.0)))
        W = {}

        def chain_world(bname, parent):
            if parent is None:
                m = rest[self.p(bname)].copy()
                m.translation = m.translation + root_off
                return m
            Rel = rest[self.p(parent)].inverted() @ rest[self.p(bname)]
            par = W[self.p(parent)]
            pos = par.to_translation() + par.to_3x3() @ Rel.to_translation()
            d = rot.get(bname, (0.0, 0.0, 0.0))
            R = _rot3(*d).to_4x4() @ par @ Rel
            R.translation = pos
            return R

        # 1) FK 链
        for bname in CHAIN:
            if bname == 'root.x':
                W[self.p(bname)] = chain_world(bname, None)
            else:
                W[self.p(bname)] = chain_world(bname, CHAIN[bname])

        # 2) 手臂 IK（覆盖链上的 arm/forearm/hand）
        for side in ('l', 'r'):
            ik = spec.get('arm_ik', {}).get(side)
            if not ik:
                continue
            sgn = 1.0 if side == 'l' else -1.0
            S = W[self.p('c_shoulder.' + side)].to_translation() + \
                (W[self.p('c_shoulder.' + side)].to_3x3() @ (rest[self.p('arm.' + side)].to_translation() -
                                                          rest[self.p('c_shoulder.' + side)].to_translation()))
            L1 = self.bone_len('arm.' + side)
            L2 = self.bone_len('forearm.' + side)
            pole = Vector(ik.get('pole', (sgn * 0.85, 0.45, -0.25)))
            E, T = self._solve_two_bone(S, Vector(ik['target']), L1, L2, pole)
            # 上臂
            upper = self.p('arm.' + side)
            par = W[self.p('c_shoulder.' + side)]
            Rel = rest[self.p('c_shoulder.' + side)].inverted() @ rest[upper]
            base = par @ Rel
            R = self._aim_matrix(base.to_3x3(), (E - S), self.face_dir)
            M = base.copy()
            M = M @ R.to_4x4()
            W[upper] = M
            # 前臂
            fore = self.p('forearm.' + side)
            Rel = rest[upper].inverted() @ rest[fore]
            base = W[upper] @ Rel
            R = self._aim_matrix(base.to_3x3(), (T - E), self.face_dir)
            M = base @ R.to_4x4()
            W[fore] = M
            # 手
            hand = self.p('hand.' + side)
            Rel = rest[fore].inverted() @ rest[hand]
            base = W[fore] @ Rel
            hd = ik.get('hand_dir')
            if hd is not None:
                R = self._aim_matrix(base.to_3x3(), hd, self.face_dir)
                W[hand] = base @ R.to_4x4()
            else:
                W[hand] = base

        # 3) 腿 IK（覆盖 thigh/leg/foot）
        for side in ('l', 'r'):
            ik = spec.get('leg_ik', {}).get(side)
            if not ik:
                continue
            sgn = 1.0 if side == 'l' else -1.0
            S = W[self.p('root.x')].to_translation() + \
                (W[self.p('root.x')].to_3x3() @ (rest[self.p('thigh.' + side)].to_translation() -
                                                 rest[self.p('root.x')].to_translation()))
            L1 = self.bone_len('thigh.' + side)
            L2 = self.bone_len('leg.' + side)
            pole = Vector(ik.get('pole', (sgn * 0.05, -1.0, 0.10)))
            E, T = self._solve_two_bone(S, Vector(ik['target']), L1, L2, pole)
            thigh = self.p('thigh.' + side)
            Rel = rest[self.p('root.x')].inverted() @ rest[thigh]
            base = W[self.p('root.x')] @ Rel
            R = self._aim_matrix(base.to_3x3(), (E - S), (0.0, 0.0, 1.0))
            W[thigh] = base @ R.to_4x4()
            leg = self.p('leg.' + side)
            Rel = rest[thigh].inverted() @ rest[leg]
            base = W[thigh] @ Rel
            R = self._aim_matrix(base.to_3x3(), (T - E), (0.0, 0.0, 1.0))
            W[leg] = base @ R.to_4x4()
            foot = self.p('foot.' + side)
            Rel = rest[leg].inverted() @ rest[foot]
            base = W[leg] @ Rel
            fd = ik.get('foot_dir')
            if fd is not None:
                R = self._aim_matrix(base.to_3x3(), fd, (0.0, 0.0, 1.0))
                W[foot] = base @ R.to_4x4()
            else:
                W[foot] = base

        # 4) 跟随骨
        for fname, driver in FOLLOW.items():
            f = self.p(fname)
            d = self.p(driver)
            W[f] = W[d] @ rest[d].inverted() @ rest[f]

        # 5) 换算成 basis
        self._apply_world(W)
        return W

    def _armature_world(self, name, W):
        """骨 name 在 Blender 里的（未被本引擎改写的）父骨世界矩阵。"""
        p = self.arm_parent.get(name)
        if p is None:
            return Matrix.Identity(4)
        if p in W:
            return W[p]
        anc = self.driven_anc.get(p)
        if anc is not None:
            return W[anc] @ self.rest[anc].inverted() @ self.rest[p]
        return self.rest[p]

    def _apply_world(self, W):
        for name in self.driven:
            if name not in W:
                continue
            p = self.arm_parent.get(name)
            if p is None:
                A = self.rest[name].copy()
            else:
                A = self._armature_world(p, W) @ self.rest[p].inverted() @ self.rest[name]
            basis = A.inverted() @ W[name]
            pb = self.arm.pose.bones[name]
            pb.rotation_mode = 'QUATERNION'
            loc, rot, scl = basis.decompose()
            pb.location = loc
            pb.rotation_quaternion = rot
            pb.scale = scl

    # ------------------------------------------------------------ 关键帧
    def key(self, frame):
        for name in self.driven:
            pb = self.arm.pose.bones[name]
            pb.keyframe_insert('location', frame=frame)
            pb.keyframe_insert('rotation_quaternion', frame=frame)


def new_action(rig, action_name):
    """新建 action 并挂到骨架上。"""
    act = bpy.data.actions.new(action_name)
    rig.arm.animation_data_create()
    rig.arm.animation_data.action = act
    slot = getattr(rig.arm.animation_data, 'action_slot', None)
    if slot is None and hasattr(act, 'slots'):
        try:
            s = act.slots.new(id_type='OBJECT', name=rig.arm.name)
            rig.arm.animation_data.action_slot = s
        except Exception as ex:
            print('SLOT_WARN', ex)
    return act


def action_fcurves(act):
    """兼容分层 action（4.4+）与旧版 action。"""
    fcs = list(getattr(act, 'fcurves', []) or [])
    if fcs:
        return fcs
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in getattr(layer, 'strips', []):
            for cb in getattr(strip, 'channelbags', []):
                out.extend(cb.fcurves)
    return out


def set_interpolation(act, kind='BEZIER', handle='AUTO_CLAMPED'):
    for fc in action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = kind
            kp.handle_left_type = handle
            kp.handle_right_type = handle
        fc.update()


def export_fbx(rig, out_path, frame_start, frame_end, fps=30):
    scene = bpy.context.scene
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    scene.frame_set(frame_start)
    for o in bpy.context.view_layer.objects:
        try:
            o.select_set(False)
        except Exception:
            pass
    rig.body.select_set(True)
    rig.arm.select_set(True)
    bpy.context.view_layer.objects.active = rig.arm
    kwargs = dict(
        filepath=out_path,
        use_selection=True,
        object_types={'ARMATURE', 'MESH'},
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        primary_bone_axis='Y',
        secondary_bone_axis='X',
        use_armature_deform_only=True,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,
        bake_anim_step=1,
        bake_anim_simplify_factor=0,
        apply_scale_options='FBX_SCALE_NONE',
        path_mode='COPY',
        embed_textures=False,
    )
    try:
        bpy.ops.export_scene.fbx(start_frame=frame_start, end_frame=frame_end, **kwargs)
    except TypeError as ex:
        print('FBX_STARTEND_UNSUPPORTED', ex)
        bpy.ops.export_scene.fbx(**kwargs)
    print('EXPORTED', out_path, os.path.getsize(out_path))
