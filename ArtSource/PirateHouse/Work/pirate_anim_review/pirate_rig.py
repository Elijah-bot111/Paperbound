# -*- coding: utf-8 -*-
"""Paperbound pirate animation engine (Blender 5.3, headless).

The three pirate rigs are Auto-Rig-Pro generated.  The engine never mutes the
ARP constraint stack: it drives the FK control bones, lets the rig's own
constraints propagate to the deform bones, and lets the FBX exporter bake the
evaluated pose of every exported bone (136 per character, identical to the
skeleton already shipped in SK_Pirate*.fbx).

Conventions (armature space, metres):
  character faces -Y, character left = +X, up = +Z
  feet on the ground at z = 0, pelvis ~ z 0.32, head ~ z 0.77
"""

import bpy
import math
import os
from mathutils import Matrix, Vector, Euler

ART = r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse'
ANIM_DIR = os.path.join(ART, 'Rig', 'Anim')
REV_DIR = os.path.join(ART, 'Work', 'pirate_anim_review')

CHARS = {
    'PirateChief': ('Chief', 'SK_PirateChief', 'PirateChief_body'),
    'PirateCloak': ('Cloak', 'SK_PirateCloak', 'PirateCloak_body'),
    'PirateDwarf': ('Dwarf', 'SK_PirateDwarf', 'PirateDwarf_body'),
}

FPS = 30

# order matters: parents are posed before their children
DRIVE = [
    'c_traj',
    'c_root_master.x',
    'c_spine_01.x', 'c_spine_02.x', 'c_spine_03.x',
    'c_shoulder.l', 'c_shoulder.r',
    'c_arm_fk.l', 'c_forearm_fk.l', 'c_hand_fk.l',
    'c_arm_fk.r', 'c_forearm_fk.r', 'c_hand_fk.r',
    'c_thigh_fk.l', 'c_leg_fk.l', 'c_foot_fk.l', 'c_toes_fk.l',
    'c_thigh_fk.r', 'c_leg_fk.r', 'c_foot_fk.r', 'c_toes_fk.r',
    'c_neck.x', 'c_head.x',
]

REST_BONES = [
    'c_root_master.x', 'c_spine_01.x', 'c_spine_02.x', 'c_spine_03.x',
    'c_neck.x', 'c_head.x', 'c_shoulder.l', 'c_shoulder.r',
    'c_arm_fk.l', 'c_forearm_fk.l', 'c_hand_fk.l',
    'c_arm_fk.r', 'c_forearm_fk.r', 'c_hand_fk.r',
    'c_thigh_fk.l', 'c_leg_fk.l', 'c_foot_fk.l', 'c_toes_fk.l', 'foot_fk.l',
    'c_thigh_fk.r', 'c_leg_fk.r', 'c_foot_fk.r', 'c_toes_fk.r', 'foot_fk.r',
]


def rad(a):
    return math.radians(a)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


class PirateRig(object):
    """One character rig loaded from its read-only source blend."""

    def __init__(self, char):
        self.char = char
        self.pfx, arm_name, body_name = CHARS[char]
        bpy.ops.wm.open_mainfile(
            filepath=os.path.join(ART, 'Rig', char + '_final.blend'))
        self.arm = bpy.data.objects[arm_name]
        self.body = bpy.data.objects[body_name]
        self.arm.data.pose_position = 'POSE'

        for pb in self.arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'

        self.set_fk(True)
        bpy.context.view_layer.update()
        self.rest_pos = {}
        for s in REST_BONES:
            self.rest_pos[s] = self.bone_pos(s)
        self.rest_dir = {}
        for s in REST_BONES:
            self.rest_dir[s] = self.bone_dir(s)
        # rest basis of every pose bone, used to reset the rig each frame
        self.rest_basis = {}
        for pb in self.arm.pose.bones:
            self.rest_basis[pb.name] = (pb.location.copy(),
                                        pb.rotation_quaternion.copy(),
                                        pb.scale.copy())
        self.rest_mat = {}
        for s in REST_BONES + ['c_traj']:
            self.rest_mat[s] = self.arm.data.bones[self.full(s)].matrix_local.copy()
        self.bone_len = {}
        for a, b in (('c_arm_fk.l', 'c_forearm_fk.l'), ('c_arm_fk.r', 'c_forearm_fk.r'),
                     ('c_thigh_fk.l', 'c_leg_fk.l'), ('c_thigh_fk.r', 'c_leg_fk.r')):
            self.bone_len[a] = (self.rest_pos[b] - self.rest_pos[a]).length

    # ------------------------------------------------------------------ utils
    def full(self, short):
        return self.pfx + '_' + short

    def set_fk(self, on=True):
        """Switch arms and legs to FK (1.0) or IK (0.0) on the ARP rig."""
        v = 1.0 if on else 0.0
        for side in ('l', 'r'):
            for ctl in ('c_hand_ik', 'c_foot_ik'):
                pb = self.arm.pose.bones.get(self.pfx + '_' + ctl + '.' + side)
                if pb is not None and 'ik_fk_switch' in pb.keys():
                    pb['ik_fk_switch'] = v

    def _eval(self, full):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.arm.evaluated_get(dg)
        return ev.pose.bones[full].matrix.copy()

    def bone_pos(self, short):
        return self._eval(self.full(short)).to_translation().copy()

    def bone_dir(self, short):
        m = self._eval(self.full(short))
        return (m.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()

    # -------------------------------------------------------------- posing
    def reset(self):
        """Restore the rest pose so per-frame poses never accumulate."""
        for pb in self.arm.pose.bones:
            loc, quat, scl = self.rest_basis[pb.name]
            pb.location = loc
            pb.rotation_quaternion = quat
            pb.scale = scl
        bpy.context.view_layer.update()

    def translate(self, short, delta):
        """Translate a bone in armature space (used for c_traj)."""
        full = self.full(short)
        base = self.rest_mat[short]
        M = Matrix.Translation(Vector(delta)) @ base
        self._apply(full, M)

    def _apply(self, full, new_matrix):
        pb = self.arm.pose.bones[full]
        pb.rotation_mode = 'QUATERNION'
        pb.matrix = new_matrix
        bpy.context.view_layer.update()

    def rot(self, short, rx=0.0, ry=0.0, rz=0.0):
        """Armature-space euler rotation about the bone's own head."""
        full = self.full(short)
        cur = self._eval(full)
        pivot = cur.to_translation()
        R = Euler((rad(rx), rad(ry), rad(rz)), 'XYZ').to_matrix().to_4x4()
        M = Matrix.Translation(pivot) @ R @ Matrix.Translation(-pivot) @ cur
        self._apply(full, M)

    def twist(self, short, deg):
        """Rotation about the bone's own axis (roll)."""
        full = self.full(short)
        cur = self._eval(full)
        pivot = cur.to_translation()
        basis = cur.to_3x3()
        R = basis @ Matrix.Rotation(rad(deg), 3, 'Y') @ basis.inverted()
        M = Matrix.Translation(pivot) @ R.to_4x4() @ cur
        self._apply(full, M)

    def aim(self, short, direction):
        """Point the bone along an armature-space direction."""
        full = self.full(short)
        cur = self._eval(full)
        pivot = cur.to_translation()
        d = Vector(direction)
        if d.length < 1e-6:
            return
        d.normalize()
        cur_dir = (cur.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
        R = cur_dir.rotation_difference(d).to_matrix().to_4x4()
        M = Matrix.Translation(pivot) @ R @ Matrix.Translation(-pivot) @ cur
        self._apply(full, M)

    def apply_pose(self, pose):
        """pose: {bone_short: (rx, ry, rz, aim_or_None)}."""
        for short in DRIVE:
            if short not in pose:
                continue
            rx, ry, rz, aim = pose[short]
            if aim is not None:
                self.aim(short, aim)
            if rx or ry or rz:
                self.rot(short, rx, ry, rz)

    # ------------------------------------------------------- two bone solve
    @staticmethod
    def solve_two_bone(S, H, L1, L2, pole):
        """Return the joint position for a 2 bone chain S->J->H."""
        S = Vector(S)
        H = Vector(H)
        d = H - S
        dist = d.length
        if dist < 1e-6:
            dist = 1e-6
            d = Vector((0.0, 0.0, -1.0))
        maxr = (L1 + L2) * 0.999
        minr = abs(L1 - L2) * 1.001 + 1e-5
        if dist > maxr:
            H = S + d.normalized() * maxr
            d = H - S
            dist = d.length
        elif dist < minr:
            H = S + d.normalized() * minr
            d = H - S
            dist = d.length
        axis = d / dist
        a = (L1 * L1 - L2 * L2 + dist * dist) / (2.0 * dist)
        h = math.sqrt(max(L1 * L1 - a * a, 0.0))
        p = Vector(pole)
        perp = p - axis * p.dot(axis)
        if perp.length < 1e-6:
            perp = Vector((1.0, 0.0, 0.0)) - axis * axis.x
        if perp.length < 1e-6:
            perp = Vector((0.0, 0.0, 1.0))
        perp.normalize()
        return S + axis * a + perp * h

    def aim_arm(self, side, hand_target, pole=(1.0, -0.1, -0.2)):
        """Place the hand on hand_target, elbow bent toward pole."""
        S = self.bone_pos('c_arm_fk.' + side)
        L1 = self.bone_len['c_arm_fk.' + side]
        L2 = (self.rest_pos['c_hand_fk.' + side] - self.rest_pos['c_forearm_fk.' + side]).length
        E = self.solve_two_bone(S, Vector(hand_target), L1, L2, Vector(pole))
        self.aim('c_arm_fk.' + side, E - S)
        self.aim('c_forearm_fk.' + side, Vector(hand_target) - E)

    def aim_foot(self, side, fd):
        """Orient the foot bone along fd.

        c_foot_fk is a horizontal 'flat foot' control: the deform foot bone
        (foot_fk) is its child, so the control has to be rotated by the same
        delta that is applied to the foot bone itself.
        """
        rest_c = self.rest_dir['c_foot_fk.' + side]
        rest_f = self.rest_dir['foot_fk.' + side]
        d = Vector(fd).normalized()
        D = rest_f.rotation_difference(d)
        self.aim('c_foot_fk.' + side, D @ rest_c)

    def aim_leg(self, side, ankle_target, pole=(0.0, -1.0, 0.1)):
        """Place the ankle on ankle_target, knee bent toward pole."""
        S = self.bone_pos('c_thigh_fk.' + side)
        L1 = self.bone_len['c_thigh_fk.' + side]
        L2 = (self.rest_pos['c_foot_fk.' + side] - self.rest_pos['c_leg_fk.' + side]).length
        E = self.solve_two_bone(S, Vector(ankle_target), L1, L2, Vector(pole))
        self.aim('c_thigh_fk.' + side, E - S)
        self.aim('c_leg_fk.' + side, Vector(ankle_target) - E)

    # ------------------------------------------------------------- keyframes
    def capture(self):
        out = {}
        for short in DRIVE:
            pb = self.arm.pose.bones.get(self.full(short))
            if pb is None:
                continue
            out[short] = (pb.location.copy(), pb.rotation_quaternion.copy(),
                          pb.scale.copy())
        return out

    def fcurves(self):
        ad = self.arm.animation_data
        if not ad or not ad.action:
            return []
        act = ad.action
        if hasattr(act, 'fcurves'):
            return list(act.fcurves)
        out = []
        slot = getattr(ad, 'action_slot', None)
        for layer in act.layers:
            for strip in layer.strips:
                cb = None
                if slot is not None:
                    try:
                        cb = strip.channelbag(slot)
                    except Exception:
                        cb = None
                if cb is not None:
                    out.extend(list(cb.fcurves))
                else:
                    for c in getattr(strip, 'channelbags', []):
                        out.extend(list(c.fcurves))
        return out

    def write_action(self, name, frames_data):
        """frames_data: list of {bone: (loc, quat, scale)} - one entry per frame."""
        ad = self.arm.animation_data
        if ad is None:
            ad = self.arm.animation_data_create()
        if ad.action is not None:
            ad.action = None
        for idx, data in enumerate(frames_data):
            f = idx + 1
            for short, (loc, quat, scl) in data.items():
                pb = self.arm.pose.bones[self.full(short)]
                pb.location = loc
                pb.rotation_quaternion = quat
                pb.scale = scl
                pb.keyframe_insert(data_path='location', frame=f)
                pb.keyframe_insert(data_path='rotation_quaternion', frame=f)
                pb.keyframe_insert(data_path='scale', frame=f)
        if ad.action is not None:
            ad.action.name = name
        return ad.action

    def set_interpolation(self, cyclic=False):
        for fc in self.fcurves():
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = 'AUTO'
                kp.handle_right_type = 'AUTO'
            if cyclic:
                try:
                    fc.use_cyclic = True
                except Exception:
                    pass
            fc.update()

    def build_clip(self, name, pose_frames, cyclic=False):
        """pose_frames: list of pose dicts, one per frame."""
        scene = bpy.context.scene
        scene.render.fps = FPS
        scene.render.fps_base = 1.0
        scene.frame_start = 1
        scene.frame_end = len(pose_frames)
        scene.frame_set(1)
        ad = self.arm.animation_data
        if ad is not None and ad.action is not None:
            ad.action = None
        for a in list(bpy.data.actions):
            if a.users == 0:
                bpy.data.actions.remove(a)
        data = []
        for pose in pose_frames:
            self.reset()
            self.apply_pose(pose)
            data.append(self.capture())
        self.write_action(name, data)
        self.set_interpolation(cyclic=cyclic)
        return data

    # -------------------------------------------------------------- exporting
    def export_fbx(self, path, all_bones=True):
        if not os.path.isdir(os.path.dirname(path)):
            os.makedirs(os.path.dirname(path))
        for o in bpy.context.view_layer.objects:
            try:
                o.select_set(False)
            except Exception:
                pass
        self.arm.select_set(True)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.export_scene.fbx(
            filepath=path,
            use_selection=True,
            object_types={'ARMATURE'},
            mesh_smooth_type='FACE',
            use_mesh_modifiers=True,
            add_leaf_bones=False,
            primary_bone_axis='Y',
            secondary_bone_axis='X',
            use_armature_deform_only=True,
            bake_anim=True,
            bake_anim_use_all_bones=all_bones,
            bake_anim_use_nla_strips=False,
            bake_anim_use_all_actions=False,
            bake_anim_force_startend_keying=True,
            bake_anim_step=1.0,
            apply_scale_options='FBX_SCALE_NONE',
            path_mode='COPY',
            embed_textures=False,
        )
        return os.path.getsize(path)

    # ------------------------------------------------------------- inspection
    def mesh_z_range(self):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        mw = self.body.matrix_world
        zs = [(mw @ v.co).z for v in me.vertices]
        lo, hi = min(zs), max(zs)
        ev.to_mesh_clear()
        return lo, hi

    def lowest_vertex(self):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        mw = self.body.matrix_world
        best = None
        bz = 1e9
        for v in me.vertices:
            p = mw @ v.co
            if p.z < bz:
                bz = p.z
                best = p
        ev.to_mesh_clear()
        return best, bz

    def mesh_bbox(self):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        mw = self.body.matrix_world
        pts = [mw @ v.co for v in me.vertices]
        ev.to_mesh_clear()
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        zs = [p.z for p in pts]
        return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
