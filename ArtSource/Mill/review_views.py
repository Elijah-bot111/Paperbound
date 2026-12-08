"""匿名配对输出与三机位实机联系表。盲审工作图保存在 Saved，交付图保留方位。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
from random import SystemRandom
import json
p=Path(__file__).resolve().parents[2]; img=p/'Saved'/'MillTestUser'/'Saved'/'Review'; out=p/'实机截图'/'磨坊多机位';out.mkdir(parents=True,exist_ok=True)
ref=p/'美术预览';pair=[('正面',next(ref.glob('*.png')),'StoryCamera'),('侧面',next(ref.rglob('*侧视概念图.png')),'SideCamera'),('俯视',next(ref.rglob('*俯视概念图.png')),'PlanCamera')]
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
def thumb(path,w): 
    im=Image.open(path).convert('RGB');return ImageOps.fit(im,(w,round(w*9/16)),method=Image.Resampling.LANCZOS)
blind=Image.new('RGB',(2*640+16,3*391),(38,38,38));d=ImageDraw.Draw(blind);rng=SystemRandom();sequence=pair.copy();rng.shuffle(sequence);key={}
for i,(label,source,name) in enumerate(sequence):
    files=[source,img/(name+'.png')];rng.shuffle(files)
    for j,path in enumerate(files):
        code=chr(65+2*i+j);blind.paste(thumb(path,640),(j*656,391*i+28));d.text((j*656+5,391*i),code,font=font);key[code]=[label,'参考' if path==source else '实机']
blind.save(p/'Saved'/'MillBlind.jpg',quality=93);(p/'Saved'/'MillBlindKey.json').write_text(json.dumps(key,ensure_ascii=False),encoding='utf8')
sheet=Image.new('RGB',(2*820+28,3*504),(32,34,34));d=ImageDraw.Draw(sheet)
for i,(l,refp,n) in enumerate(pair):
    for j,(title,path) in enumerate([('原画',refp),('UE 实机',img/(n+'.png'))]):
        sheet.paste(thumb(path,820),(j*848,i*504+36));d.text((j*848+8,i*504+1),l+'  /  '+title,font=font,fill=(241,228,199))
    (out/(l+'实机.png')).write_bytes((img/(n+'.png')).read_bytes())
sheet.save(out/'原画与实机.jpg',quality=94)
sheet.thumbnail((1000,1000));sheet.save(p/'Saved'/'match_review.jpg',quality=92)
