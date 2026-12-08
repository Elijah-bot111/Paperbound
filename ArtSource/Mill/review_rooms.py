from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
p=Path(__file__).resolve().parents[2]; folder=p/'实机截图'/'磨坊多机位';folder.mkdir(parents=True,exist_ok=True)
raw=p/'Saved'/'MillTestUser'/'Saved'/'Review';font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
sheet=Image.new('RGB',(4*520,2*332),(33,34,35));d=ImageDraw.Draw(sheet)
for i,(scene,name,title) in enumerate([(0,'Attic','阁楼'),(2,'Shop','鞋匠铺')]):
    for j,(label,path) in enumerate([('正面原画',p/'ArtSource'/(name+'.png'))]+[(l,raw/('Room%dView%d.png'%(scene,j))) for j,l in enumerate(['正面实机','斜侧实机','高机位实机'])]):
        d.text((520*j+5,332*i+3),title+'  /  '+label,font=font,fill=(239,225,193));sheet.paste(ImageOps.fit(Image.open(path).convert('RGB'),(520,293)),(520*j,332*i+33))
sheet.save(folder/'室内实机对照.jpg',quality=93)
sheet.thumbnail((1100,800));sheet.save(p/'Saved'/'rooms_review.jpg',quality=93)
