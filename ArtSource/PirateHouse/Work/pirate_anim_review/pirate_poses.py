# -*- coding: utf-8 -*-
"""Pose library for the three Paperbound pirates.

Every clip is a list of frame specs.  A frame spec is a dict:
    traj : (dx,dy,dz)   vertical/horizontal offset of the ARP trajectory bone
    body : {bone: (rx,ry,rz,aim)}   spine / shoulder / root-master
    arms : {side: (hand_target, pole)}
    legs : {side: (ankle_target, pole, foot_dir)}
    head : {bone: (rx,ry,rz,aim)}
    post : {bone: (rx,ry,rz,aim)}   wrists / toes, applied last

Angles are degrees in armature space; positive X leans a spine forward,
positive Z turns the head to the character's left.
"""

import math
from functools import partial
from mathutils import Vector, Matrix
from math import radians

BODY_BONES = ['c_root_master.x', 'c_spine_01.x', 'c_spine_02.x', 'c_spine_03.x',
              'c_shoulder.l', 'c_shoulder.r']
HEAD_BONES = ['c_neck.x', 'c_head.x']


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector((lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)))


def vlerp_any(a, b, t):
    if isinstance(a, str) or isinstance(b, str):
        return a if t < 0.5 else b
    return vlerp(a, b, t)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _spec(v):
    """(rx,ry,rz) or (rx,ry,rz,aim) -> (rx,ry,rz,aim)."""
    if len(v) == 3:
        return (v[0], v[1], v[2], None)
    return v


def apply_frame(rig, spec):
    tr = spec.get('traj')
    legs = spec.get('legs', {})
    if tr:
        rig.translate('c_traj', tr)
        # the whole body shifted by tr[2]; compensate the armature-space
        # ankle targets so the feet stay on the floor
        legs = {}
        for side, (t, pole, fd) in spec.get('legs', {}).items():
            t = Vector(t)
            t.z -= tr[2]
            legs[side] = (t, pole, fd)
    for b in BODY_BONES:
        v = spec.get('body', {}).get(b)
        if not v:
            continue
        rx, ry, rz, aim = _spec(v)
        if aim is not None:
            rig.aim(b, aim)
        if rx or ry or rz:
            rig.rot(b, rx, ry, rz)
    for side, (target, pole) in spec.get('arms', {}).items():
        rig.aim_arm(side, target, pole)
    def _legs(legs):
        for side, (target, pole, fdir) in legs.items():
            rig.aim_leg(side, target, pole)
            if fdir is not None:
                if fdir == 'flat':
                    fd = rig.rest_dir['foot_fk.' + side]
                elif fdir == 'toeup':
                    fd = (Matrix.Rotation(radians(-45.0), 3, 'X') @ rig.rest_dir['foot_fk.' + side]).normalized()
                else:
                    fd = Vector(fdir)
                rig.aim_foot(side, fd)

    _legs(legs)
    # keep the feet on the floor: if a pose dips below z=0 raise the ankles
    for _ in range(6):
        lo, hi = rig.mesh_z_range()
        if lo >= -0.0005 or not legs:
            break
        fixed = {}
        for side, (t, pole, fd) in legs.items():
            t = Vector(t)
            t.z += (-lo + 0.0015)
            fixed[side] = (t, pole, fd)
        legs = fixed
        _legs(legs)
    for b in HEAD_BONES:
        v = spec.get('head', {}).get(b)
        if not v:
            continue
        rx, ry, rz, aim = _spec(v)
        if aim is not None:
            rig.aim(b, aim)
        if rx or ry or rz:
            rig.rot(b, rx, ry, rz)
    for b, v in spec.get('post', {}).items():
        rx, ry, rz, aim = _spec(v)
        if aim is not None:
            rig.aim(b, aim)
        if rx or ry or rz:
            rig.rot(b, rx, ry, rz)
    # last resort: the skinned mesh may never sink below the floor.  If the
    # ankle targets could not absorb the offset, lift the whole body instead.
    for _ in range(3):
        lo, hi = rig.mesh_z_range()
        if lo >= -0.0005:
            break
        dz = -lo - 0.0004
        tr = (0.0, 0.0, dz) if not tr else (tr[0], tr[1], tr[2] + dz)
        rig.translate('c_traj', tr)


# ---------------------------------------------------------------- helpers
def metrics(rig):
    R = rig.rest_pos
    return {
        'sh_l': R['c_arm_fk.l'], 'sh_r': R['c_arm_fk.r'],
        'el_l': R['c_forearm_fk.l'], 'el_r': R['c_forearm_fk.r'],
        'wr_l': R['c_hand_fk.l'], 'wr_r': R['c_hand_fk.r'],
        'hip_l': R['c_thigh_fk.l'], 'hip_r': R['c_thigh_fk.r'],
        'kn_l': R['c_leg_fk.l'], 'kn_r': R['c_leg_fk.r'],
        'an_l': R['c_foot_fk.l'], 'an_r': R['c_foot_fk.r'],
        'neck': R['c_neck.x'], 'head': R['c_head.x'],
        'sp1': R['c_spine_01.x'], 'sp2': R['c_spine_02.x'], 'sp3': R['c_spine_03.x'],
    }


def flat_foot(side_x):
    return (side_x * 0.16, -0.86, -0.49)


def toe_up(side_x):
    return (side_x * 0.10, -0.58, 0.81)


# --------------------------------------------------------- idle pose bases
# sampled from each character's idle clip at frame 1 so the startle clip
# really starts from that character's own idle pose.
IDLE_BASE = {
    'PirateChief': dict(sp=(-7.6, -5.1, 7.4), nk=(-9.0, 0.0), hd=(-5.0, 0.0), sh=0.0),
    'PirateCloak': dict(sp=(9.0, 11.0, 8.0), nk=(2.0, 0.0), hd=(-4.0, 0.0), sh=0.0),
    'PirateDwarf': dict(sp=(4.0, 5.0, 3.0), nk=(2.0, 0.0), hd=(2.0, 0.0), sh=0.0),
}


def idle_hands(rig, char):
    """Hand targets matching each character's idle clip."""
    M = metrics(rig)
    out = {}
    wr_l, wr_r = M['wr_l'], M['wr_r']
    if char == 'PirateChief':
        H = M['hip_l']
        for side, s in (('l', 1.0), ('r', -1.0)):
            out[side] = Vector((H.x * 1.42 * s, H.y - 0.055, H.z + 0.155))
    elif char == 'PirateCloak':
        hx = abs(wr_l.x) * 0.25
        out['l'] = Vector((hx, wr_l.y - 0.05, wr_l.z + 0.06))
        out['r'] = Vector((-hx, wr_r.y - 0.05, wr_r.z + 0.06))
    else:
        out['l'] = Vector((wr_l.x + 0.02, wr_l.y - 0.03, wr_l.z - 0.01))
        out['r'] = Vector((wr_r.x - 0.02, wr_r.y - 0.03, wr_r.z - 0.01))
    return out


# ------------------------------------------------------------------ CHIEF
def chief_idle(rig, n=60):
    """Arrogant: hands on hips, chest out, looking left and right."""
    M = metrics(rig)
    H = M['hip_l']
    arms = {}
    for side, s in (('l', 1.0), ('r', -1.0)):
        tgt = Vector((H.x * 1.42 * s, H.y - 0.055, H.z + 0.155))
        arms[side] = (tgt, Vector((s * 1.0, -0.15, -0.25)))
    out = []
    for f in range(1, n + 1):
        p = (f - 1) / float(n - 1)
        scan = math.sin(2.0 * math.pi * 2.0 * p)
        sway = math.sin(2.0 * math.pi * 2.0 * p + 0.9)
        puff = math.sin(2.0 * math.pi * 2.0 * p + 1.9)
        body = {
            'c_spine_01.x': (-9.0 + 1.5 * puff, 0.0, 2.0 * sway),
            'c_spine_02.x': (-6.0 + 1.0 * puff, 0.0, 1.5 * sway),
            'c_spine_03.x': (6.0 + 1.5 * puff, 0.0, 3.0 * sway),
            'c_shoulder.l': (0.0, -7.0, 3.0 * sway),
            'c_shoulder.r': (0.0, 7.0, 3.0 * sway),
        }
        head = {
            'c_neck.x': (-9.0, 0.0, 26.0 * scan),
            'c_head.x': (-5.0, 0.0, 32.0 * scan),
        }
        out.append({'body': body, 'head': head, 'arms': arms})
    return out


# ------------------------------------------------------------------ CLOAK
def cloak_idle(rig, n=60):
    """Sneaky: hunched, head darting around, rubbing hands together."""
    M = metrics(rig)
    out = []
    for f in range(1, n + 1):
        p = (f - 1) / float(n - 1)
        dart = math.sin(2.0 * math.pi * 3.0 * p)
        twitch = math.sin(2.0 * math.pi * 6.0 * p)
        rub = math.sin(2.0 * math.pi * 4.0 * p)
        # hunched shoulders, but the head stays up under the hood so the
        # scanning reads from a distance
        body = {
            'c_spine_01.x': (9.0, 0.0, 1.5 * twitch),
            'c_spine_02.x': (11.0, 0.0, 2.0 * twitch),
            'c_spine_03.x': (8.0, 0.0, 2.5 * twitch),
            'c_shoulder.l': (0.0, -9.0 - 2.0 * twitch, 0.0),
            'c_shoulder.r': (0.0, 9.0 + 2.0 * twitch, 0.0),
        }
        head = {
            'c_neck.x': (2.0, 0.0, 22.0 * dart),
            'c_head.x': (-4.0, 0.0, 28.0 * dart),
        }
        wr_l, wr_r = M['wr_l'], M['wr_r']
        hx = abs(wr_l.x) * 0.25
        hl = Vector((hx + 0.013 * rub, wr_l.y - 0.05, wr_l.z + 0.06 + 0.005 * twitch))
        hr = Vector((-hx + 0.013 * rub, wr_r.y - 0.05, wr_r.z + 0.06 - 0.005 * twitch))
        pole = Vector((0.0, 1.0, -0.35))
        arms = {'l': (hl, pole), 'r': (hr, pole)}
        # knees slightly bent, weight shifting
        ank_l = M['an_l'] + Vector((0.0, 0.018 + 0.010 * math.sin(2 * math.pi * 2 * p), 0.0))
        ank_r = M['an_r'] + Vector((0.0, 0.018 - 0.010 * math.sin(2 * math.pi * 2 * p), 0.0))
        legs = {
            'l': (ank_l, Vector((0.0, -1.0, 0.15)), 'flat'),
            'r': (ank_r, Vector((0.0, -1.0, 0.15)), 'flat'),
        }
        post = {
            'c_hand_fk.l': (0.0, 10.0 * rub, 0.0, None),
            'c_hand_fk.r': (0.0, -10.0 * rub, 0.0, None),
        }
        out.append({'body': body, 'head': head, 'arms': arms, 'legs': legs, 'post': post})
    return out


# ------------------------------------------------------------------ DWARF
def dwarf_idle(rig, n=60):
    """Restless: small hop, scratches his head, then stretches."""
    M = metrics(rig)
    sh_l, sh_r = M['sh_l'], M['sh_r']
    head_p = M['head']
    rest_wl, rest_wr = M['wr_l'], M['wr_r']
    ank_l, ank_r = M['an_l'], M['an_r']

    def state(traj, spine, neck, head, shrug, al, ar, ll, lr, wrist=0.0):
        return {'traj': (0.0, 0.0, traj), 'spine': spine, 'neck': neck, 'head': head,
                'shrug': shrug, 'al': al, 'ar': ar, 'll': ll, 'lr': lr, 'wrist': wrist}

    P_HIP = Vector((1.0, -0.15, -0.25))
    P_UP = Vector((0.0, 1.0, -0.35))
    P_FWD = Vector((0.0, -1.0, 0.15))

    def leg_flat(ank):
        return (ank, P_FWD, 'flat')

    base_hl = Vector((rest_wl.x + 0.02, rest_wl.y - 0.03, rest_wl.z - 0.01))
    base_hr = Vector((rest_wr.x - 0.02, rest_wr.y - 0.03, rest_wr.z - 0.01))
    hip_hl = Vector((M['hip_l'].x * 1.40, M['hip_l'].y - 0.05, M['hip_l'].z + 0.15))
    hip_hr = Vector((M['hip_r'].x * 1.40, M['hip_r'].y - 0.05, M['hip_r'].z + 0.15))

    states = [
        (0.00, state(0.000, (4, 5, 3), (2, 0), (2, 0), 2.0,
                     (base_hl, P_HIP), (base_hr, P_HIP),
                     leg_flat(ank_l), leg_flat(ank_r))),
        (0.12, state(-0.045, (11, 13, 9), (6, 0), (5, 0), 6.0,
                     (base_hl + Vector((0.0, -0.05, -0.05)), P_HIP),
                     (base_hr + Vector((0.0, -0.05, -0.05)), P_HIP),
                     leg_flat(ank_l), leg_flat(ank_r))),
        (0.24, state(0.032, (-3, -4, -3), (-4, 0), (-4, 0), -4.0,
                     (base_hl + Vector((0.0, 0.05, 0.07)), P_HIP),
                     (base_hr + Vector((0.0, 0.05, 0.07)), P_HIP),
                     (ank_l + Vector((0.0, -0.01, 0.015)), P_FWD, 'flat'),
                     (ank_r + Vector((0.0, -0.01, 0.015)), P_FWD, 'flat'))),
        (0.34, state(0.000, (4, 5, 3), (2, 0), (2, 0), 2.0,
                     (base_hl, P_HIP), (base_hr, P_HIP),
                     leg_flat(ank_l), leg_flat(ank_r))),
        (0.46, state(0.000, (6, 8, 5), (4, 0), (4, 0), 3.0,
                     (hip_hl, P_HIP),
                     (Vector((sh_r.x * 0.62, sh_r.y - 0.02, head_p.z + 0.06)), P_UP),
                     leg_flat(ank_l), leg_flat(ank_r))),
        (0.58, state(0.000, (6, 8, 5), (4, 0), (4, 0), 3.0,
                     (hip_hl, P_HIP),
                     (Vector((sh_r.x * 0.62, sh_r.y - 0.02, head_p.z + 0.06)), P_UP),
                     leg_flat(ank_l), leg_flat(ank_r))),
        (0.72, state(0.028, (-9, -11, -9), (-7, 0), (-7, 0), -6.0,
                     (Vector((sh_l.x * 0.80, sh_l.y - 0.10, sh_l.z + 0.25)), Vector((0.9, -0.2, -0.5))),
                     (Vector((sh_r.x * 0.80, sh_r.y - 0.10, sh_r.z + 0.25)), Vector((-0.9, -0.2, -0.5))),
                     leg_flat(ank_l), leg_flat(ank_r))),
        (0.86, state(0.028, (-9, -11, -9), (-7, 0), (-7, 0), -6.0,
                     (Vector((sh_l.x * 0.80, sh_l.y - 0.10, sh_l.z + 0.25)), Vector((0.9, -0.2, -0.5))),
                     (Vector((sh_r.x * 0.80, sh_r.y - 0.10, sh_r.z + 0.25)), Vector((-0.9, -0.2, -0.5))),
                     leg_flat(ank_l), leg_flat(ank_r))),
        (1.00, state(0.000, (4, 5, 3), (2, 0), (2, 0), 2.0,
                     (base_hl, P_HIP), (base_hr, P_HIP),
                     leg_flat(ank_l), leg_flat(ank_r))),
    ]

    def sample(p):
        for i in range(len(states) - 1):
            t0, s0 = states[i]
            t1, s1 = states[i + 1]
            if t0 <= p <= t1:
                u = smooth((p - t0) / max(1e-6, (t1 - t0)))
                out = {}
                out['traj'] = vlerp(s0['traj'], s1['traj'], u)
                out['spine'] = tuple(lerp(s0['spine'][k], s1['spine'][k], u) for k in range(3))
                out['neck'] = tuple(lerp(s0['neck'][k], s1['neck'][k], u) for k in range(2))
                out['head'] = tuple(lerp(s0['head'][k], s1['head'][k], u) for k in range(2))
                out['shrug'] = lerp(s0['shrug'], s1['shrug'], u)
                out['al'] = (vlerp(s0['al'][0], s1['al'][0], u),
                             vlerp(s0['al'][1], s1['al'][1], u))
                out['ar'] = (vlerp(s0['ar'][0], s1['ar'][0], u),
                             vlerp(s0['ar'][1], s1['ar'][1], u))
                out['ll'] = (vlerp(s0['ll'][0], s1['ll'][0], u),
                             vlerp(s0['ll'][1], s1['ll'][1], u),
                             vlerp_any(s0['ll'][2], s1['ll'][2], u))
                out['lr'] = (vlerp(s0['lr'][0], s1['lr'][0], u),
                             vlerp(s0['lr'][1], s1['lr'][1], u),
                             vlerp_any(s0['lr'][2], s1['lr'][2], u))
                out['wrist'] = lerp(s0['wrist'], s1['wrist'], u)
                return out
        return states[-1][1]

    out = []
    for f in range(1, n + 1):
        p = (f - 1) / float(n - 1)
        st = sample(p)
        body = {
            'c_spine_01.x': (st['spine'][0], 0.0, 0.0),
            'c_spine_02.x': (st['spine'][1], 0.0, 0.0),
            'c_spine_03.x': (st['spine'][2], 0.0, 0.0),
            'c_shoulder.l': (0.0, -st['shrug'], 0.0),
            'c_shoulder.r': (0.0, st['shrug'], 0.0),
        }
        head = {
            'c_neck.x': (st['neck'][0], 0.0, st['neck'][1]),
            'c_head.x': (st['head'][0], 0.0, st['head'][1]),
        }
        arms = {'l': st['al'], 'r': st['ar']}
        legs = {'l': st['ll'], 'r': st['lr']}
        post = {'c_hand_fk.r': (0.0, 26.0 * math.sin(2 * math.pi * 8 * p), 0.0, None)}
        out.append({'traj': st['traj'], 'body': body, 'head': head,
                    'arms': arms, 'legs': legs, 'post': post})
    return out


# ---------------------------------------------------------------- STARTLE
def startle(rig, n=24, vigor=1.0, char='PirateChief'):
    """Jump up in fright, arms flung up, recoil backwards, land ready to run."""
    M = metrics(rig)
    sh_l, sh_r = M['sh_l'], M['sh_r']
    ank_l, ank_r = M['an_l'], M['an_r']
    P_HIP = Vector((1.0, -0.15, -0.25))
    P_FWD = Vector((0.0, -1.0, 0.15))

    # frame 1 is the character's own idle pose, frame 24 is the first frame
    # of the run clip, so the two clips hand over cleanly
    base = IDLE_BASE.get(char, IDLE_BASE['PirateChief'])
    hands = idle_hands(rig, char)
    idle_hl, idle_hr = hands['l'], hands['r']
    up_l = Vector((sh_l.x * 0.70, sh_l.y - 0.10, sh_l.z + 0.25))
    up_r = Vector((sh_r.x * 0.70, sh_r.y - 0.10, sh_r.z + 0.25))
    tuck_l = Vector((sh_l.x * 0.84, sh_l.y - 0.13, sh_l.z + 0.05))
    tuck_r = Vector((sh_r.x * 0.84, sh_r.y - 0.13, sh_r.z + 0.05))
    run_hl = Vector((sh_l.x + 0.015, sh_l.y - 0.19, sh_l.z - 0.16))
    run_hr = Vector((sh_r.x - 0.015, sh_r.y + 0.11, sh_r.z - 0.126))

    key = [
        # 0.00 - the character's own idle pose
        (0.00, dict(traj=0.000, root=0.0, sp=base['sp'], nk=base['nk'], hd=base['hd'], sh=base['sh'],
                    hl=idle_hl, hr=idle_hr, anl=ank_l, anr=ank_r,
                    fl='flat', fr='flat')),
        # 0.09 - anticipation crouch, arms swing back
        (0.09, dict(traj=-0.018, root=-5.0, sp=(12, 14, 10), nk=(6, 0), hd=(6, 0), sh=9.0,
                    hl=idle_hl + Vector((0.0, -0.02, -0.02)), hr=idle_hr + Vector((0.0, -0.02, -0.02)),
                    anl=ank_l, anr=ank_r, fl='flat', fr='flat')),
        # 0.28 - launch, both arms flung up, feet leave the floor
        (0.28, dict(traj=0.048 * vigor, root=8.0, sp=(-5, -7, -5), nk=(-7, 0), hd=(-9, 0), sh=-9.0,
                    hl=up_l, hr=up_r,
                    anl=ank_l + Vector((0.0, -0.02, 0.03)), anr=ank_r + Vector((0.0, -0.02, 0.03)),
                    fl='toeup', fr='toeup')),
        # 0.42 - peak of the jump, stretched out
        (0.42, dict(traj=0.056 * vigor, root=10.0, sp=(-8, -10, -8), nk=(-11, 0), hd=(-13, 0), sh=-11.0,
                    hl=up_l + Vector((0.0, 0.0, 0.035)), hr=up_r + Vector((0.0, 0.0, 0.035)),
                    anl=ank_l + Vector((0.0, -0.02, 0.04)), anr=ank_r + Vector((0.0, -0.02, 0.04)),
                    fl='toeup', fr='toeup')),
        # 0.60 - recoil backwards, arms tuck in, chin snaps up
        (0.60, dict(traj=-0.012, root=-10.0, sp=(-10, -12, -8), nk=(-12, 0), hd=(-16, 0), sh=3.0,
                    hl=tuck_l, hr=tuck_r,
                    anl=ank_l + Vector((0.0, 0.012, 0.0)), anr=ank_r + Vector((0.0, 0.012, 0.0)),
                    fl='flat', fr='flat')),
        # 0.74 - recover forward, arms drop again
        (0.74, dict(traj=-0.040, root=-7.0, sp=(12, 14, 10), nk=(9, 0), hd=(7, 0), sh=9.0,
                    hl=idle_hl + Vector((0.0, -0.05, -0.03)), hr=idle_hr + Vector((0.0, -0.05, -0.03)),
                    anl=ank_l, anr=ank_r, fl='flat', fr='flat')),
        # 0.87 - settle towards the run stance
        (0.87, dict(traj=-0.018, root=9.0, sp=(7, 8, 6), nk=(10, 0), hd=(6, 0), sh=4.0,
                    hl=run_hl + Vector((0.0, 0.0, 0.05)), hr=run_hr + Vector((0.0, 0.0, 0.05)),
                    anl=ank_l + Vector((0.0, 0.10, 0.0)), anr=ank_r + Vector((0.0, -0.10, 0.0)),
                    fl='flat', fr='flat')),
        # 1.00 - exactly the first frame of the run clip
        (1.00, dict(traj=0.000, root=20.0, sp=(2, -4, 5), nk=(14, 0), hd=(8, 0), sh=4.0,
                    hl=run_hl, hr=run_hr,
                    anl=ank_l + Vector((0.0, 0.20, 0.0)), anr=ank_r + Vector((0.0, -0.20, 0.0)),
                    fl='flat', fr='flat')),
    ]

    def sample(p):
        for i in range(len(key) - 1):
            t0, s0 = key[i]
            t1, s1 = key[i + 1]
            if t0 <= p <= t1:
                u = smooth((p - t0) / max(1e-6, t1 - t0))
                d = {}
                d['traj'] = lerp(s0['traj'], s1['traj'], u)
                d['root'] = lerp(s0['root'], s1['root'], u)
                for k in ('sp', 'nk', 'hd'):
                    d[k] = tuple(lerp(s0[k][i2], s1[k][i2], u) for i2 in range(len(s0[k])))
                d['sh'] = lerp(s0['sh'], s1['sh'], u)
                for k in ('hl', 'hr', 'anl', 'anr'):
                    d[k] = vlerp(s0[k], s1[k], u)
                for k in ('fl', 'fr'):
                    d[k] = vlerp_any(s0[k], s1[k], u)
                return d
        return key[-1][1]

    out = []
    for f in range(1, n + 1):
        p = (f - 1) / float(n - 1)
        st = sample(p)
        body = {
            'c_root_master.x': (st['root'], 0.0, 0.0),
            'c_spine_01.x': (st['sp'][0], 0.0, 0.0),
            'c_spine_02.x': (st['sp'][1], 0.0, 0.0),
            'c_spine_03.x': (st['sp'][2], 0.0, 0.0),
            'c_shoulder.l': (0.0, -st['sh'], 0.0),
            'c_shoulder.r': (0.0, st['sh'], 0.0),
        }
        head = {
            'c_neck.x': (st['nk'][0], 0.0, st['nk'][1]),
            'c_head.x': (st['hd'][0], 0.0, st['hd'][1]),
        }
        arms = {'l': (st['hl'], P_HIP), 'r': (st['hr'], P_HIP)}
        legs = {
            'l': (st['anl'], P_FWD, st['fl']),
            'r': (st['anr'], P_FWD, st['fr']),
        }
        out.append({'traj': (0.0, 0.0, st['traj']), 'body': body, 'head': head,
                    'arms': arms, 'legs': legs})
    return out

# ------------------------------------------------------------------- RUN
def run(rig, n=21, lean=20.0, stride=0.20, lift=0.075, chaos=1.0):
    """Cartoon panic sprint in place: big strides, flailing arms."""
    M = metrics(rig)
    sh_l, sh_r = M['sh_l'], M['sh_r']
    ank_l, ank_r = M['an_l'], M['an_r']
    out = []
    for f in range(1, n + 1):
        p = (f - 1) / float(n - 1)
        ql = p
        qr = (p + 0.5) % 1.0

        def ankle(q, ank, sx):
            y = ank.y + stride * math.cos(2.0 * math.pi * q)
            z = ank.z + lift * max(0.0, math.sin(2.0 * math.pi * q))
            return Vector((ank.x, y, z)), max(0.0, math.sin(2.0 * math.pi * q))

        al, la = ankle(ql, ank_l, 1.0)
        ar, lb = ankle(qr, ank_r, -1.0)

        def fdir(fl, sx):
            a = vlerp(flat_foot(sx), toe_up(sx), fl)
            return a

        body = {
            'c_root_master.x': (lean + 2.0 * math.sin(2 * math.pi * 2 * p), 0.0,
                                5.0 * math.sin(2.0 * math.pi * p)),
            'c_spine_01.x': (2.0, 0.0, 0.0),
            'c_spine_02.x': (-4.0, 0.0, -7.0 * math.sin(2.0 * math.pi * p)),
            'c_spine_03.x': (5.0, 0.0, -5.0 * math.sin(2.0 * math.pi * p)),
            'c_shoulder.l': (0.0, -4.0, 0.0),
            'c_shoulder.r': (0.0, 4.0, 0.0),
        }
        head = {
            'c_neck.x': (14.0, 0.0, -9.0 * math.sin(2.0 * math.pi * p)),
            'c_head.x': (8.0, 0.0, 0.0),
        }
        hl = Vector((sh_l.x + 0.015, sh_l.y - 0.04 - 0.15 * math.cos(2 * math.pi * ql),
                     sh_l.z - 0.16 + 0.035 * math.sin(2 * math.pi * 2 * ql)))
        hr = Vector((sh_r.x - 0.015, sh_r.y - 0.04 - 0.15 * math.cos(2 * math.pi * qr),
                     sh_r.z - 0.16 + 0.035 * math.sin(2 * math.pi * 2 * qr + 1.3)))
        hl += Vector((0.02 * chaos * math.sin(2 * math.pi * 3 * p),
                      0.0, 0.02 * chaos * math.sin(2 * math.pi * 5 * p + 0.7)))
        hr += Vector((0.02 * chaos * math.sin(2 * math.pi * 3 * p + 2.1),
                      0.0, 0.02 * chaos * math.sin(2 * math.pi * 5 * p + 2.4)))
        P = Vector((1.0, -0.3, -0.2))
        arms = {'l': (hl, P), 'r': (hr, P)}
        PF = Vector((0.0, -1.0, 0.15))
        legs = {
            'l': (al, PF, fdir(la, 1.0)),
            'r': (ar, PF, fdir(lb, -1.0)),
        }
        post = {
            'c_toes_fk.l': (-18.0 * la, 0.0, 0.0, None),
            'c_toes_fk.r': (-18.0 * lb, 0.0, 0.0, None),
        }
        out.append({'body': body, 'head': head, 'arms': arms, 'legs': legs, 'post': post})
    return out


CLIPS = {
    'PirateChief': {'Idle': chief_idle, 'Startle': partial(startle, char='PirateChief'), 'Run': run},
    'PirateCloak': {'Idle': cloak_idle, 'Startle': partial(startle, char='PirateCloak'), 'Run': run},
    'PirateDwarf': {'Idle': dwarf_idle, 'Startle': partial(startle, char='PirateDwarf'), 'Run': run},
}

FRAMES = {'Idle': 60, 'Startle': 24, 'Run': 21}
