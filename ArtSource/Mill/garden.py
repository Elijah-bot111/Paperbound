"""橡树、草甸、花卉和远景以稳定种子建模，树根与地面接触。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_mill import *
from botanical import oak_tree, flowers_and_grass
oak_tree()
shore=Model('RiverStones')
for i in range(205):
    x=R.uniform(-730,1600);y=creek(x)+R.choice((-1,1))*R.uniform(41,62);s=R.uniform(2,11)
    shore.oval((x,y,terrain(x,y)-1),(s*1.4,s,s*.68),R.choice(stone),9,5,False)
for x,y,s in [(-238,-296,27),(-100,-366,25),(-277,272,21),(86,-364,14),(142,-397,28),(600,-636,32),(562,-436,19),(731,340,24)]:
    shore.oval((x,y,terrain(x,y)-2),(s*1.35,s,s*.78),'9A8C80',12,6,False)
shore.finish()
flowers_and_grass()
sky=Model('PaintedHorizon')
# 一圈带渐变的天空，远山也有真实的起伏；在侧向镜头中始终封闭天际。
for j,(z1,z2,c) in enumerate([(-500,-100,'CAC7A7'),(-100,0,'E6D5AE'),(0,280,'F4DFBE'),(280,640,'EFDBCB'),(640,1300,'DFD7D7'),(1300,2300,'C7D7DF'),(2300,6600,'B3CEDD')]):
    # 下方节点颜色在 UE 材质中按世界高度连续过渡。
    for i in range(80):
        a=2*pi*i/80;b=2*pi*(i+1)/80;rr=6000
        sky.poly([(rr*cos(a),rr*sin(a),z1),(rr*cos(b),rr*sin(b),z1),(rr*cos(b),rr*sin(b),z2),(rr*cos(a),rr*sin(a),z2)],[(0,1,2,3)],c)
sky.poly([(6000*cos(i*2*pi/80),6000*sin(i*2*pi/80),6600) for i in range(80)],[tuple(range(80))],'B3CEDD')
sky.finish()
hills=Model('DistantHills')
for j,(depth,tint) in enumerate([(3400,'AEB8A1'),(2780,'96A794'),(2100,'879B7D')]):
    prev=None
    for i in range(105):
        y=-4800+95*i;z=95+74*j+100*sin(y*.0021+j*2)+59*sin(y*.0043+j)+23*cos(y*.009)
        new=[(depth,y,-70),(depth,y,z)]
        if prev:hills.poly(prev+new[::-1],[(0,1,2,3)],tint)
        prev=new
hills.finish()
# 窗台猫为蜷卧姿势，尾巴、爪子和耳朵保留明确轮廓。
cat=Model('SillCat',(-51,395,77))
cat.oval((0,0,11),(12,20,10),'C88947',16,8)
cat.oval((-4,-12,21),(10,10,10),'D49A54',16,8)
for side in (-1,1):
    cat.rings([(-4+side*5,-12,27,4.7,4),(-4+side*6,-12,34,1,.65)],'B67946',9)
    cat.oval((-12,-12+side*4,21),(1.5,1.5,1.1),'503F35',8,4)
    cat.oval((-7,side*6,4),(5.6,6,3.5),'ECBC7B')
for a in range(12):
    t=a*.18;cat.oval((-6-8*sin(t),13-12*(1-cos(t)),5),(4,5,4),'AD713E' if a%4<2 else 'D69C59',9,5)
cat.finish()
if __name__=='__main__':save()
