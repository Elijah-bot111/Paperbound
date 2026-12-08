"""原画材质采样本。房屋各表面依照实际厘米平铺，转动镜头时笔触留在物体上。"""
from pathlib import Path
from PIL import Image,ImageOps,ImageEnhance,ImageFilter
import numpy as np,json
root=Path(__file__).resolve().parent
b=Image.open(root.parent/'Bremen.png').convert('RGB').resize((880,495))
a=Image.open(root.parent/'Attic.png').convert('RGB').resize((700,394))
s=Image.open(root.parent/'Shop.png').convert('RGB').resize((700,394))
def tile(img,bounds):
    im=img.crop(bounds).resize((128,128),Image.Resampling.LANCZOS)
    out=Image.new('RGB',(256,256));out.paste(im,(0,0));out.paste(ImageOps.mirror(im),(128,0));out.paste(ImageOps.flip(out.crop((0,0,256,128))),(0,128));return out
patches=[tile(a,(443,20,493,34)),tile(b,(825,44,850,66)),tile(s,(471,30,496,53)),tile(b,(99,232,124,245)),tile(b,(836,177,855,205)),tile(b,(181,14,202,36)),tile(a,(326,173,347,184)),tile(b,(295,385,340,401))]
atlas=Image.new('RGB',(1024,512))
for i,im in enumerate(patches):atlas.paste(im,(i%4*256,i//4*256))
atlas.save(root/'BuildingStrokes.png')
palette=json.loads((root/'Palette.json').read_text());lookup=Image.new('RGB',(16,16))
types=[{'6A4939','A87148','CEAB73','AD845C','A16C46','966745','80664B','AF8457','B99164','B18A5D'},{'AC624B','B76951','C7835D','A55D4B','D49167','A5614E','A86553','AB6954','AF715B'},{'E8CF9D','A7846D'},{'9B9783','B1AA94','BAB398','8E9389','C3B49B','CEC3A8','9A8C80'},{'F4CA7F','F6C176','5E7874','718981'},{'788650','889653','9BA358','687C4B','AAB366','79944E'}]
for i,color in enumerate(palette):
    k=next((j for j,group in enumerate(types) if color in group),6)
    lookup.putpixel((i%16,i//16),(round((k+.5)*255/8),)*3)
lookup.resize((256,256),Image.Resampling.NEAREST).save(root/'BuildingTypes.png')
