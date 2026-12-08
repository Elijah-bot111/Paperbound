"""磨坊院落的道具位置。世界坐标以厘米表示，摆放与通行数据共享此处。"""
from math import cos,sin,radians
from mill_lane import ground
from mill_scale import east_site
from resting_seat_sites import resting_seats

sites={
    'FlourHandcart': (*east_site(1170,6),90),
    'MillerWeighbench': (*east_site(850,175),10),
    'DeliveryCask': (-150,420,-8),   # 挪到门房空地的左外侧，不再堵在门口
    **resting_seats,
}

def location(name):
    x,y,yaw=sites[name]
    return (x,y,ground(x,y))

def local_soil(name,x,y):
    cx,cy,yaw=sites[name]
    theta=radians(yaw);c,s=cos(theta),sin(theta)
    return ground(cx+c*x-s*y,cy+s*x+c*y)-ground(cx,cy)
