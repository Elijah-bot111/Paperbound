"""用调查道具的绘本颜料做西岸木作、编织物与衣料，按实际坡面生成承重点。"""
import math
from pathlib import Path
import random
import sys

folder = Path(__file__).resolve().parent
sys.path[:0] = [str(folder), str(folder.parent/'TripoAssets')]
from make_inquiry_props import Prop, wicker
from mill_lane import ground
from west_river_sites import sites

out = folder/'WestRiver'
out.mkdir(exist_ok=True)
tau = math.tau


def strip(p, points, width, mat):
    """在局部曲面上铺一条窄布带，保留沿边缘的小起伏。"""
    for a, b in zip(points, points[1:]):
        x,y,z=a; u,v,w=b
        p.face([(x-width/2,y,z),(x+width/2,y,z),(u+width/2,v,w),(u-width/2,v,w)], mat)


def flower_stall(z):
    p=Prop();rng=random.Random(94)
    # 西路的花摊面向北面小路。短篷带斜顶，两根细撑插入坡面。
    for x in (-47,47):
        for y in (-19,19):
            high=(113 if y<0 else 100)+.025*x
            p.stick((x,y,z(x,y)-3),(x+.55,y,high),2.4,'dark',1.7)
        p.stick((x,-20,113+.025*x),(x,22,100+.025*x),2.1,'plank',1.7,9)
        p.stick((x,-18,88),(x,-1,103),1.45,'oak',1.4,8)
    for y,h in ((-19,112),(20,99)):p.stick((-51,y,h-1.2),(51,y,h+1.2),2,'dark',1.8)
    def canopy(i,j):
        x=-55+i*6.1;y=-25+j*6.5
        h=115.8+.024*x-(y+19)*.33-.7*math.sin(i*.66)+.8*math.cos(i*1.22+j*.7)
        if j==8:h-=6.1+1.3*math.cos(i*1.15)
        return x,y,h
    for i in range(18):
        for j in range(8):
            col='linen' if i in (2,3,14,15) else ('moss' if i in (4,13) else 'teal')
            p.face([canopy(i,j),canopy(i+1,j),canopy(i+1,j+1),canopy(i,j+1)],col)
    # 阶梯花台在篷下提供两种高度，花头仍低于篷边。
    for x in (-36,36):
        for y in (-12,13):p.stick((x,y,z(x,y)-2.5),(x,y,39),2.5,'oak',2.25,9)
    for y in (-10,0,10):p.box(0,y,38,82,9.7,3.8,'plank')
    p.box(2,-10,41,71,12,7,'dark')
    for x,y,mat,h in ((-22,-9,'teal',18.5),(4,-8,'leather',15),(25,8,'linen',10.5)):
        foot=48 if y<0 else 41.8
        p.turn((x,y,foot),(x,y,foot+h),[(0,3.1),(.12,4.1),(.44,5.5),(.70,4.95),(.81,3.2),(.95,2.9),(1,3.7)],mat,18,False)
        p.turn((x,y,foot+h-.9),(x,y,foot+h-.6),[(0,2.9),(1,2.9)],'dark',15)
        for j in range(7 if x<20 else 5):
            a=tau*(j+.2)/7;rad=rng.uniform(3.9,9)
            tx=x+math.cos(a)*rad;ty=y+math.sin(a)*rad
            tip=foot+h+rng.uniform(7,15);bx=x+math.cos(a);by=y+math.sin(a)
            p.line([(bx,by,foot+h-1),(x*.4+tx*.6, y*.4+ty*.6,tip-5),(tx,ty,tip)],.36,'moss',5)
            p.ell((x+tx)*.5+1.3,(y+ty)*.5,tip-6.2,2,.69,.52,'moss',a,8)
            if x<0:
                for k in range(5):
                    b=tau*k/5+a
                    p.ell(tx+1.65*math.cos(b),ty+1.65*math.sin(b),tip+.36,1.6,.8,.56,'linen',b,8)
                p.ell(tx,ty,tip+.7,.94,.94,.49,'brass',steps=8)
            else:
                for k in range(3):
                    p.ell(tx+.50*math.cos(a+k*2),ty+.50*math.sin(a+k*2),tip+k*.95,1.5-k*.22,1.2-k*.16,1.32,'rose' if x<20 else 'brass',a,8)
    wicker(p,-58,9,z(-58,9)-1.5,13,11,16)
    for dx,dy in ((-44,4),(32,-4)):
        p.line([(dx,dy,110),(dx+1,dy+2,104),(dx-1,dy+3,100)],.48,'reed',6)
    return p


def jug(p,x,y,z,h):
    p.turn((x,y,z),(x,y,z+h),[(0,3),(.09,4.8),(.46,6.8),(.68,6.2),(.83,3.7),(.95,3.5),(1,4.25)],'teal',20,False)
    p.turn((x,y,z+h-1.5),(x,y,z+h-1.2),[(0,3.5),(1,3.45)],'dark',18)
    p.line([(x+3.2,y,z+.88*h),(x+6.9,y,z+.97*h),(x+9.0,y,z+.82*h),(x+8.5,y,z+.66*h),(x+5.9,y,z+.55*h)],1.15,'teal',8)
    p.turn((x,y,z+h*.70),(x,y,z+h*.735),[(0,6.08),(1,5.92)],'linen',20)


def wornstone(p,x,y,z,rx,ry,h,angle,seed):
    rng=random.Random(seed);outline=[]
    for i in range(9):
        a=tau*(i+rng.uniform(-.21,.21))/9
        u,v=rx*math.cos(a)*rng.uniform(.79,1),ry*math.sin(a)*rng.uniform(.80,1)
        outline.append((u*math.cos(angle)-v*math.sin(angle),u*math.sin(angle)+v*math.cos(angle),rng.uniform(-.5,.5)))
    rings=[[(x+dx*r,y+dy*r,z+dz+rz*h) for dx,dy,dz in outline] for r,rz in ((.89,-.45),(1,.18),(.88,.68),(.58,1))]
    p.joined(rings,'stone')


def tea_bench(z):
    p=Prop()
    seat=42+sum(z(x,y) for x in (-58,58) for y in (-13,13))/4
    for x in (-56,56):
        for y in (-13,13):p.stick((x+(2 if x>0 else -2),y+(1.8 if y>0 else -1.8),z(x,y)-3.3),(x,y,seat-3.3),3.7,'oak',3.6,11)
        p.stick((x,-18,seat-4),(x,18,seat-4),3.6,'dark')
        p.stick((x,13,seat-6),(x,21,seat+34),2.95,'oak',2.55)
        p.stick((x,13,seat-19),(x,16.8,seat+16),2.1,'plank',1.75)
    p.stick((-57,0,seat-14.8),(57,0,seat-14.8),2.7,'dark')
    for y in (-10,0,10):p.box(0,y,seat-4,139,9.75,4.9,'plank',1.1)
    for dz in (17,27):p.box(0,18.7+(dz-17)*.13,seat+dz,138,3.8,9,'oak',1.1)
    for x in (-56,56):
        for dz in (21,31):p.ell(x,17.1+(dz-21)*.13,seat+dz,1,.60,1,'brass',steps=10)
    # 披在椅边的毛毯沿靠背、坐面和前沿自然折叠，穿插细条与流苏。
    def fold(i,j):
        y,zz=[(16,25),(14,16),(12,4),(8,2.8),(-2,2.7),(-14,3.1),(-16.4,1),(-17.3,-7),(-17.8,-13)][j]
        return -50+5*i+.35*math.cos(j*.6+i*.4),y+.45*math.sin(i+j*.5),seat+zz+.87*math.cos(i*1.7+j*.28)
    for i in range(7):
        for j in range(8):p.face([fold(i,j),fold(i+1,j),fold(i+1,j+1),fold(i,j+1)], 'rose' if j in (1,6) else 'linen')
    for i in (1,5,6):strip(p,[(x,y-.27,z+.30) for x,y,z in [fold(i,j) for j in range(9)]],.94,'rose')
    for i in range(8):
        x,y,zz=fold(i,8);p.line([(x,y,zz),(x-.4,y-.1,zz-2.5),(x-.7,y-.4,zz-4.5)],.38,'linen',5)
    # 篮子落在椅旁的土地，茶壶和杯子各自落在椅面与木托盘。
    wicker(p,85,-2,z(85,-2)-1.3,14,11,16)
    p.box(36,-.5,seat+1,28,18,1.5,'dark',1.4)
    jug(p,40,0,seat+2.5,16.5)
    p.turn((27,-2.5,seat+2.5),(27,-2.5,seat+9.8),[(0,2.2),(.24,2.55),(.9,3.5),(1,3.55)],'rose',16,False)
    p.turn((27,-2.5,seat+8.85),(27,-2.5,seat+9.),[(0,3),(1,3)],'dark',16)
    return p


def net_rack(z):
    p=Prop()
    for side in (-1,1):
        x=side*46.;y=1.6*side
        p.stick((x,y,z(x,y)-3.4),(x+side*2,y+2,99+2*side),3.1,'dark',1.9,11)
        p.stick((x,y+22,z(x,y+22)-3),(x+side*1.5,y+2,76+2*side),2.8,'oak',1.9,10)
        for j in range(3):p.turn((x+side*1.6,y+2,83+side*2+j*1.5),(x+side*1.6,y+2,84+side*2+j*1.5),[(0,3),(1,3)],'reed',13)
    # 有松弛量的晒网。每根斜绳连续，边缘按菱形收针；正面看不遮住拱口。
    def knot(i,j):
        x=-44+i*5.5;f=i/16
        return x,1.7*math.sin(math.pi*f)+.55*math.sin(j*.49+i*.41)+j*.46,90+4*f-9*math.sin(math.pi*f)-j*4.9
    for sign in (-1,1):
        for start in range(-9,26,2):
            pts=[knot(start+j*sign,j) for j in range(10) if 0<=start+j*sign<=16]
            if len(pts)>1:p.line(pts,.40,'teal',5)
    for j,rad in ((0,.85),(9,.64)):
        p.line([knot(i,j) for i in range(17)],rad,'reed',7)
    for i in range(0,17,4):
        x,y,zz=knot(i,0);p.ell(x,y,zz+.2,1.8,1.0,1.3,'plank',steps=10)
        x,y,zz=knot(i,9);p.ell(x,y,zz-.8,1.1,1.0,1.52,'stone',steps=9)
    wicker(p,-61,-10,z(-61,-10)-1.3,15,10,16,False)
    # 渔线缠成扁平的盘，尾端从篮边探出。
    x,y=-65,12
    zz=z(x,y)+1.
    p.line([(x+(2+7.7*t)*math.cos(t*3.4*tau),y+(2+7.7*t)*math.sin(t*3.4*tau),zz) for t in [i/98 for i in range(99)]],.82,'reed',6)
    return p


def trail(z):
    p=Prop();rng=random.Random(630)
    # 只在三段草中偶露旧踏石，引向河岸；石边嵌进真实坡面，中央保留草色。
    for j,(x,y) in enumerate([(-64,153),(-29,100),(10,39),(34,-13),(70,-70),(101,-114),(129,-161)]):
        for k in range(1 if j in (1,3,6) else 2):
            tx=x+k*14+rng.uniform(-3,3);ty=y+k*7+rng.uniform(-4,4)
            wornstone(p,tx,ty,z(tx,ty)-.4,rng.uniform(7.5,13),rng.uniform(5,8.7),2.5,rng.uniform(-1,1),j*10+k)
    return p


for (_,asset,(cx,cy)),build in zip(sites,(flower_stall,tea_bench,net_rack,trail)):
    level=ground(cx,cy)
    build(lambda dx,dy:ground(cx+dx,cy+dy)-level).export(asset,out)
