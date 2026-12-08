"""按地形种植弯曲的短麦垄和野花带。一次导出三个分区网格，避免给每株植物创建 Actor。"""
import math
import random
import sys
from pathlib import Path
import bpy

folder=Path(__file__).resolve().parent
sys.path[:0]=[str(folder),str(folder.parent/'TripoAssets'),str(folder.parents[1]/'Saved/MillWork/lib')]
from mill_lane import ground,grass_clearance,creek_profile,island_radius,building_margin
from mill_trees import groups
from scenic_fields_layout import gardens
from paint_field_botanics import build_atlas

out=folder/'Scenery'
out.mkdir(exist_ok=True)
build_atlas(out/'T_FieldBotanics.png')
far,near=groups()
trunks=[(tree[0],tree[1],tree[2]*20) for tree in (*far,*near)]
reserved=[(-240,1460,61),(-458,1408,61),(-423,1640,61),(-1182,1924,48),(2128,1231,52),(689,-777,52)]

def clear(x,y,width):
    if island_radius(x,y)>.94 or grass_clearance(x,y)<width*.55+12 or building_margin(x,y)<width+26:
        return False
    mid,bank,_=creek_profile(x)
    return abs(y-mid)>bank*1.13+width and all(math.hypot(x-a,y-b)>r+width*.55 for a,b,r in trunks+reserved)

for index,(name,(anchor,patches)) in enumerate(gardens.items()):
    rng=random.Random(18803+index*14)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    verts=[];faces=[];uvs=[];weights=[]
    origin_z=ground(*anchor)
    count=0
    def blade_card(x,y,h,w,az,cell):
        # 每张卡下缘随土面的横坡单独取高，顶端风权重最大。
        vs=len(verts);co=math.cos(az);si=math.sin(az)
        base=ground(x,y)-2.6
        for t in (0.,.50,1.):
            for side in (-.5,.5):
                px=x+co*w*side+4.2*t*t
                py=y+si*w*side+1.6*t*t
                height=(1-t)*(ground(px,py)-2.6)+t*base+h*t
                verts.append(((px-anchor[0])/100,-(py-anchor[1])/100,(height-origin_z)/100))
                weights.append(t*t)
                u=(cell%4+(0.016 if side<0 else .984))/4
                v=(1-cell//4+.015+t*.970)/2
                uvs.append((u,v))
        faces.extend([(vs,vs+1,vs+3,vs+2),(vs+2,vs+3,vs+5,vs+4)])
    for cx,cy,rx,ry,yaw in patches:
        ang=math.radians(yaw);co=math.cos(ang);si=math.sin(ang)
        grain=index==0
        row_gap=16 if grain else 23
        step=14 if grain else 19
        for row in range(-int(ry//row_gap),int(ry//row_gap)+1):
            for column in range(-int(rx//step),int(rx//step)+1):
                u=(column+rng.uniform(-.36,.36))*step
                v=(row+rng.uniform(-.22,.22))*row_gap+9*math.sin(u/110+row*.18)
                radius=(u/rx)**2+(v/ry)**2
                if radius>1+.09*math.sin(row*.55+column*.31):continue
                if rng.random()<(max(0.,radius-.74)*1.3 if grain else .12+.27*radius):continue
                x=cx+u*co-v*si;y=cy+u*si+v*co
                width=rng.uniform(27,42) if grain else rng.uniform(16,29)
                if not clear(x,y,width):continue
                if grain:
                    h=rng.uniform(43,64)
                    warm=math.sin(u/44+v/23)+.5*math.sin(u/19)
                    cell=rng.choice((0,0,1,2)) if warm>-.55 else rng.choice((1,2,3))
                    if rng.random()<.032:cell=rng.choice((4,5));h*=.86
                else:
                    h=rng.uniform(18,42)
                    mood=math.sin(u*.021)+math.sin(v*.037+index*.7)+rng.uniform(-.55,.55)
                    cell=(6 if mood<-.4 else 7 if mood<.5 else 4) if index==1 else (6 if mood<.25 else 5 if mood>.9 else 4)
                spin=rng.random()*math.tau
                blade_card(x,y,h,width,spin,cell)
                blade_card(x,y,h*rng.uniform(.83,.99),width*.81,spin+1.57,cell)
                count+=1
    assert count>90,(name,count)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    tex=mesh.uv_layers.new(name='Botanics')
    wind=mesh.color_attributes.new(name='Bend',type='BYTE_COLOR',domain='CORNER')
    for corner in mesh.loops:
        tex.data[corner.index].uv=uvs[corner.vertex_index]
        wind.data[corner.index].color=(weights[corner.vertex_index],0.,0.,1.)
    label='SM_'+name
    ob=bpy.data.objects.new(label,mesh);bpy.context.collection.objects.link(ob);ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=str(out/(label+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',colors_type='SRGB',add_leaf_bones=False,mesh_smooth_type='FACE')
    print('FIELD',name,'tufts',count,'quads',len(faces),flush=True)

