"""磨坊植树点。按实际树根半径避开道路、水面、建筑、长椅及其他树。"""
from functools import lru_cache
from mill_scale import grove_growth,foundations
from resting_seat_sites import resting_seats
from math import sin,cos,tau,hypot
from mill_lane import creek_profile,ground,grass_clearance,island_radius,dry_site,oak_position,oak_scale,rear_trees

copse=rear_trees+[(690,-840,3.4),(815,-1035,3.8),(1010,-708,2.9),(1450,-540,2.3),(1650,-430,2.1),(1560,640,3.1),(1690,940,3.8),(1400,910,3.4),(1040,870,2.6),(570,920,3.5),(225,945,3.8),(280,-950,3.3),(-50,-780,3.5),(-220,710,3.8),(1560,-1050,3.9),(1220,-930,3.3)]
# 疏密不同的小林斑沿外围新路分布，空出的坡面为视野留出缺口。
outer_groves=[(-2180,835,7),(-1620,1750,7),(-540,1945,4),(2350,1705,6),(2960,1150,6),(3010,200,5),
              (820,-2100,5),(-495,-2070,6),(-1030,-1450,5),(-2020,-62,3),(95,2075,4)]
import random
outer_rng=random.Random(3487)
for cx,cy,count in outer_groves:
    for j in range(count):
        angle=outer_rng.uniform(0,tau)
        radius=outer_rng.uniform(72,263)
        copse.append((cx+radius*cos(angle),cy+.74*radius*sin(angle),outer_rng.uniform(2.1,4.0)))
far=[(1536,-1030,2.62,0),(1460,-870,2.12,2),(1860,-605,2.73,1),(1705,725,2.98,2),(1420,842,1.96,1),(1632,1230,2.62,0)]
def fits(x,y,scale,placed):
    root=15*scale
    if island_radius(x,y)>.94 or grass_clearance(x,y)<root+32:return False
    if any(hypot(x-cx,y-cy)<root+112 for cx,cy,_ in resting_seats.values()):return False
    # 成年枝冠也须离开磨坊副屋的屋顶；只检查树根会让枝叶钻进屋檐。
    if hypot(max(abs(x-2316.)-230.,0.),max(abs(y+57.)-320.,0.))<scale*55+18:return False
    for ax,ay,w,h in [(x,y,w+12,h+20) for x,y,w,h,_ in foundations]+[(-1182,1924,42,32),(2128,1231,32,25),(689,-777,28,25)]:
        if hypot(max(abs(x-ax)-w,0),max(abs(y-ay)-h,0))<root+18:return False
    if any(hypot(x-px,y-py)<root+pr+34 for px,py,pr in placed):return False
    # 保留根盘，再额外检查一圈枝冠。弯曲河段按各采样点的真实河宽判断。
    z=ground(x,y)
    for j in range(16):
        dx,dy=cos(tau*j/16),sin(tau*j/16)
        sx,sy=x+dx*scale*36,y+dy*scale*36
        cy,w,_=creek_profile(sx)
        if abs(sy-cy)<w*1.12+8:return False
        if abs(ground(x+dx*root,y+dy*root)-z)>13:return False
    return True

@lru_cache(maxsize=1)
def groups():
    placed=[(oak_position[0],oak_position[1],15*max(oak_scale[:2]))]
    results=[]
    for group in (far,copse):
        sites=[]
        for item in group:
            ax,ay,size,*rest=item
            size*=grove_growth
            x0,y0=dry_site(ax,ay,size*49+16)
            scale=size*max(1.03,.86+.11*rest[0]) if rest else size
            found=False
            for ring in range(37):
                steps=max(1,ring*7)
                for j in range(steps):
                    theta=tau*j/steps
                    x=x0+18*ring*cos(theta);y=y0+18*ring*sin(theta)
                    if fits(x,y,scale,placed):
                        placed.append((x,y,15*scale));sites.append((x,y,size,*rest));found=True;break
                if found:break
            if not found:raise ValueError(f'没有安全植树点 {item}')
        results.append(tuple(sites))
    return tuple(results)
