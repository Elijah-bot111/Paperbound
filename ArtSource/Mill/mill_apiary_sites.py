"""北坡蜂场的原点与朝向。Blender、UE 与行走碰撞都使用同一套厘米坐标。"""
from math import cos, radians, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'TripoAssets'))
from mill_lane import ground

# 资产名、UE X/Y、朝向、外圈半径。将进蜂口转向三只蜂箱之间的空地与北山道。
sites = {
    'NorthHeatherSkep': (-240., 1460., -165., 47.),
    'NorthCedarSkep': (-458., 1408., -140., 47.),
    'NorthLacedSkep': (-423., 1640., 145., 49.),
}

def origin(name):
    x, y, _, _ = sites[name]
    return x, y, ground(x, y)

def soil(name, lx, ly):
    x, y, yaw, _ = sites[name]
    a = radians(yaw)
    return ground(x + lx*cos(a) - ly*sin(a), y + lx*sin(a) + ly*cos(a)) - ground(x, y)
