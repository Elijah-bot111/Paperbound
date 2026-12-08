#include "StoryMovement.h"
#include "DenLayout.h"
namespace MillSolids
{
#include "MillObstacleRuns.inl"
}
namespace MillBridge
{
#include "MillBridgeDeck.inl"
}
namespace MillLanes
{
#include "MillRoadRuns.inl"
}
namespace MillSteps
{
#include "MillStepRuns.inl"
}
namespace
{
double BrookCenter(double x)
{
    const double bend=FMath::Max(0.,1.-FMath::Square((x-170.)/420.));
    return -555.+.055*x+31.*FMath::Sin(x/210.)-200.*bend*bend-1060.*FMath::SmoothStep(1000.,2100.,x);
}
double IslandRadius(FVector2D p)
{
    const double x=(p.X-450.)/3180., y=(p.Y-25.)/2850.;
    const double a=FMath::Atan2(y,x);
    const double scale=.974+.018*FMath::Sin(3*a+.6)+.012*FMath::Sin(7*a-.45)+.008*FMath::Cos(11*a+.8);
    return FMath::Sqrt(FMath::Sqrt(x*x*x*x+y*y*y*y))/scale;
}
// 与 mill_lane.py 同步。丘包平滑消失，草坡在岛沿逐渐转向崖壁。
double MeadowHeight(FVector2D p)
{
    struct Hummock { double X,Y,RX,RY,Height; };
    static constexpr Hummock hills[]={{-690,720,320,255,89},{30,1120,305,245,101},{-690,-263,230,148,48},{1010,-1090,235,224,65},{1430,960,270,225,82},{-1980,1270,495,393,139},{-712,1880,480,360,102},{2650,1320,525,470,152},{2520,40,375,380,105},{438,-2070,445,330,83},{-960,-1800,370,360,108}};
    double sum=0.;
    for(const auto& h:hills)
    {
        const double t=FMath::Max(0.,1.-FMath::Square((p.X-h.X)/h.RX)-FMath::Square((p.Y-h.Y)/h.RY));
        sum+=h.Height*t*t;
    }
    return sum-(55.+23.*FMath::Sin(p.X/95.+p.Y/151.))*FMath::SmoothStep(.875,1.,IslandRadius(p));
}
bool InCell(int col,int row,const uint16* starts,const uint16 spans[][2])
{
    if(row<0 || row>=MillSolids::Rows) return false;
    for(int i=starts[row];i<starts[row+1];++i)
    {
        if(col<spans[i][0]) return false;
        if(col<=spans[i][1]) return true;
    }
    return false;
}
bool InRow(FVector2D p,const uint16* starts,const uint16 spans[][2])
{
    static_assert(MillSolids::Cell == MillLanes::Cell && MillSolids::Rows == MillLanes::Rows &&
        MillSolids::OriginX == MillLanes::OriginX && MillSolids::OriginY == MillLanes::OriginY);
    return InCell(FMath::RoundToInt((p.X-MillSolids::OriginX)/MillSolids::Cell),
                  FMath::RoundToInt((p.Y-MillSolids::OriginY)/MillSolids::Cell),starts,spans);
}
// 斜线可能只擦过一个障碍格的一角。遍历经过的所有格子，保证寻路不会批准行走时会中断的捷径。
bool MillSegmentClear(FVector2D from,FVector2D to,bool roadsOnly)
{
    constexpr double cell=MillSolids::Cell;
    const FVector2D origin(MillSolids::OriginX,MillSolids::OriginY);
    const auto a=(from-origin)/cell,b=(to-origin)/cell,d=b-a;
    int x=FMath::RoundToInt(a.X),y=FMath::RoundToInt(a.Y);
    const int endX=FMath::RoundToInt(b.X),endY=FMath::RoundToInt(b.Y);
    const int sx=FMath::Sign(endX-x),sy=FMath::Sign(endY-y);
    auto allowed=[&](int col,int row) {
        if(roadsOnly && !InCell(col,row,MillLanes::RowStart,MillLanes::Spans)) return false;
        if(!InCell(col,row,MillSolids::RowStart,MillSolids::Spans)) return true;
        // 房屋覆盖的格子沿用当前房体、门扇和栏杆；同一条线伸到院外时仍逐格检查岛上的障碍。
        return Den::InRegion(origin+FVector2D(col*cell,row*cell));
    };
    if(!allowed(x,y))return false;
    while(x!=endX || y!=endY)
    {
        const double tx=x==endX ? MAX_dbl : (x+.5*sx-a.X)/d.X;
        const double ty=y==endY ? MAX_dbl : (y+.5*sy-a.Y)/d.Y;
        if(FMath::Abs(tx-ty)<1.e-12)
        {
            if(!allowed(x+sx,y) || !allowed(x,y+sy))return false;
            x+=sx;y+=sy;
        }
        else if(tx<ty)x+=sx;
        else y+=sy;
        if(!allowed(x,y))return false;
    }
    return true;
}
}
// 小石块顶面相对地面的高度（厘米）；脚下没有小石块时为 0。
double StoryMovement::StepHeight(FVector2D p) const
{
    static_assert(MillSolids::Cell == MillSteps::Cell && MillSolids::Rows == MillSteps::Rows &&
        MillSolids::OriginX == MillSteps::OriginX && MillSolids::OriginY == MillSteps::OriginY);
    const int col=FMath::RoundToInt((p.X-MillSteps::OriginX)/MillSteps::Cell);
    const int row=FMath::RoundToInt((p.Y-MillSteps::OriginY)/MillSteps::Cell);
    if(row<0 || row>=MillSteps::Rows) return 0.;
    for(int i=MillSteps::RowStart[row];i<MillSteps::RowStart[row+1];++i)
    {
        if(col<MillSteps::Spans[i][0]) return 0.;
        if(col<=MillSteps::Spans[i][1]) return double(MillSteps::Spans[i][2]);
    }
    return 0.;
}
bool StoryMovement::OnRoad(FVector2D p) const
{
    return InMill && InRow(p,MillLanes::RowStart,MillLanes::Spans);
}
// 溪水与两岸湿泥：岛上的溪流判定在强盗屋区域里同样有效，院子的南缘就是溪岸。
bool StoryMovement::InBrook(FVector2D p) const
{
    const double stream = BrookCenter(p.X);
    const double wetWidth=153.+16.*FMath::Sin(p.X/189.)+8.*FMath::Sin(p.X/81.);
    return FMath::Abs(p.Y-stream)<wetWidth*1.10+8. && FMath::Abs(p.X-610.)>46.;
}

// 地形高度（不含小石块与桥面）：与 mill_lane.py 的 ground() 同式。
double StoryMovement::MillGround(FVector2D p) const
{
    const double hill = FMath::Clamp((p.X - 385.) / 800., 0., 1.);
    const double oldHeight = hill * hill * (170. + 28. * FMath::Sin(p.Y / 320.));
    auto smooth = [](double t) { t = FMath::Clamp(t, 0., 1.); return t*t*(3.-2.*t); };
    const double lane = smooth((p.Y+330.)/250.)*(1.-smooth((p.Y-635.)/270.))
        *smooth((p.X-290.)/140.)*(1.-smooth((p.X-1410.)/320.));
    const double stream = BrookCenter(p.X);
    const double land = FMath::Lerp(oldHeight,198.*smooth((p.X-210.)/755.),lane)
        +FMath::Max(0.,(FMath::Abs(p.Y)-680.)*.1);
    const double width=153.+16.*FMath::Sin(p.X/189.)+8.*FMath::Sin(p.X/81.);
    const double lateral=FMath::Abs(p.Y-stream);
    const double bed=-13.+.019*(p.X+100.)-30.+41.*smooth((lateral/width-.57)/.55);
    double bank=FMath::Lerp(bed,land,smooth((lateral-width*1.06)/(78.+185.*smooth((p.X-730.)/650.))));
    const double dx=p.X-MillBridge::CenterX, dy=p.Y-MillBridge::CenterY, distance=FMath::Abs(dy);
    const double bearing=(1.-smooth((FMath::Abs(dx)-104.)/93.))*smooth((distance-70.)/28.)*(1.-smooth((distance-179.)/60.));
    const double water=-13.+.019*(p.X+100.);
    bank+=FMath::Max(0.,water-7.+17.*smooth((distance-118.)/62.)-bank)*bearing;
    const double landing=(1.-smooth((FMath::Abs(dx)-74.)/118.))*smooth((distance-174.)/48.)*(1.-smooth((distance-249.)/156.));
    const double original=FMath::Lerp(bank,dy>0.?34.:18.,landing)+MeadowHeight(p)*smooth((lateral-width*1.04)/112.)*(1.-landing);
    const double apron=1.-smooth(FMath::Max(FMath::Abs(p.X-2315.)-290.,FMath::Abs(p.Y+63.)-410.)/245.);
    return FMath::Lerp(original,198.,apron);
}
// 碰撞地面与 Blender 溪床、公路和桥面使用同一厘米坐标。强盗屋区域内改用房屋自带的台阶与地板高度。
double StoryMovement::FloorZ(FVector2D p) const
{
    if (!InMill) return 0.;
    const double terrain=MillGround(p);
    if (Den::InRegion(p)) return Den::Floor(Den::ToLocal(p), terrain);
    const double dx=p.X-MillBridge::CenterX, dy=p.Y-MillBridge::CenterY;
    // 由原拱桥的铺石采样，双线性插值保留两岸不对称的坡度及横坡。
    const double step=StepHeight(p);
    const double along=(dy-MillBridge::StartY)/MillBridge::StepY;
    if (FMath::Abs(dx)>67. || along<0. || along>=MillBridge::Cols-1)
        return terrain+step;
    const double across=FMath::Clamp((dx-MillBridge::StartX)/MillBridge::StepX,0.,double(MillBridge::Rows-1));
    const int col=FMath::FloorToInt(along);
    const int row=FMath::Min(FMath::FloorToInt(across),MillBridge::Rows-2);
    const double t=along-col;
    const auto strip=[&](int n){return FMath::Lerp(double(MillBridge::Deck[n][col]),double(MillBridge::Deck[n][col+1]),t);};
    return FMath::Max(terrain,FMath::Lerp(strip(row),strip(row+1),across-row));
}
// 先沿鼠标射线找到地表，再在交点附近二分，防止点山坡却走到后面的平地。
bool StoryMovement::PickFloor(FVector eye,FVector direction,FVector2D& hit) const
{
    if (direction.Z>=-UE_SMALL_NUMBER) return false;
    if (!InMill) { hit=FVector2D(eye-direction*(eye.Z/direction.Z)); return true; }
    double above=0.;
    for (double probe=24.;probe<=18000.;probe+=24.)
    {
        const FVector p=eye+direction*probe;
        if (p.Z>FloorZ(FVector2D(p))) { above=probe; continue; }
        double below=probe;
        for (int n=0;n<12;++n)
        {
            const double mid=(above+below)*.5;
            const FVector q=eye+direction*mid;
            if (q.Z>FloorZ(FVector2D(q))) above=mid; else below=mid;
        }
        hit=FVector2D(eye+direction*below);
        return true;
    }
    return false;
}
// 以铰链和实际门扇方向做距离检查，同一算法用于开门和角色行走。
bool StoryMovement::ClearGate(FVector2D p, double angle) const
{
    FVector2D hinge,tip;
    GardenGate::Spine(angle,hinge,tip);
    const FVector2D leaf=tip-hinge;
    const FVector2D d=p-hinge;
    return (d-leaf*FMath::Clamp(FVector2D::DotProduct(d,leaf)/leaf.SquaredLength(),0.,1.)).SizeSquared() >= 29.*29.;
}
// 以人物脚底的半径扩大障碍，避免柜台边角切进模型。
bool StoryMovement::Clear(FVector2D p) const
{
    for(const auto& animal:Animals)
        if(animal.DistanceTo(p)<22.) return false;
    return ClearScenery(p);
}
bool StoryMovement::ClearScenery(FVector2D p) const
{
    if (InMill)
    {
        if (p.X < MillNear || p.X > MillFar || p.Y < MillLeft || p.Y > MillRight) return false;
        if(IslandRadius(p)>.966 && !Den::OnGallery(Den::ToLocal(p))) return false;
        // 强盗屋区域内的障碍表是旧布局，不认识房子；这里只认房屋自己的通行规则。
        if (Den::InRegion(p))
        {
            if (!Den::Walkable(Den::ToLocal(p), DenDoorOpen)) return false;
        }
        else
        {
            if (InRow(p,MillSolids::RowStart,MillSolids::Spans)) return false;
            if (!ClearGate(p,GateAngle)) return false;
        }
        if (InBrook(p)) return false;
    }
    else if (p.X < -590. || p.X > Far || p.Y < Left || p.Y > Right) return false;
    for (auto &box : Walls)
        if (FVector2D(FMath::Max(0.,FMath::Abs(p.X-box.Mid.X)-box.Half.X),
                      FMath::Max(0.,FMath::Abs(p.Y-box.Mid.Y)-box.Half.Y)).SquaredLength() < FMath::Square(box.Clearance))
            return false;
    return true;
}
// 在小型房间里查找四邻接路径，直线无障碍时直接走向目标点。
bool StoryMovement::Route(FVector2D dest)
{
    // 点击云海或岛外时保留真实终点，由通行边界拒绝该位置。
    if (!Clear(dest))
        return false;
    if (OnRoad(Pos) && OnRoad(dest) && FindRoute(dest,true)) return true;
    return FindRoute(dest,false);
}
bool StoryMovement::FindRoute(FVector2D dest,bool roadsOnly)
{
    const double lowX=InMill ? MillNear : -590.;
    const double lowY=InMill ? MillLeft : Left;
    const double highX=InMill ? MillFar : Far;
    const double highY=InMill ? MillRight : Right;
    auto visible = [&](FVector2D a, FVector2D b) {
        if(InMill && !Den::SegmentWalkable(Den::ToLocal(a),Den::ToLocal(b),DenDoorOpen))return false;
        if(InMill && !MillSegmentClear(a,b,roadsOnly))return false;
        int count = FMath::Max(1, FMath::CeilToInt((b - a).Size() / 5.));
        for (int i = 1; i <= count; ++i)
        {
            const FVector2D p=a + (b-a)*double(i)/count;
            if (!Clear(p) || (roadsOnly && !OnRoad(p)))
                return false;
        }
        return true;
    };
    if (visible(Pos, dest))
    {
        Path = {dest};
        return true;
    }
    const int dx=InMill ? 16 : 24, dy=InMill ? 16 : 25;
    const int nx=FMath::CeilToInt((highX-lowX)/dx)+1,ny=FMath::CeilToInt((highY-lowY)/dy)+1,n=nx*ny;
    auto at = [lowX,lowY,ny,dx,dy](int id) { return FVector2D(lowX + 7 + dx * (id / ny), lowY + 7 + dy * (id % ny)); };
    // 连到脚边最近的网格点即可开始搜索。保留距离相同取小序号的行为；
    // 只有最近的点在墙后时，才需要找另一个可连通的起点。
    const int startX=FMath::Clamp(FMath::CeilToInt((Pos.X-lowX-7.)/dx-.5),0,nx-1);
    const int startY=FMath::Clamp(FMath::CeilToInt((Pos.Y-lowY-7.)/dy-.5),0,ny-1);
    int start=startX*ny+startY;
    if (!visible(Pos,at(start)))
    {
        start=INDEX_NONE;
        double nearest=MAX_dbl;
        for(int i=0;i<n;++i)
        {
            const double d=(Pos-at(i)).SquaredLength();
            if(d<nearest && Clear(at(i)) && visible(Pos,at(i)))
            {
                nearest=d;
                start=i;
            }
        }
    }
    if (start < 0)
        return false;
    TArray<int> parents;
    parents.Init(-2,n);
    // 岛上长路线可能访问上万个格子。用连续队列按原来的顺序遍历，省掉逐格的堆分配。
    TArray<int> frontier;
    frontier.Reserve(FMath::Min(n,4096));
    frontier.Add(start);
    parents[start] = -1;
    int finish = -1;
    for(int head=0;head<frontier.Num();++head)
    {
        const int id=frontier[head];
        if ((at(id) - dest).Size() < 45 && visible(at(id), dest))
        {
            finish = id;
            break;
        }
        const int next[] = {id + ny, id - ny, id + 1, id - 1};
        for (int v : next)
            if (v >= 0 && v < n && parents[v] == -2 && FMath::Abs(v % ny - id % ny) <= 1 &&
                visible(at(id), at(v)))
            {
                parents[v] = id;
                frontier.Add(v);
            }
    }
    if (finish < 0)
        return false;
    TArray<FVector2D> rev;
    rev.Add(dest);
    for (int k = finish; k >= 0; k = parents[k])
        rev.Add(at(k));
    Path.Reset();
    FVector2D cursor = Pos;
    int i = rev.Num() - 1;
    while (i >= 0)
    {
        int end = i;
        while (end > 0 && visible(cursor, rev[end - 1]))
            --end;
        Path.Add(rev[end]);
        cursor = rev[end];
        i = end - 1;
    }
    return true;
}
// 固定时间步内加减速、沿障碍滑动，步态相位只累计人物真正走过的距离。
void StoryMovement::Step(double dt, FVector2D axis)
{
    const double top=Running && !axis.IsNearlyZero()?RunSpeed:WalkSpeed;
    const auto old=Pos;
    if (axis.IsNearlyZero() && !Path.IsEmpty())
    {
        // 点击寻路沿已检查的折线走；转角前制动，避免横向惯性把人物推到围栏或草地。
        const auto delta=Path[0]-Pos;
        const double distance=delta.Size();
        const double speed=FMath::Min3(top, Velocity.Size()+700.*dt, FMath::Sqrt(2.*840.*distance));
        const auto next=distance<=speed*dt+.05 ? Path[0] : Pos+delta.GetSafeNormal()*speed*dt;
        if (!Clear(next)) { Stop(); return; }
        Pos=next;
        Velocity=dt>0 ? (Pos-old)/dt : FVector2D::ZeroVector;
        if (Pos.Equals(Path[0],.01))
        {
            Path.RemoveAt(0);
            if (Path.IsEmpty()) Velocity=FVector2D::ZeroVector;
        }
    }
    else
    {
        if (!axis.IsNearlyZero()) Path.Reset();
        const auto wanted=axis.GetClampedToMaxSize(1.)*top;
        Velocity+=(wanted-Velocity).GetClampedToMaxSize((wanted.SizeSquared()<Velocity.SizeSquared()?950.:700.)*dt);
        const auto dest=Pos+Velocity*dt;
        if (Clear({dest.X,Pos.Y})) Pos.X=dest.X; else Velocity.X=0;
        if (Clear({Pos.X,dest.Y})) Pos.Y=dest.Y; else Velocity.Y=0;
    }
    auto step = Pos - old;
    Travel += step.Size();
    if (step.SizeSquared() > .001)
    {
        double angle = FMath::RadiansToDegrees(FMath::Atan2(step.Y, step.X));
        Yaw = FMath::FixedTurn(Yaw, angle, dt * (Running?395.:465.));
    }
    Blend = FMath::FInterpTo(Blend, step.Size() / dt / WalkSpeed, dt, 10.);
    InDen = InMill && Den::InRegion(Pos);
}
