"""把已批准的原画里可见的地面烘焙到俯视世界坐标。房屋、树冠、石桥及天空均排除。"""
from pathlib import Path
import sys,json,math
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'QA'/'mill-imaging'))
import cv2
root=Path(__file__).resolve().parent
def read(file):return np.asarray(Image.open(file).convert('RGB'))
src=read(root.parent/'Bremen.png'); H,W=src.shape[:2]
def polygon(points):
    mask=np.zeros((H,W),np.uint8)
    cv2.fillPoly(mask,[np.int32([(x*W/880,y*H/495) for x,y in points])],255)
    return mask
# 直接可见的泥路和草地，轮廓外用源图里的无花草土采样填补。
surface=polygon([(0,215),(70,223),(145,216),(185,227),(201,231),(212,295),(256,300),(287,289),(273,252),(284,220),(354,204),(414,183),(469,171),(544,172),(628,166),(697,179),(750,192),(709,217),(697,278),(685,346),(709,364),(786,382),(840,381),(879,393),(879,495),(0,495)])
for pts in [[(0,221),(148,214),(199,234),(197,260),(157,284),(57,303),(0,300)],[(0,284),(187,255),(166,286),(126,311),(59,331),(0,344)],[(0,402),(54,392),(127,424),(156,495),(0,495)],[(106,311),(167,302),(193,335),(167,354),(101,345)],[(682,425),(735,420),(760,445),(726,467),(681,456)]]:
    surface[polygon(pts)>0]=0
# 标明近景可单辨的花头；它们从底色移除，再以带茎叶的三维植株出现在同一位置。
flowers=[]
def heads(kind,coords):
    flowers.extend(dict(u=x/880,v=y/495,kind=kind,size=s) for x,y,s in coords)
heads('cream',[(30,362,4),(53,346,4),(66,343,4),(83,347,4),(83,376,3),(94,395,4),(82,397,4),(126,377,4),(140,380,3),(185,343,2),(196,340,2),(205,343,2),(211,339,2),(632,389,3),(645,391,3),(621,395,2),(644,413,3),(757,457,4),(773,448,5),(780,455,4),(767,439,4),(739,450,3)])
heads('gold',[(105,362,3),(115,367,4),(128,361,3),(120,373,4),(727,412,3),(735,408,2),(710,413,2)])
heads('spire',[(795,409,4),(805,417,4),(822,398,4),(835,412,4),(856,429,4),(875,411,4)])
mask=np.zeros((H,W),np.uint8)
for f in flowers:
    x,y=int(f['u']*W),int(f['v']*H);r=round(f['size']*W/880)
    cv2.ellipse(mask,(x,y),(r,r*3 if f['kind']=='spire' else r),0,0,360,255,-1)
src=cv2.inpaint(src,mask,4,cv2.INPAINT_TELEA)
(root/'FlowerAnchors.json').write_text(json.dumps(flowers,indent=1))
# 空间 UV 以厘米计；近处使用清晰的绘本笔触，远处用跨边界连续的地表采样。
N=2048
x,y=np.meshgrid(np.linspace(-750,2000,N,dtype='f'),np.linspace(-1050,1050,N,dtype='f'))
def stream(x):return -555+.055*x+31*np.sin(x/210)
def floor(x,y):return -23*(1-np.clip((abs(y-stream(x))-32)/28,0,1))+np.clip((x-385)/800,0,1)**2*(170+28*np.sin(y/320))+np.maximum(0,(abs(y)-680)/100)*10
z=floor(x,y)
s,c=np.sin(np.radians(7)),np.cos(np.radians(7));dx=x+840;dz=z-246
depth=dx*c-dz*s
u=(.5+y/(2*depth*np.tan(np.radians(29))))*W
v=(.5-(dx*s+dz*c)/(2*depth*np.tan(np.radians(29))*9/16))*H
def sample(im,a,b):return cv2.remap(im,a.astype('f'),b.astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
# 被遮挡部分只采样不含建筑及树冠的草地色块。镜面拼接避免重复边线。
from field_wash import field
base=field(x,y)
gate=np.clip(sample(cv2.GaussianBlur(surface,(0,0),3),u,v)/255,0,1)*((u>1)&(u<W-2)&(v>1)&(v<H-2))
out=sample(src,u,v)*gate[...,None]+base*(1-gate[...,None])
Image.fromarray(np.uint8(out)).save(root/'MeadowWash.png')
# 从独立树参考截取有真实叶缘的枝叶纹理，用在三维枝梢。透明角不参加阴影。
oak=read(root/'OakReference.png');oh,ow=oak.shape[:2]
card=oak[round(oh*.182):round(oh*.355),round(ow*.023):round(ow*.235)]
h,w=card.shape[:2];gy,gx=np.mgrid[:h,:w];hsv=cv2.cvtColor(card,cv2.COLOR_RGB2HSV)
rad=((gx-w*.52)/(w*.52))**2+((gy-h*.52)/(h*.52))**2
alpha=np.uint8(255*(hsv[:,:,1]>48)*np.clip((1-rad)*8,0,1))
Image.fromarray(np.dstack([card,alpha])).save(root/'OakSpray.png')
# 从原画的树干采样连续树皮纹理。
bark=src[int(H*.31):int(H*.48),int(W*.251):int(W*.286)]
Image.fromarray(np.vstack([np.hstack([bark,bark[:,::-1]]),np.hstack([bark[::-1],bark[::-1,::-1]])])).save(root/'OakBark.png')
print('Prepared',len(flowers),'foreground anchors and a 2048-squared terrain atlas.')