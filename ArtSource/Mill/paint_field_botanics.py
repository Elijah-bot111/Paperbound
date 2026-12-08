"""生成正交取景的植物图集。每种茎、叶、花冠分别绘制，供材质取透明外轮廓。"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

def build_atlas(path):
    size = 512
    atlas = Image.new('RGBA', (size*4, size*2))
    for i in range(8):
        rng = random.Random(827+i*319)
        plant = Image.new('RGBA', (size,size))
        pen = ImageDraw.Draw(plant)
        def line(points,color,w):
            pen.line(points,fill=color,width=w,joint='curve')
        def petal(center,angle,length,width,color):
            x,y=center
            dx,dy=math.cos(angle),math.sin(angle)
            pts=[]
            for t,s in ((0,0),(.28,.78),(.70,1),(1,0),(.67,-.84),(.26,-.66)):
                pts.append((x+length*t*dx-width*s*dy,y+length*t*dy+width*s*dx))
            pen.polygon(pts,fill=color)
        grains=i<4
        for j in range(10 if grains else 8):
            bx=80+j*(350/(9 if grains else 7))+rng.uniform(-15,13)
            by=502-rng.uniform(0,20)
            top=rng.uniform(36,159)
            bend=rng.uniform(-55,41) + (15 if grains else 0)
            def stem(t):
                return (bx+bend*t*t+6*math.sin(3*t+j)*t,by+(top-by)*t)
            pts=[stem(k/12) for k in range(13)]
            shade=rng.choice(['#817547','#99884b','#8e8448']) if grains else rng.choice(['#596b43','#6b774f','#7b854e'])
            line(pts,shade,4 if grains else 5)
            for k in range(3):
                t=rng.uniform(.17,.74)
                x,y=stem(t)
                s=(-1 if (j+k)%2 else 1)
                ln=rng.uniform(22,49)
                pen.polygon([(x,y+2),(x+s*ln*.35,y-ln*.58),(x+s*ln,y-ln*.88),(x+s*ln*.38,y-ln*.12)],fill=rng.choice(['#939654','#a2a05f','#7d874b','#b1a16b']) if grains else rng.choice(['#627948','#798b5c','#899767']))
            x,y=pts[-1]
            if grains:
                golds=(['#b28a41','#c7a657','#debd72','#ecd393'] if i<2 else ['#9a854b','#b8a364','#cabc84','#dfcd91'])
                count=rng.randint(6,9)
                for k in range(count):
                    for s in (-1,1):
                        ox=x+(k/count)*8
                        oy=y-k*3
                        length=rng.uniform(11,18)*(1-.28*k/count)
                        a=-math.pi/2+s*rng.uniform(.30,.56)
                        petal((ox,oy),a,length,4.2,golds[(k+j+(s==1))%4])
                        tx,ty=ox+math.cos(a)*length,oy+math.sin(a)*length
                        line([(tx,ty),(tx+s*3.3,ty-rng.uniform(5,13))],golds[2],2)
            else:
                if i==4 or i==5:
                    palette=(['#7783ba','#9ca6d8','#7474b0','#8999ce'] if i==4 else ['#a66c71','#ce7c70','#e29982','#c96f60'])
                    n=9 if i==4 else 5
                    for k in range(n):
                        a=math.tau*k/n+.12*j
                        petal((x,y),a,rng.uniform(12,20),5 if i==4 else 10,palette[(k+j)%4])
                    pen.ellipse((x-3.5,y-3,x+4,y+4),fill='#64534c')
                else:
                    for k in range(6):
                        ox=x+rng.uniform(-12,12);oy=y+rng.uniform(-8,8)
                        line([(x,y+12),(ox,oy)],shade,2)
                        for q in range(6):
                            petal((ox,oy),math.tau*q/6,5.7,2.3,rng.choice(['#f0e4bf','#fff3d6','#e4d3aa'] if i==6 else ['#c9a4bb','#e0c0ce','#d9b4c9']))
                        pen.ellipse((ox-1.4,oy-1.3,ox+1.4,oy+1.3),fill='#caab65')
        # 给透明边缘向外延色，避免远处的 mip 把黑边混到花穗上。
        alpha = plant.getchannel('A')
        fringe = plant.convert('RGB').filter(ImageFilter.MaxFilter(9))
        fringe.putalpha(255)
        fringe.paste(plant,(0,0),alpha)
        fringe.putalpha(alpha)
        atlas.paste(fringe,((i%4)*size,(i//4)*size))
    atlas.save(path)

