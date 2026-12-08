"""将绘本的草色、碎石笔触和黄昏云色用于地表与天幕。"""
from pathlib import Path
import sys, numpy as np
root=Path(__file__).resolve().parent;r=root.parent.parent
sys.path.insert(0,str(r/'Saved/MillWork/lib'))
from PIL import Image,ImageFilter
from scipy.ndimage import map_coordinates
rng=np.random.default_rng(127)
def noise(shape,n,m):
    a=Image.fromarray(np.uint8(np.clip(rng.normal(127,38,(n,m)),0,255)))
    return (np.asarray(a.resize((shape[1],shape[0]),Image.Resampling.BICUBIC),dtype='f')-127)/38
def smooth(v):
    v=np.clip(v,0,1);return v*v*(3-2*v)
def mix(a,b,t):return a+(b-a)*t[...,None]
def write(a,name):Image.fromarray(np.uint8(np.clip(a,0,255))).save(root/(name+'.jpg'),quality=94)

# 可环顾的云层纹理，只覆盖远处的天空。
h,w=768,4096
Y,X=np.mgrid[0:h,0:w].astype('f');yn=Y/h
sky=mix(np.array([134,135,185]),np.array([238,183,157]),smooth((yn-.13)/.9))
shape=np.zeros((h,w),dtype='f');dots=[]
for i in range(64):
    cx=rng.uniform(0,w);cy=rng.uniform(.26,.86)*h
    size=rng.uniform(20,57)*(1.25-cy/h*.48)
    for j in range(rng.integers(6,15)):
        x=cx+rng.normal(0,size*1.25);y=cy+rng.normal(0,size*.19)
        rx=rng.uniform(.55,1.35)*size;ry=rx*rng.uniform(.4,.75)
        for wrap in [-w,0,w]:
            xx=x+wrap;x0=max(0,int(xx-1.2*rx));x1=min(w,int(xx+1.2*rx)+1)
            y0=max(0,int(y-1.2*ry));y1=min(h,int(y+1.2*ry)+1)
            if x1<=x0 or y1<=y0:continue
            sl=np.s_[y0:y1,x0:x1];dist=((X[sl]-xx)/rx)**2+((Y[sl]-y)/ry)**2
            shape[sl]=np.maximum(shape[sl],np.clip(1.11-dist,0,1))
broad=noise((h,w),90,420);fleck=noise((h,w),280,1450)
cloud=smooth(shape*1.9+broad*.13+fleck*.035-.18)
edge=np.asarray(Image.fromarray(np.uint8(cloud*255)).filter(ImageFilter.GaussianBlur(6)),dtype='f')/255
rim=np.clip(edge-np.roll(edge,7,axis=0),0,1)
col=np.array([241,203,181])+broad[...,None]*4+rim[...,None]*np.array([19,22,13])
sky=mix(sky,col,cloud*(.67+.10*yn))
write(sky+fleck[...,None]*1.6,'T_DuskClouds')

# 多块无建筑、无树冠的草地局部交错采样，路面保留脚下的原画笔触。
h=w=2048;Y,X=np.mgrid[0:h,0:w].astype('f');x=-750+X*2750/(w-1);y=-1050+Y*2100/(h-1)
src=np.asarray(Image.open(next((r/'美术预览').rglob('*俯视概念图.png'))).convert('RGB').resize((800,450)),dtype='f')
base=np.asarray(Image.open(root/'T_MeadowField.jpg'),dtype='f')
detail=noise((h,w),99,110);broad=noise((h,w),33,39);splotch=noise((h,w),17,18)
def patch(box,s,dx,dy):
    x0,y0,x1,y1=box;ww=x1-x0;hh=y1-y0
    ax=ww-np.abs(np.mod(X*s+dx+detail*1.3,ww*2)-ww);ay=hh-np.abs(np.mod(Y*s+dy+detail*.9,hh*2)-hh)
    return src[np.int32(y0+ay),np.int32(x0+ax)]
grass=mix(patch((188,55,255,115),.72,12,81),patch((347,78,382,129),.54,55,51),smooth((broad+1)*.47))
grass=mix(grass,patch((434,163,498,196),.68,63,117),smooth(splotch*.55)*.76)
road=patch((392,390,452,442),.64,3,11)
py=8+130*np.sin((x+60)/280)+.1*x
d=np.abs(y-py)-(74+31*smooth((-x+150)/500))
d=np.minimum(d,np.abs(x-610-15*np.sin(y/70))-39+np.maximum(y-145,0)+np.maximum(-660-y,0))
d=np.minimum(d,np.abs(x-230-y*.37)-31+np.maximum(-y,0)+np.maximum(y-475,0))
d+=broad*3+detail*2
g=mix(base,grass,smooth((d+4)/27)*.77)
g=mix(g,road,smooth((-d+3)/18)*.48)
# 只在摄像机近区回填原画中能够辨认的路面纹理。
near=smooth((135-x)/200)*smooth((x+370)/85)*smooth((245-np.abs(y))/70)
old=np.asarray(Image.open(root.parent/'Mill/MeadowWash.png').convert('RGB'),dtype='f')
g=mix(g,old,near*.85)
write(g,'T_MeadowPainted')
# 在山坡上安排转弯和分岔，桥头的横路继续落在桥两端。
offset=130*np.sin((x-100)/220)*smooth((x-110)/240)
yy=Y+offset*(h-1)/2100
g=np.stack([map_coordinates(g[:,:,j],[yy,X],order=1,mode='reflect') for j in range(3)],axis=2)
ellipse=np.sqrt(((x-1190)/293)**2+((y-293)/370)**2)
ring=smooth((.095-np.abs(ellipse-1))/.07)
g=mix(g,road,ring*.83)
g=mix(g,g*np.array([.98,1.01,1.035]),smooth((y+1000)/700))
write(g,'T_MeadowLane')
