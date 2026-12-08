"""阿禾的马鞍包，由封闭包体、翻盖、缝边和搭扣组成，所有部件跟随同一组骨权。"""
import math,bpy,bmesh,numpy as np
from mathutils import Vector
from PIL import Image
def add_satchel(owner,texture):
    # 图集下方保留区用于皮面、翻盖、边油、黄铜和缝线，正面和侧面连续采样。
    palette=[(130,71,46),(161,91,55),(96,55,39),(175,137,77),(198,155,108)]
    tile=256;Y,X=np.indices((tile,tile));rng=np.random.default_rng(74)
    for i,base in enumerate(palette):
        grain=rng.normal(0,1.55,(tile,tile))+1.15*np.sin(X*.15+Y*.27)+1.6*np.sin(X*.035+np.sin(Y*.04))
        tex=np.clip(np.array(base)+grain[...,None],0,255).astype('uint8')
        texture.paste(Image.fromarray(tex),(i*tile,1280))
    verts=[];faces=[];kinds=[];local=[]
    def point(u,v,z):
        # 贴合外套腰部的弧度，两头顺着胯侧向内收，底口比肩带接口稍宽。
        v-=.032+.022*min(1.,abs(u)/.10)**2+.008*max(0.,min(1.,(z-.42)/.16))
        x=.098-.52*u+.854*v;y=.120+.854*u+.52*v
        return (y,-x,z)
    def vertex(u,v,z):
        verts.append(point(u,v,z));local.append((u,v,z));return len(verts)-1
    def face(indices,k):faces.append(indices);kinds.append(k)
    def shell(rings,kind,power=.53):
        n=32;rows=[]
        for z,width,depth,offset in rings:
            row=[]
            for j in range(n):
                a=j*2*math.pi/n;u=math.copysign(abs(math.cos(a))**power,math.cos(a))*width
                v=math.copysign(abs(math.sin(a))**power,math.sin(a))*depth+offset
                row.append(vertex(u,v,z))
            rows.append(row)
        for a,b in zip(rows,rows[1:]):
            for j in range(n):face((a[j],a[(j+1)%n],b[(j+1)%n],b[j]),kind)
        face(tuple(reversed(rows[0])),kind);face(rows[-1],kind)
    shell([(.378,.071,.022,.032),(.384,.087,.032,.033),(.399,.095,.036,.034),(.521,.097,.036,.034),(.556,.096,.031,.031),(.574,.089,.025,.029)],0)
    # 翻盖包住袋口，再沿前壁弯下。两侧收圆，中间下垂留出搭扣。
    n=24;rows=[]
    for f,v,z in [(0,-.003,.553),(0,-.006,.575),(0,.004,.590),(0,.028,.593),(0,.053,.589),(0,.067,.58),(0,.073,.56),(.38,.076,.54),(1,.077,.50)]:
        row=[]
        for i in range(n+1):
            a=2*i/n-1;row.append(vertex(a*(.096-.007*f),v-.008*abs(a)**5,z+f*.020*abs(a)**2.5))
        rows.append(row)
    for a,b in zip(rows,rows[1:]):
        for j in range(n):face((a[j],a[j+1],b[j+1],b[j]),1)
    def thread(path,radius,kind,sides=7):
        rings=[]
        for i,(u,v,z) in enumerate(path):
            p=Vector((u,v,z));axis=(Vector(path[min(len(path)-1,i+1)])-Vector(path[max(0,i-1)])).normalized()
            cross=axis.cross(Vector((0,1,0)) if abs(axis.y)<.85 else Vector((1,0,0))).normalized();other=axis.cross(cross);row=[]
            for j in range(sides):
                t=j*2*math.pi/sides;q=p+radius*(cross*math.cos(t)+other*math.sin(t));row.append(vertex(*q))
            rings.append(row)
        for a,b in zip(rings,rings[1:]):
            for j in range(sides):face((a[j],a[(j+1)%sides],b[(j+1)%sides],b[j]),kind)
        face(tuple(reversed(rings[0])),kind);face(rings[-1],kind)
    path=[(u*.089,.077-.008*abs(u)**5,.50+.020*abs(u)**2.5) for u in np.linspace(-1,1,37)]
    thread(path,.0025,2)
    for i in range(1,len(path)-1,2):
        thread([(u,v+.0005,z+.005) for u,v,z in path[i:i+2]],.00085,4,5)
    # 小皮舌在包盖上铆牢，下端穿过贴合袋身的黄铜环。
    shell([(.467,.007,.002,.074),(.472,.011,.0025,.075),(.522,.010,.0025,.078),(.526,.008,.002,.078)],2)
    loop=[(.012*math.copysign(abs(math.cos(t))**.60,math.cos(t)),.079,.483+.009*math.copysign(abs(math.sin(t))**.65,math.sin(t))) for t in np.linspace(0,2*math.pi,25)]
    thread(loop,.0022,3,8)
    # 靠胸前的带头由衣服上已有的斜带延续到包侧，另一侧缝入后耳。
    for sign in (-1,1):
        # 扁皮带沿袋耳转到衣身，末端压进斜挎带，避免单根绳头停在空气中。
        pairs=[]
        route=[(.088,.023,.547),(.095,.019,.563),(.094,.012,.579),(.085,.001,.585)]
        for u,v,z in route:
            pairs.append([vertex(sign*u+du,v+dv,z) for du,dv in ((-.009,0),(.009,0),(.009,-.002),(-.009,-.002))])
        for low,high in zip(pairs,pairs[1:]):
            for k in range(4):face([low[k],low[(k+1)%4],high[(k+1)%4],high[k]],2)
        face(pairs[0],2);face(pairs[-1],2)
    mesh=bpy.data.meshes.new('Ahe_LeatherSatchel');mesh.from_pydata(verts,[],faces);mesh.update()
    uv=mesh.uv_layers.new(name=owner.data.uv_layers.active.name)
    for poly,k in zip(mesh.polygons,kinds):
        poly.use_smooth=True
        for li in poly.loop_indices:
            u,v,z=local[mesh.loops[li].vertex_index]
            tx=.5+u*4.15+v*.15;ty=.10+(z-.37)*3.55
            uv.data[li].uv=((k*tile+8+tx*238)/4096,1-(1288+ty*238)/2048)
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    piece=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(piece)
    mesh.materials.append(owner.data.materials[0]);ids=list(range(len(mesh.vertices)))
    for bone,weight in (('root.x',.84),('spine_01.x',.16)):piece.vertex_groups.new(name=bone).add(ids,weight,'REPLACE')
    bpy.ops.object.select_all(action='DESELECT');owner.select_set(True);piece.select_set(True);bpy.context.view_layer.objects.active=owner;bpy.ops.object.join()
