"""依据磨坊老驴的原始蹄形和四肢剖面制作四拍侧序步态。单位为米。"""
import math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from scipy.sparse import coo_matrix, diags

def smooth(lo, hi, x):
    t=np.clip((x-lo)/(hi-lo),0.,1.)
    return t*t*(3.-2.*t)

def joints(index,foot):
    """前膝向前、后跗向后，关节中心落在原始网格实际轮廓内。"""
    x,y=foot
    front=index<2
    side=1. if y>0. else -1.
    return (Vector((x+(-.025 if front else .045),side*(.085 if front else .106),.58 if front else .605)),
            Vector((x+(.009 if front else -.065),side*(.066 if front else .112),.286 if front else .253)),
            Vector((x-.015,y,.062 if front else .087)))

def skin_weights(mesh,p,feet,parts,rest):
    """各蹄及小腿独立承重，膝、肩、臀沿原网格连续过渡，尾束与后腿分别蒙皮。"""
    x,y,z=p.T
    names=['body','neck_head','tail']+[f'{k}{i}' for i in range(4) for k in ('leg','shin','foot')]
    w=np.zeros((len(p),len(names)))
    head=smooth(.15,.36,x)*smooth(.48,.77,z)
    tail=(1.-smooth(-.535,-.483,x))*(1.-smooth(.037,.085,abs(y)))*(1.-smooth(.67,.8,z))
    w[:,1]=head
    w[:,2]=tail
    for i,(hip,knee,ankle) in enumerate(rest):
        center=[np.interp(z,[ankle.z,knee.z,hip.z],[ankle[a],knee[a],hip[a]]) for a in (0,1)]
        rad=np.hypot(x-center[0],(y-center[1])*.85)
        spread=smooth(.28,.58,z)
        # 下肢已由实际连通分量区分，不按足轴的圆柱去削掉外侧蹄尖。
        envelope=1.-smooth(.23,.44,z)*smooth(.057+.018*spread,.12+.12*spread,rad)
        medial=1.-(.78*(1.-smooth(.008,.089,abs(y)))*smooth(.275,.46,z))
        leg=parts[:,i]*envelope*medial*(1.-smooth(.27,.69,z))*(1.-tail)*(1.-head)
        shin=1.-smooth(knee.z-.074,knee.z+.075,z)
        hoof=1.-smooth(ankle.z+.002,ankle.z+.078,z)
        w[:,3+3*i]=leg*(1.-shin)
        w[:,4+3*i]=leg*shin*(1.-hoof)
        w[:,5+3*i]=leg*shin*hoof
    w[:,0]=np.maximum(0.,1.-w.sum(1))
    # 焊接坐标仅用于解平滑权重，原始 UV、法线、材质和分缝保留。
    coords,rev=np.unique(p.round(5),axis=0,return_inverse=True)
    edge=np.unique(np.sort(rev[np.array([e.vertices[:] for e in mesh.edges])],axis=1),axis=0)
    row,col=edge.T
    lengths=np.linalg.norm(coords[row]-coords[col],axis=1).clip(.004)
    graph=coo_matrix((1./lengths,(row,col)),shape=(len(coords),len(coords))).tocsr()
    graph=graph+graph.T
    graph=diags(1./np.asarray(graph.sum(1)).ravel().clip(1e-6))@graph
    u=np.zeros((len(coords),len(names)));np.add.at(u,rev,w)
    u/=np.bincount(rev)[:,None]
    for _ in range(6):
        u=.69*u+.31*(graph@u)
    w=u[rev]
    for i,(_,_,ankle) in enumerate(rest):
        rigid=(parts[:,i]>.999)&(z<ankle.z-.001)
        w[rigid]=0.;w[rigid,5+3*i]=1.
    return names,w/w.sum(1)[:,None]

def pose(t,walking,rest,soles,period):
    """固定支撑蹄的水平地速，摆动期依次折膝、送蹄，落蹄前提前收回。"""
    tau=math.tau
    # 一个周期依次左后、左前、右后、右前，各自有重叠支撑。
    offsets=(.24,.74,0.,.50);duty=.64
    travel=.57*period*duty
    foot=[]
    for i,(hip,knee,ankle) in enumerate(rest):
        phase=(t-offsets[i])%1.
        offset=0.;lift=0.;angle=0.
        if walking:
            if phase<duty:
                u=phase/duty
                offset=travel*(.5-u)
                angle=math.radians(-4*(1.-smooth(0,.19,u))+8*smooth(.73,1.,u))
            else:
                u=(phase-duty)/(1.-duty)
                offset=travel*(smooth(0,1,u)-.5)-travel*((1.-duty)/duty)*(2*u**3-3*u*u+u)
                lift=(.035 if i<2 else .032)*math.sin(math.pi*u)**1.6
                angle=math.radians(8*(1.-smooth(.0,.4,u))-4*smooth(.52,.90,u)+11*math.sin(math.pi*u)**2)
        rot=Quaternion(Vector((0,1,0)),angle)
        # 依当帧蹄底顶点计算最先触地点，缓冲收蹄时不把脚尖埋进地面。
        sole=soles[i]
        bottom=(ankle.z - np.sin(angle)*(sole[:,0]-ankle.x)+np.cos(angle)*(sole[:,2]-ankle.z)).min()
        foot.append((ankle+Vector((offset,0,lift-bottom)),rot))
    shift=Vector((.0045*math.sin(2*tau*t) if walking else 0.,
                  .008*math.sin(tau*t+.3) if walking else 0.,
                  -.024+.004*math.cos(2*tau*t-.5) if walking else -.021+.0015*math.sin(tau*t)))
    for (A,B,C),(D,_) in zip(rest,foot):
        # 四蹄轮流承重，骨段恒长；极端伸展由身体轻微下降吸收。
        length=(B-A).length+(C-B).length-.001
        hxy=(A.x+shift.x-D.x)**2+(A.y+shift.y-D.y)**2
        shift.z=min(shift.z,D.z+math.sqrt(max(.01,length*length-hxy))-A.z)
    return shift,foot



def brace(t,rest,soles):
    """矮窗借力：先压低重心，再先后搭起两只前蹄，最后稳住躯干等待伙伴。"""
    pivot=Vector((-.332,0,.60))
    rear=float(smooth(.055,.58,t));dip=math.sin(math.pi*min(t/.22,1.))**2
    angle=-math.radians(33.)*rear
    turn=Quaternion(Vector((0,1,0)),angle).to_matrix().to_4x4()
    body=Vector((-.055*rear,.005*math.sin(math.tau*min(t/.8,1.)),-.022-.016*dip))
    root=Matrix.Translation(body+pivot)@turn@Matrix.Translation(-pivot)
    feet=[]
    for i,(_,_,ankle) in enumerate(rest):
        if i<2:
            start,end=((.15,.60) if i==0 else (.29,.74))
            u=max(0.,min(1.,(t-start)/(end-start)))
            advance=float(smooth(.0,.80,u));rise=float(smooth(.07,.83,u))
            lift=.40*rise+.032*math.sin(math.pi*u)**2
            forward=.215*advance
        else:lift=forward=0.
        feet.append((ankle+Vector((forward,0.,lift-soles[i][:,2].min())),Quaternion()))
    return root,feet
