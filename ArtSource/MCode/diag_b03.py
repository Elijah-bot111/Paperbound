"""按 B03 机位投影关卡里所有静态网格演员的包围盒，找出遮住磨坊拱门的那个。"""
import unreal as u
import math
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
assert levels.load_level('/Game/Mill/BremenMill')
eye=(1450.,-60.,300.);at=(2200.,-140.,380.);fov=60.;W=1600.;H=900.
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):
    l=math.sqrt(dot(a,a));return (a[0]/l,a[1]/l,a[2]/l)
F=norm(sub(at,eye));R=norm(cross((0.,0.,1.),F));U=cross(F,R)
k=(W/2.)/math.tan(math.radians(fov)/2.)
def project(p):
    d=sub(p,eye);f=dot(d,F)
    if f<=1.:return None
    return (W/2.+dot(d,R)/f*k, H/2.-dot(d,U)/f*k*W/H, f)
def rect(o,e):
    xs=[];ys=[];fs=[]
    for sx in(-1,1):
        for sy in(-1,1):
            for sz in(-1,1):
                p=project((o[0]+sx*e[0],o[1]+sy*e[1],o[2]+sz*e[2]))
                if p:xs.append(p[0]);ys.append(p[1]);fs.append(p[2])
    if not xs:return None
    return (min(xs),min(ys),max(xs),max(ys),min(fs))
DOOR=(740.,330.,920.,790.)   # B03 画面里磨坊拱门的屏幕矩形
rows=[]
for a in actors.get_all_level_actors():
    comp=getattr(a,'static_mesh_component',None)
    if comp is None or comp.static_mesh is None:continue
    o,e=a.get_actor_bounds(False)
    r=rect((o.x,o.y,o.z),(e.x,e.y,e.z))
    if r is None:continue
    if r[2]<DOOR[0] or r[0]>DOOR[2] or r[3]<DOOR[1] or r[1]>DOOR[3]:continue
    rows.append((r[4],a.get_actor_label(),r,comp.static_mesh.get_name()))
rows.sort()
for depth,label,r,mesh in rows:
    u.log('B03HIT depth=%.0f label=%s rect=(%.0f,%.0f,%.0f,%.0f) mesh=%s'%(depth,label,r[0],r[1],r[2],r[3],mesh))
for name in ('IslandWaterfall','NearGroves','FarGroves','DistantHills'):
    for a in actors.get_all_level_actors():
        if a.get_actor_label()==name:
            o,e=a.get_actor_bounds(False)
            u.log('BOUNDS %s origin=(%.0f,%.0f,%.0f) extent=(%.0f,%.0f,%.0f)'%(name,o.x,o.y,o.z,e.x,e.y,e.z))
u.log('DIAG_B03_DONE')
