"""阁楼实体的水粉色板。木纹沿板材方向生长，灰泥、亚麻和远山各用自己的底色。"""
from math import cos,sin,tau
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

palette=['floorA','floorB','floorC','roof','beam','lightwood','lime','ochre','green',
         'linen','embroidery','brass','ceramic','iron','ivy','lavender']
outdoors=['sky','cloud','hill','hillFar','meadow','meadowSun','bark','pine','olive',
          'gold','leaf','tip','house','tile','window','sun']

def paint(path):
    tile=512
    y,x=np.mgrid[0:tile,0:tile]/tile
    rng=np.random.default_rng(93205)
    def fog(n,m=None):
        rand=Image.fromarray(rng.integers(0,256,(n,m or n),np.uint8))
        return (np.asarray(rand.resize((tile,tile),Image.Resampling.BICUBIC),float)/255-.5)
    def blend(lo,hi,t):
        a,b=np.array(list(bytes.fromhex(lo))),np.array(list(bytes.fromhex(hi)))
        return np.uint8(np.clip(a+(b-a)*np.clip(t,0,1)[:,:,None],0,255))
    surfaces=Image.new('RGB',(4*tile,4*tile))
    wood=[('805B49','C59978'),('8B6651','CDA480'),('805B47','BC8D6D'),('916E57','C59D7E'),
          ('65432F','A77A52'),('906442','C6A176')]
    for i,key in enumerate(palette):
        texture=.48+fog(10)*.20+fog(37)*.13+fog(93)*.09+rng.normal(0,.021,(tile,tile))
        if i<6:
            kx,ky=.28+.13*(i%4),.32+.09*(i%3)
            field=y+.010*np.sin(tau*(x*1.3+y*1.1)+i)+.007*np.sin(tau*(x*2.2+y*1.7)+i*.4)
            knot=np.exp(-((x-kx)/.21)**2-((y-ky)/.10)**2)
            field+=.089*knot+.0022*fog(7,18)
            phase=field*(48+4*i)
            texture+=.12*np.sin(tau*(field*4+.4*np.sin(x*5)))+.10*np.sin(tau*phase)
            texture-=.16*np.maximum(0,np.cos(tau*(phase*.62+.12*np.sin(x*12))))**17
            texture-=.20*knot*np.maximum(0,np.sin(np.sqrt(((x-kx)*31)**2+((y-ky)*95)**2)*2.6))
            texture+=.12*fog(32,4)
            im=Image.fromarray(blend(*wood[i],texture))
            pen=ImageDraw.Draw(im,'RGBA')
            for j in range(46):
                a,b=rng.uniform(-60,480),rng.uniform(0,512);ln=rng.uniform(12,110)
                pen.line([(a,b),(a+ln*.55,b+rng.uniform(-1.4,1.4)),(a+ln,b+rng.uniform(-1.9,1.9))],
                         fill=(80,51,36,36) if j%3 else (241,221,178,59),width=int(rng.choice([1,1,2])))
        elif key in ('lime','ochre'):
            colors=('D9B792','F3DFC4') if key=='lime' else ('BD9372','E2C09E')
            texture+=.24*fog(5)+.16*fog(74)+.05*np.sin(tau*(x*2+y))
            im=Image.fromarray(blend(*colors,texture))
            d=ImageDraw.Draw(im,'RGBA')
            for j in range(420):
                a,b=rng.integers(0,512,2);v=int(rng.integers(3,19))
                d.line((a,b,a+v,b-v//4),fill=(255,244,221,19),width=2)
        elif key in ('linen','embroidery'):
            texture+=.07*np.sin(x*tau*144)+.08*np.sin(y*tau*175)+.06*np.cos(tau*(y*3-x))
            im=Image.fromarray(blend('CEB99D','FAEED5',texture))
            if key=='embroidery':
                d=ImageDraw.Draw(im,'RGBA')
                for y0 in (413,421,487,493):d.line([(0,y0),(512,y0)],fill=(111,124,89,198),width=3)
                for yy in range(-25,530,51):
                    for xx in range(-16,545,62):
                        if yy<390:continue
                        d.arc((xx,yy,xx+53,yy+33),16,171,fill=(94,117,80,255),width=3)
                        for j in range(5):
                            ang=j*tau/5
                            a,b=xx+27+cos(ang)*5,yy+12+sin(ang)*5
                            d.ellipse((a-3,b-3,a+3,b+3),fill=(177,111,110,255))
                        d.ellipse((xx+25,yy+10,xx+29,yy+14),fill=(208,165,88,255))
        else:
            colors={'green':('5B7466','8B9C7B'),'brass':('967144','DAB576'),'ceramic':('557A78','A6B3A1'),
                    'iron':('4B4540','7B7063'),'ivy':('56664A','9DA167'),'lavender':('786B83','AF99B0')}
            texture+=.14*fog(7)+.06*np.sin(x*11+y*4)
            im=Image.fromarray(blend(*colors[key],texture))
        surfaces.paste(im,((i%4)*tile,i//4*tile))
    surfaces.save(path/'T_AtticPapers.png',optimize=True)
    landscape=Image.new('RGB',surfaces.size)
    pairs=[('ACC6D0','F9DFC1'),('DCDAEB','FBF1DC'),('819995','B8B9A3'),('95ADAF','C0C6BA'),
           ('8F9F7D','B8BB89'),('B6B27C','D2CB95'),('685748','92846B'),('607D73','89A192'),
           ('7B8D68','A6AA79'),('B1A46D','D5BD7F'),('678562','A3A977'),('A7AA76','CFBC84'),
           ('CDAF91','EFDBC1'),('A4826C','C39B7C'),('687E81','ADAC90'),('F3CD9A','FFF1C6')]
    for i,key in enumerate(outdoors):
        texture=(.12+.80*y+fog(12)*.075 if key=='sky' else .50+fog(6)*.32+fog(28)*.21+fog(86)*.1)
        im=Image.fromarray(blend(*pairs[i],texture))
        landscape.paste(im,(i%4*tile,i//4*tile))
    landscape.save(path/'T_AtticMeadows.png',optimize=True)
