from surface_bake import root,smooth
from PIL import Image
import numpy as np
# 三排错缝砂岩，明暗与石拱的赭褐色一致。一张图无缝铺在整个桥台上。
n=1024
y,x=(np.indices((n,n))+.5)/n
wave=lambda a,b,ph: np.sin(2*np.pi*(x*a+y*b)+ph)
w=.009*wave(5,3,2)+.004*wave(11,9,.6)+.003*wave(23,4,.8)
u=(x+.012*wave(3,2,1)+.003*wave(13,5,2))%1
v=(y+w)%1
row=np.floor(v*4).astype(int);local=v*4-row
s=u*3+(row%2)*.5+.12*np.sin(row*4)
col=np.floor(s).astype(int)%3;localx=s%1
distance=np.minimum(np.minimum(localx,1-localx)*32,np.minimum(local,1-local)*18)
rounded=(np.minimum(localx,1-localx)*32)**2+(np.minimum(local,1-local)*18)**2
distance-=np.maximum(0,1.4-np.sqrt(rounded))*.6
rng=np.random.default_rng(792)
shade=rng.uniform(-10,10,(4,3))[row,col]+3.4*wave(6,5,1)+2.8*wave(11,-2,2)+2.3*wave(20,9,3)+.9*wave(70,23,1)
noise=rng.normal(0,2.1,(n,n));tone=np.array([142.,116.,88.])+shade[...,None]*[1,.92,.82]+noise[...,None]
mortar=np.array([99.,84.,68.])+2.5*wave(7,4,2)[...,None]
edge=smooth((distance-.10)/.72)
rgb=mortar+(tone-mortar)*edge[...,None]
rgb+=((1-smooth((distance-.8)/1.6))*edge*np.sign(local-.5)*4)[...,None]
Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(root/'ArtSource/TripoAssets/T_BridgeFootStone.png')
