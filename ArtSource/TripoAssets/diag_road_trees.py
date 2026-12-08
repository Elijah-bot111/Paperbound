"""找出压在行走路线上的树：林斑/远橡（mill_trees.groups）与近景林带（make_forest 的植树点）都算一遍。"""
import sys, math, random
from pathlib import Path
art=Path(__file__).resolve().parent
sys.path.insert(0,str(art))
from mill_lane import grass_clearance, dry_site
import mill_trees

far_sites,copse_sites=mill_trees.groups()
rows=[]
for x,y,size,*rest in list(copse_sites)+list(far_sites):
    rows.append((grass_clearance(x,y),'copse',x,y,size))
def in_corridor(x,y): return 1600.<x<2110. and abs(y+150.)<140.
def off_road(x,y,size):
    need=15*size+32
    if grass_clearance(x,y)>=need and not in_corridor(x,y): return x,y
    for ring in range(1,45):
        steps=max(1,ring*7)
        for j in range(steps):
            theta=math.tau*j/steps
            nx,ny=dry_site(x+18*ring*math.cos(theta),y+18*ring*math.sin(theta),size*52+14)
            if grass_clearance(nx,ny)>=need and not in_corridor(nx,ny): return nx,ny
    return x,y
GROUPS={'Near':[(1470,-1320,7),(1820,-730,4),(1740,-364,3),(1890,850,5),(1540,1150,6)]}
rng=random.Random(228)
for cx,cy,count in GROUPS['Near']:
    for j in range(count):
        x=cx+rng.gauss(0,88);y=cy+rng.gauss(0,151);rng.uniform(0,math.tau)
        size=rng.uniform(1.35,2.55);x,y=dry_site(x,y,size*52+14) if x<2200 else (x,y)
        rng.uniform(-.055,.055);rng.uniform(.91,1.10);rng.uniform(.93,1.08)
        if in_corridor(x,y): continue
        ox,oy=x,y
        x,y=off_road(x,y,size)
        if (x,y)!=(ox,oy): print('ROADTREE 挪开 (%.0f,%.0f) -> (%.0f,%.0f) 挪动 %.0f'%(ox,oy,x,y,math.hypot(x-ox,y-oy)),flush=True)
        rows.append((grass_clearance(x,y),'near',x,y,size))
rows.sort()
print('ROADTREE 最靠近路面的 20 棵（余量<0 即压在路面上）',flush=True)
for c,kind,x,y,size in rows[:20]:
    print('ROADTREE kind=%-5s pos=(%.0f,%.0f) size=%.2f 路面余量=%.0f'%(kind,x,y,size,c),flush=True)
start=(-135.,-111.)
near=sorted(rows,key=lambda r:math.hypot(r[2]-start[0],r[3]-start[1]))[:12]
print('ROADTREE 起点附近 12 棵',flush=True)
for c,kind,x,y,size in near:
    print('ROADTREE kind=%-5s pos=(%.0f,%.0f) size=%.2f 距起点=%.0f 路面余量=%.0f'%(kind,x,y,size,math.hypot(x-start[0],y-start[1]),c),flush=True)
print('DIAG_ROAD_DONE',flush=True)
