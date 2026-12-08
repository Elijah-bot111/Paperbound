"""阿禾的单人绑定底模。各局部可独立替换，同一份关节标点用于验收动作。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_shapes import *
skin='E4AD87'; cheek='CB9478';coat='748669';edge='576E58';trim='94A382';hair='614738';gold='C9A363'
cap='4C5067';boots='70523F'; leather='9F6848'
bones={}
def joint(n,a,b,parent=None):bones[n]=(a,b,parent)
joint('pelvis',(0,0,43),(0,0,53));joint('spine',(0,0,53),(0,0,69),'pelvis')
joint('chest',(0,0,69),(0,0,82),'spine');joint('neck',(0,0,82),(0,0,90),'chest');joint('head',(0,0,90),(0,0,116),'neck')
for side,s in (('L',-1),('R',1)):
    a=(0,s*15,78);e=(.9,s*25,65);w=(2.1,s*33,53)
    joint('clavicle.'+side,(0,s*3,80),a,'chest');joint('upper_arm.'+side,a,e,'clavicle.'+side)
    joint('forearm.'+side,e,w,'upper_arm.'+side);joint('hand.'+side,w,(3,s*37,45),'forearm.'+side)
    hi=(0,s*8,46);k=(1.6,s*9,26);ank=(0,s*9,8)
    joint('thigh.'+side,hi,k,'pelvis');joint('shin.'+side,k,ank,'thigh.'+side);joint('foot.'+side,ank,(13,s*9,3),'shin.'+side)
# 为每个解剖区指定可接受变形的骨骼；袖口、靴底、帽子等硬质细节独立权重。
bindings={}
def part(name,weights):
    mesh=Model(name);bindings[name]=weights;return mesh
def zblend(z,stops):
    if z<=stops[0][0]:return {stops[0][1]:1}
    for (a,n),(b,m) in zip(stops,stops[1:]):
        if z<=b:
            t=(z-a)/(b-a);t=t*t*(3-2*t)
            return {n:1.0} if n==m else {n:1-t,m:t}
    return {stops[-1][1]:1}
def coat_weights(x,y,z):
    base=zblend(z,[(52,'pelvis'),(62,'spine'),(76,'chest')])
    if z>=54:return base
    # 大腿抬起时对应的前下摆随动；后片及腰线继续由骨盆承重。
    hem=max(0,min(1,(54-z)/14))
    front=max(0,min(1,(x+5)/12))
    side=max(0,min(1,(abs(y)+2)/8))
    blend=.87*hem*front*side
    return {'pelvis':1-blend,('thigh.L' if y<0 else 'thigh.R'):blend}
body=part('Ahe_Coat',coat_weights)
body.rings([(-1,0,z,rx,ry) for z,rx,ry in [(38,13.8,18),(39,14.5,18.8),(42,14.4,18.6),(49,13.3,17.5),(53,12.2,16),(60,11.9,15.3),(68,12,15.5),(73,12.7,16.4),(77,12.2,16.5),(80,10,13.8),(82,7.4,9)]],coat,32)
body.rings([(-1,0,39,14.6,18.9),(-1,0,40.2,14.6,18.9)],edge,32)
for s in (-1,1):
    body.poly([(9,s*9.3,80),(11,s*2,78),(10,s*6,70)],[(0,1,2)],trim)
    body.tube((10.2,s*11,57),(10.8,s*8,51),.7,.7,edge,7)
for z in (69,61,53,45):body.oval((11.7,0,z),(1.1,1.5,1.5),gold,10,5)
body.finish()
neck=part('Ahe_Neck','neck');neck.oval((0,0,84),(6,6.3,9),skin,18,8);neck.finish()
head=part('Ahe_Head','head')
head.rings([(x,0,z,rx,ry) for z,rx,ry,x in [(86,3,4,5),(87,7,8,4),(90,10.5,12,3),(94,12.7,14,2),(99,14.2,15,1),(105,14,15,0),(110,11,13,0),(114,6,8,0),(115,1,2,0)]],skin,32)
head.oval((15,0,97),(3.4,3.2,3.4),skin,18,8)
for s in (-1,1):
    head.oval((.5,s*14.3,97.7),(3.8,2.7,5.1),skin,16,8)
    head.oval((.8,s*16.5,98),(2.1,.65,3.1),cheek,12,7)
    head.oval((13.0,s*6,101),(1.6,2.9,3.1),'EAE0C5',18,9)
    head.oval((14.1,s*6.5,101.2),(1.15,1.95,2.5),'4B4036',16,8)
    head.oval((15.0,s*6.15,102.2),(.52,.68,.72),'FFF0D5',10,6)
    head.tube((13.7,s*3.8,105),(12,s*9.1,104.9),.78,1,hair,8)
head.tube((14,-2.7,93.3),(14,0,92.8),.38,.4,'A87361');head.tube((14,0,92.8),(14,2.7,93.3),.4,.38,'A87361');head.finish()
h=part('Ahe_CapHair','head')
h.oval((-3.5,0,104),(13.8,15.7,13.7),hair,24,10)
for i in range(22):
    a=.7+i*(2*pi-1.4)/21
    h.oval((12.4*cos(a)-1,14.4*sin(a),104.3+3.2*cos(a)+1.2*sin(i*2.1)),(3.6,3.7,5.5+.8*sin(i)),hair if i%3 else '795740',12,6,tilt=8*sin(i))
h.rings([(-1.6,0,108,15.2,16.7),(-2.2,0,109,17,17.8),(-3.1,0,112,18.4,18.7),(-4,0,117,18,17.5),(-4.4,0,121,14.5,14.7),(-4.2,0,124.2,8,8.4),(-4.2,0,125,.8,1)],cap,32)
h.oval((8.4,0,109.3),(13.7,16,1.75),'41465A',26,7,tilt=3)
for i in range(6):
    a=pi*i/3;h.tube((-4,0,125),(-4+14*cos(a),14*sin(a),121),.4,.48,'62667D',7)
    h.tube((-4+14*cos(a),14*sin(a),121),(-3+18*cos(a),18*sin(a),113),.48,.48,'62667D',7)
h.oval((-4,0,125.5),(2.1,2,1),cap);h.finish()
def lerp(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
for side,s in (('L',-1),('R',1)):
    upper='upper_arm.'+side;fore='forearm.'+side;hand='hand.'+side
    sleeve=part('Ahe_Sleeve_'+side,lambda x,y,z,side=side:zblend(z,[(55,'forearm.'+side),(74,'upper_arm.'+side)]))
    rings=[]
    for z,y,rad in [(52.2,33.3,3.8),(53,32.8,4.8),(56,31,4.9),(59,29.3,4.7),(62,27.1,4.5),(64.5,25,4.95),(66.2,24,5.3),(68.5,22.7,5.3),(72,20,5.8),(76,17.2,6.5),(78.3,15.5,6.3),(79.6,14.5,4.7)]:
        rings.append(((80-z)*.067,s*y,z,rad,rad))
    sleeve.oval((0,s*14.2,76.5),(5.7,5.8,5.9),coat,18,8);sleeve.rings(rings,coat,18);sleeve.rings([(2,s*32.7,53,4.95,4.95),(1.9,s*31.3,55.4,5,5)],trim,18);sleeve.finish()
    palm=part('Ahe_Hand_'+side,hand);palm.oval((2.3,s*34.4,50.2),(2.65,3.3,5.4),skin,16,8)
    for j in range(4):
        palm.oval((1.1+.65*j,s*(35.1+(j-1.5)*.96),46.9+.45*abs(j-1.6)),(1,1,2.6),skin,9,6)
    palm.oval((4.5,s*32,49.5),(1.7,1.8,3.2),skin,10,6,tilt=14);palm.finish()
    trou=part('Ahe_Trouser_'+side,lambda x,y,z,side=side:zblend(z,[(16,'shin.'+side),(35,'thigh.'+side),(43,'thigh.'+side),(55,'pelvis')]))
    trou.rings([(x,s*y,z,rx,ry) for z,x,y,rx,ry in [(12,0,9,5,5),(15,0,9,6,6),(19,.2,9,6.4,6),(23,1.2,9,6.4,5.9),(25,1.6,9,6.5,6),(27,1.5,9,6.8,6.3),(29,1.2,9,6.7,6.2),(34,0,8.8,7.2,6.6),(44,0,8.2,7.9,7.4),(50,0,8,6.9,6.9)]],'82745F',20);trou.finish()
    boot=part('Ahe_Boot_'+side,lambda x,y,z,side=side:zblend(z,[(4,'foot.'+side),(16,'shin.'+side)]))
    boot.rings([(x,s*9,z,rx,ry) for z,x,rx,ry in [(.4,3.8,9.7,6.4),(1.8,3.8,10,6.6),(3.4,4.1,10,6.5),(5.8,3.1,8.6,6.1),(8.3,.6,6.2,5.5),(12.5,0,5.6,5.4),(15,0,5.9,5.6)]],boots,22)
    boot.rings([(3.8,s*9,.3,9.9,6.6),(3.8,s*9,2.1,10.1,6.7)],'544437',22);boot.finish()
bag=part('Ahe_Satchel','pelvis')
bag.rings([(2,-16,z,rx,ry) for z,rx,ry in [(39,6,3),(40,9.4,4.1),(42,10,4.2),(53,10.2,4.5),(55,9.1,4.1)]],leather,20)
bag.oval((2,-19.6,52),(9.6,1.3,4.3),'AE7850',20,8);bag.box((3,-21.1,49),(3,1.2,3),gold);bag.finish()
strap=part('Ahe_BookStrap',lambda x,y,z:zblend(z,[(51,'pelvis'),(63,'spine'),(76,'chest')]))
for side,points in [('front',[(5,12,80),(10.8,9,75),(12.5,4,69),(12.6,-1,63),(11,-8,58),(7,-15,54)]),('back',[(-5,12,80),(-11,9,74),(-13,4,68),(-13,-2,62),(-12,-9,57),(-7,-15,54)])]:
    for a,b in zip(points,points[1:]):strap.poly([add(a,(0,-1.1,.65)),add(a,(0,1.1,-.65)),add(b,(0,1.1,-.65)),add(b,(0,-1.1,.65))],[(0,1,2,3)],leather)
strap.poly([(5,11,80.5),(5,13,79.5),(0,14,81.1),(-5,13,79.5),(-5,11,80.5),(0,11.8,81.9)],[(0,1,2,5),(2,3,4,5)],leather)
strap.finish()
if __name__=='__main__':
    dest=root.parent/'Characters'/'Ahe';dest.mkdir(parents=True,exist_ok=True)
    for obj in objects:
        obj.data.name=obj.name
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.shading.color_type='VERTEX';space.region_3d.view_distance=2.45;space.region_3d.view_location=(0,0,.68)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Ahe_Model.blend'))
