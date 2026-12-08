"""烘一张覆盖整个地形的地表图。路宽和分岔由样条给定，保留磨坊门前的平台。"""
from pathlib import Path
import sys,numpy as np
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root));sys.path.insert(0,str(root.parent.parent/'Saved/MillWork/lib'))
from mill_lane import sample_lanes,rx,ry,x_min,x_max,y_min,y_max
from mill_scale import foundations
from PIL import Image
from scipy.spatial import cKDTree
W,H=4608,4032
x=np.linspace(x_min,x_max,W,dtype='f');y=np.linspace(y_min,y_max,H,dtype='f')
atlas=np.asarray(Image.open(next((root.parent.parent/'美术预览').rglob('*俯视概念图.png'))).convert('RGB').resize((800,450)),dtype='f')
meadow=np.asarray(Image.open(root.parent/'Foliage/MeadowGrass.png').convert('RGB').resize((768,768)),dtype='f')
noise=np.random.default_rng(36)
def field(n,m):
    img=Image.fromarray(np.uint8(np.clip(noise.normal(127,37,(n,m)),0,255)))
    return (np.asarray(img.resize((W,H),Image.Resampling.BICUBIC),dtype='f')-127)/37
damp=field(88,112);broad=field(28,39);micro=field(350,418)
im=np.empty((H+768,W,3),np.uint8)
def mix(a,b,w):return a+(b-a)*np.asarray(w)[...,None]
def sm(t):t=np.clip(t,0,1);return t*t*(3-2*t)
lines=[(cKDTree(v[:,:2]),v[:,2]) for v in sample_lanes(1.75)]
# 参考图里是压实的暖土路，扁平石块零散嵌在土里，只在路心成簇；不再是满铺的拼花。
gy,gx=np.mgrid[-80:101,-78:103]
sites=np.column_stack(((gx*1.92+(gy%2)*.9+noise.uniform(-1.1,1.1,gx.shape)).ravel(),
                       (gy*1.66+noise.uniform(-1.0,1.0,gy.shape)).ravel()))
palette=np.array([[178,146,130],[168,138,124],[184,152,136],[162,132,120],[172,142,128],[156,128,118],[176,148,134],[182,150,132]])
colors=palette[noise.choice(len(palette),len(sites))]
# 抽掉一半以上的石位，剩下的石块各自成椭圆形，边缘带棱角。
keep=noise.uniform(0,1,len(sites))>.50
sites=sites[keep];colors=colors[keep]
stone_tree=cKDTree(sites)
# 草甸里成片的雏菊、毛茛和羽扇豆画进地表，远处的花丛不需要立体模型。
from PIL import ImageDraw
flower_img=Image.new('RGBA',(W,H),(0,0,0,0));pen=ImageDraw.Draw(flower_img)
frng=np.random.default_rng(911);px_per_cm=(W-1)/(x_max-x_min)
flower_kinds=[((246,241,226),(240,196,84),.45),((242,204,86),(226,150,60),.30),((156,118,196),(120,86,160),.15),((232,166,176),(240,206,120),.10)]
for _ in range(640):
    cx=frng.uniform(x_min,x_max);cy=frng.uniform(y_min,y_max);rad=frng.uniform(45,210);count=int(frng.uniform(10,52))
    kind=flower_kinds[frng.choice(len(flower_kinds),p=[k[2] for k in flower_kinds])]
    for _ in range(count):
        a=frng.uniform(0,2*np.pi);d=rad*np.sqrt(frng.uniform(0,1))
        fx,fy=cx+d*np.cos(a),cy+d*np.sin(a);r=frng.uniform(2.6,4.6)*px_per_cm
        u0,v0=(fx-x_min)/(x_max-x_min)*(W-1),(fy-y_min)/(y_max-y_min)*(H-1)
        pen.ellipse([u0-r,v0-r,u0+r,v0+r],fill=kind[0]+(255,))
        pen.ellipse([u0-r*.38,v0-r*.38,u0+r*.38,v0+r*.38],fill=kind[1]+(255,))
for off in range(0,H,84):
    finish=min(off+84,H);X,Y=np.meshgrid(x,y[off:finish]);n=damp[off:finish];b=broad[off:finish];mi=micro[off:finish]
    def patch(box,sx,sy,rotation):
        x0,y0,x1,y1=box;ww=x1-x0;hh=y1-y0
        c,s=np.cos(rotation),np.sin(rotation)
        xx=(X*c-Y*s)*sx+n*2.2+b*7;yy=(Y*c+X*s)*sy+n*2+b*4
        xx=ww-np.abs(xx%(2*ww)-ww);yy=hh-np.abs(yy%(2*hh)-hh)
        return atlas[np.int32(y0+yy),np.int32(x0+xx)]
    old_grass=mix(patch((186,49,253,115),.56,.57,.36),patch((436,164,499,194),.47,.53,-.43),sm(b*.55+.48))
    def grass_sample(turn,scale):
        c,s=np.cos(turn),np.sin(turn)
        uu=np.mod(((X*c+Y*s)/scale+.11*np.sin(Y/153))*768,768).astype(int)
        vv=np.mod(((Y*c-X*s)/scale+.08*np.sin(X/135))*768,768).astype(int)
        return meadow[vv,uu]
    grass=mix(grass_sample(.31,92),grass_sample(-.72,137),sm(.50+b*.47))
    grass=mix(grass,grass_sample(1.34,226),sm(n*.35-.01)*.35)
    lum=grass[...,0]*.26+grass[...,1]*.59+grass[...,2]*.15
    grass=grass*.64+lum[...,None]*np.array([.37,.37,.39])+np.array([19,20,18])
    grass=mix(grass,old_grass,.13)+b[...,None]*np.array([4.,4.,2.])
    # 黄昏草色：整体向暖黄绿偏移，坡面按大尺度噪声在鲜绿与干黄之间变化。
    grass=grass*np.array([1.03,.93,.86])+np.array([4.,2.,1.])
    grass=mix(grass,grass*np.array([1.06,.98,.80]),sm(b*.62+.38)*.40)
    shade=np.exp(-((X-180)/165)**2-((Y+298)/160)**2)
    grass=grass*(1.-shade[...,None]*.10)
    angle=np.arctan2((Y-25)/ry,(X-450)/rx)
    rim=.974+.018*np.sin(3*angle+.6)+.012*np.sin(7*angle-.45)+.008*np.cos(11*angle+.8)
    radius=(((X-450)/rx)**4+((Y-25)/ry)**4)**.25/rim
    humus=np.maximum.reduce([np.exp(-((X-cx)/rx)**2-((Y-cy)/ry)**2) for cx,cy,rx,ry in ((180,-298,158,133),(-685,724,230,115),(62,1120,260,200),(1430,955,225,150))])
    litter=np.array([123,106,74])+n[...,None]*8+b[...,None]*7+mi[...,None]*6
    grass=mix(grass,litter,sm(humus*.83+.12*n-.18))
    grass+=b[...,None]*np.array([6.,6.,1.])

    xy=np.column_stack([X.ravel(),Y.ravel()]);dist=np.full(X.shape,1e6,dtype='f')
    for tree,radii in lines:
        d,i=tree.query(xy,distance_upper_bound=210.,workers=4)
        dist=np.minimum(dist,(d-radii[np.minimum(i,len(radii)-1)]).reshape(X.shape))
    # 略带铲痕的泥土从石缝一直露到两侧路肩，避免规则的瓷砖边和重复阴影。
    # 步道边的草由矮小的橄榄绿过渡到浅麦色；岸边保留湿绿，坡顶留出阳光。
    worn=1-sm((np.maximum(0,dist)+n*4)/48)
    grass=mix(grass,grass*.79+np.array([38.,29.,16.]),worn*.75)
    soil=np.array([205,148,126])+n[...,None]*5+b[...,None]*5+mi[...,None]*3
    soil=soil+np.where(mi[...,None]>1.5,np.array([14.,12.,10.]),0.)-np.where(mi[...,None]<-1.6,np.array([16.,14.,12.]),0.)
    # 铺石间的小缝露出压实泥土，屋檐覆盖的地面不使用草皮。
    built=np.ones(X.shape,dtype='f')
    for cx,cy,hx,hy,ang in foundations:
        c,s=np.cos(np.deg2rad(ang)),np.sin(np.deg2rad(ang))
        dx,dy=X-cx,Y-cy
        footprint=np.maximum(np.abs(c*dx+s*dy)-hx,np.abs(-s*dx+c*dy)-hy)
        grass=mix(grass,soil,1-sm((footprint+3+n*2)/18));built=np.minimum(built,sm((footprint+3+n*2)/18))
    near=dist<14
    px=X[near]/24+n[near]*.065+b[near]*.45
    py=Y[near]/28+mi[near]*.025+np.sin(X[near]/117)*.18+n[near]*.40
    dd,idx=stone_tree.query(np.column_stack([px,py]),k=1)
    rx_=sites[idx,0]-px;ry_=sites[idx,1]-py
    phase=idx*2.399963
    squash=.58+.34*np.abs(np.sin(idx*12.9898))
    u_=rx_*np.cos(phase)+ry_*np.sin(phase);v_=-rx_*np.sin(phase)+ry_*np.cos(phase)
    ang=np.arctan2(v_,u_)
    rad=.98*(1+.15*np.sin(3*ang+phase)+.09*np.sin(5*ang-phase))
    lim=rad+n[near]*.05+mi[near]*.03
    shape=np.sqrt(u_*u_+(v_*squash)**2)
    paved=(1-sm((shape-lim)/.09))*sm((-dist[near]+n[near]*4+mi[near]*1.5)/13)
    stone=colors[idx]+n[near,None]*3+mi[near,None]*4+b[near,None]*3
    # 石缘压暗、迎光一侧提亮，石块才有厚度。
    rim=sm((shape-(lim-.15))/.15)
    stone=stone-rim[:,None]*np.array([30.,32.,30.])
    stone=stone+(np.clip(-u_*.7+v_*.7,-1,1)*(1-rim)*9)[:,None]
    # 石板改由 lane_paving.py 的真实几何铺在路面上，贴图里不再画石块，避免画一层再叠一层。
    edge=sm((6-dist+n*3+mi*2)/14)
    result=mix(grass,soil,edge*(1-sm((radius-.83+n*.009)/.12)))
    shore=np.abs(Y+555-.055*X-31*np.sin(X/210)+200*np.maximum(0,1-((X-170)/420)**2)**2+1060*sm((X-1000)/1100))
    width=153+16*np.sin(X/189)+8*np.sin(X/81)
    wet=1-sm((shore-width*.80+n*1.7)/(width*.52))
    gravel=np.array([119,108,91])+b[...,None]*5+n[...,None]*5+mi[...,None]*4
    result=mix(result,gravel,wet)
    # 露岩在未到崖边时便开始，局部草舌与湿泥可延至边缘，避免等宽镶边。
    ledge=sm((radius-.887+n*.018+.021*np.sin(angle*9)+.015*b)/.11)
    rock=np.array([143.,125.,103.])+b[...,None]*6+n[...,None]*7+mi[...,None]*6
    result=mix(result,rock,ledge*(1-wet*.70))
    keep=(1-edge*(1-sm((radius-.83+n*.009)/.12)))*(1-wet)*(1-ledge)*built
    fl=np.asarray(flower_img.crop((0,off,W,finish)),dtype='f')
    fa=fl[...,3:4]/255.*keep[...,None]*.92
    result=result*(1-fa)+fl[...,:3]*fa
    im[off:finish]=np.uint8(np.clip(result+mi[...,None]*1.8,0,255))
# 图集下段是崖壁。斜向裂隙和成片露出的石面延续崖顶岩色。
U,V=np.meshgrid(np.linspace(0,1,W,dtype='f'),np.linspace(0,1,768,dtype='f'))
def stone_field(a,h):
    tile=Image.fromarray(np.uint8(noise.normal(128,36,(h,a)).clip(0,255)))
    return (np.asarray(tile.resize((W,768),Image.Resampling.BICUBIC),dtype='f')-128)/36
macro=stone_field(58,9);grain=stone_field(580,112)
strata=V*36 + .94*np.sin(U*2*np.pi*7)+macro*.55
fissure=np.maximum(0,1-np.abs((strata+.5)%1-.5)*11)
weather=np.array([142.,125.,104.])+macro[...,None]*9+grain[...,None]*4
weather-=fissure[...,None]*(3+V[...,None]*6)
weather+=V[...,None]*np.array([-26,-21,-8])
im[H:]=np.uint8(weather.clip(0,255))
Image.fromarray(im).save(root/'T_MillRoadSurface.jpg',quality=95)
