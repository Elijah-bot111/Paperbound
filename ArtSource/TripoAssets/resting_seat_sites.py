"""两张观景椅。原点在座面正下方，局部负 X 为入座后的朝向。"""
from math import cos, sin, radians

resting_seats = {
    'StreamRestSeat': (-410., -170., 90.),
    'ValleyRestSeat': (-1590., 1490., 152.),
}
feet = tuple((x, y) for x in (-16.5, 16.5) for y in (-48., 48.))

def world_xy(name, x, y):
    cx,cy,yaw=resting_seats[name]
    a=radians(yaw)
    return cx+cos(a)*x-sin(a)*y,cy+sin(a)*x+cos(a)*y
