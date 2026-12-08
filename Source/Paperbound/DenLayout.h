#pragma once
#include "CoreMinimal.h"

// 强盗屋的平面、高度与镜头遮挡。单位厘米；房屋局部原点在舞台原点，门朝 +X。
// 尺寸来自对 Tripo 外壳的实测：主屋体 x∈[-100,234]、半宽约 340，后部另有一截窄房，
// 门扇铰链在 x=236，门洞两侧束起的窗帘属于外壳本身。
namespace Den
{
constexpr double RoomX0 = -72., RoomX1 = 218., RoomY = 302., RoomZ0 = 68., RoomZ1 = 330.;
constexpr double DoorY = 3.3, DoorHalf = 95., WallOut = 226.;
// 对外壳脚踝、膝盖和肩部高度分别做过截面采样，侧墙最远 366 cm，再留出阿禾的身体半径。
constexpr double SideClear = 389.;
constexpr double DeckX0 = 283., DeckX1 = 402., StepX1 = 430., StepX0 = 460.;
constexpr double HingeX = 236., HingeL = 92., HingeR = -84.;
// 烟囱在屋脊前段偏 -Y 一侧，顶面 z=660（对 Tripo 外壳顶点分箱实测）。
constexpr double ChimneyX = 218., ChimneyY = -78., ChimneyZ = 660.;

// 强盗屋与不来梅的乐师同属一页：屋子落在磨坊岛西平原，屋后就是岛的西缘，门朝东对着磨坊。
// 主路西端的石路分出两条土径，一条进门前土坪，另一条沿北侧通往后窗木台。
constexpr double AnchorX = -2200., AnchorY = 0., AnchorZ = 0.;
// 强盗屋区域（局部坐标）：屋内、门廊、台阶，以及屋子四周一圈可以绕行的草甸。
// 区域之内只认房屋自己的规则，区域之外沿用岛上烘好的障碍表。
constexpr double RegionX0 = -465., RegionX1 = 480., RegionY = 640.;

// 窗外工作台在西坡最窄处向外挑出，南北收窄成坡道。木板、护栏与角色站立范围共用这些尺寸。
constexpr double GalleryEnd = 450., GalleryFlatEnd = 250., GalleryTop = 3.;
inline double GalleryWest(double y)
{
    return FMath::Lerp(-440., -238., FMath::Clamp((FMath::Abs(y)-245.)/165.,0.,1.));
}
inline double GalleryEast(double y)
{
    return FMath::Lerp(-132., -103., FMath::Clamp((FMath::Abs(y)-225.)/100.,0.,1.));
}
inline bool OnGallery(FVector2D p)
{
    return FMath::Abs(p.Y)<=GalleryEnd && p.X>=GalleryWest(p.Y) && p.X<=GalleryEast(p.Y);
}
inline double GalleryHeight(double y,double terrain)
{
    return FMath::Lerp(GalleryTop,terrain+.35,FMath::SmoothStep(GalleryFlatEnd,GalleryEnd,FMath::Abs(y)));
}
inline bool AtGalleryRail(FVector2D p)
{
    // 折进坡道的斜栏按垂直距离留出半身宽；两处斜接头也在同一条折线上。
    const double y=FMath::Abs(p.Y);
    if(y>GalleryEnd+18. || p.X< -480. || p.X> -205.)return false;
    const FVector2D q(p.X,y);
    const FVector2D points[]={{-434.,0.},{-434.,245.},{-232.,410.},{-232.,GalleryEnd-8.}};
    for(int i=0;i+1<UE_ARRAY_COUNT(points);++i)
    {
        const FVector2D edge=points[i+1]-points[i];
        const double t=FMath::Clamp(FVector2D::DotProduct(q-points[i],edge)/edge.SquaredLength(),0.,1.);
        if(FVector2D::DistSquared(q,points[i]+t*edge)<21.*21.)return true;
    }
    return false;
}

// 岛上小路在房屋局部坐标里的中线与半宽（mill_lane.py 的 west_margin 与 north_ridge）。
struct FPathPoint
{
    double X, Y, Half;
};
constexpr FPathPoint Path[] = {
    {1182., -20., 44.}, {1070., 6., 38.}, {955., 66., 33.}, {844., 141., 30.}, {790., 214., 29.},
    {520., 260., 34.}, {300., 420., 35.}, {60., 750., 34.}, {70., 1060., 32.},
};
// 到小路中线的距离；half 返回该处半宽。
inline double DistanceToPath(FVector2D p, double &half)
{
    double best = MAX_dbl;
    half = 0.;
    for (int i = 0; i + 1 < UE_ARRAY_COUNT(Path); ++i)
    {
        const FVector2D a(Path[i].X, Path[i].Y), b(Path[i + 1].X, Path[i + 1].Y);
        const FVector2D ab = b - a, ap = p - a;
        const double t = FMath::Clamp(FVector2D::DotProduct(ap, ab) / ab.SquaredLength(), 0., 1.);
        const double d = (ap - ab * t).Size();
        if (d < best)
        {
            best = d;
            half = FMath::Lerp(Path[i].Half, Path[i + 1].Half, t);
        }
    }
    return best;
}
inline bool OnPath(FVector2D p, double margin = 0.)
{
    double half;
    return DistanceToPath(p, half) < half + margin;
}

inline FVector2D ToWorld(FVector2D p) { return {p.X + AnchorX, p.Y + AnchorY}; }
inline FVector2D ToLocal(FVector2D p) { return {p.X - AnchorX, p.Y - AnchorY}; }
inline FVector ToWorld(const FVector &p) { return {p.X + AnchorX, p.Y + AnchorY, p.Z + AnchorZ}; }
inline FVector ToLocal(const FVector &p) { return {p.X - AnchorX, p.Y - AnchorY, p.Z - AnchorZ}; }
inline bool InRegion(FVector2D world)
{
    const FVector2D p = ToLocal(world);
    if(p.X<RegionX0 || p.X>RegionX1 || FMath::Abs(p.Y)>RegionY)return false;
    return p.X>=-340. || OnGallery(p) || AtGalleryRail(p);
}
// 角色脚底高度：台阶、门廊、门槛与室内地板是房屋自带的固定高度，其余取岛上的地面。
inline double Floor(FVector2D p, double outdoor)
{
    if(OnGallery(p)) return GalleryHeight(p.Y,outdoor);
    const double ay = FMath::Abs(p.Y);
    if (p.X > StepX0)
        return outdoor;
    if (p.X > DeckX1)
        return ay <= 150. ? (p.X > StepX1 ? 24.8 : p.X > 408. ? 45.5 : FMath::Lerp(45.5, 64.5, (p.X - DeckX1) / 6.))
                          : outdoor;
    if (p.X > DeckX0)
        return ay <= 238. ? 64.5 : outdoor;
    // 屋侧与屋后的草甸在地面高度上，不跟着室内地板走。
    if (ay > SideClear || p.X <= -170. || (ay>=278. && p.X<=-151.))
        return outdoor;
    if (p.X > 244.)
        return 69.;
    return RoomZ0;
}
// 可通行范围（局部坐标）：院子、台阶口、门廊、门洞（门开后）、室内，以及外壳之外的草甸。
// 外壳占地留出人物半径；院里的道具和屋内家具另由障碍表挡住。
inline bool Walkable(FVector2D p, bool doorOpen)
{
    const double y = p.Y - DoorY, ay = FMath::Abs(p.Y);
    if(AtGalleryRail(p)) return false;
    if(p.X < -100. && ay < 60. && p.X > -212.) return false; // 后窗的实体搁板
    if(ay>=278. && p.X<=-151.) return true;
    // 门洞只限制穿前墙的人。沿屋侧草甸绕行时，不应被前墙的 X 坐标截住。
    if (ay > SideClear) return true;
    if (p.X > StepX0) return true;
    if (p.X > DeckX1) return ay <= 98. || ay > 150.;
    if (p.X > DeckX0) return ay <= 205. ? (p.X <= 384. || ay <= 100.) : ay > 238.;
    if (p.X > 262.) return ay <= 43.;
    if (p.X > WallOut) return doorOpen && FMath::Abs(y) <= 43.;
    // 前墙有厚度：墙里只有门洞可以走，墙内侧留出人物半径。
    if (p.X > RoomX1 - 28.) return doorOpen && FMath::Abs(y) <= 43.;
    if (p.X >= RoomX0 + 28. && ay <= RoomY - 28.) return doorOpen;
    return p.X <= -170.;
}
// 门廊在台阶、前墙及门洞处突然变窄。检查折线穿过每条轮廓边界的位置，避免采样恰好漏过墙角。
inline bool SegmentWalkable(FVector2D a, FVector2D b, bool doorOpen)
{
    const FVector2D d=b-a;
    if(FMath::IsNearlyZero(d.X) || FMath::Max(a.X,b.X)<RegionX0 || FMath::Min(a.X,b.X)>RegionX1 ||
       FMath::Max(a.Y,b.Y)<-RegionY || FMath::Min(a.Y,b.Y)>RegionY) return true;
    constexpr double edges[]={-170.,RoomX0+28.,RoomX1-28.,WallOut,262.,DeckX0,384.,DeckX1,StepX0};
    for(double x:edges)
    {
        const double t=(x-a.X)/d.X;
        if(t<=0. || t>=1.)continue;
        // 左右开区间的限值共用交点的 y；检查两边的允许带宽。
        const double y=a.Y+t*d.Y;
        if(FMath::Abs(y)<=RegionY && (!Walkable({x-.00001,y},doorOpen) || !Walkable({x+.00001,y},doorOpen))) return false;
    }
    return true;
}
// 镜头不能进入的实体：外壳墙体内、屋顶下，以及室内盒与门洞之外的部分。
inline bool Solid(FVector p, bool doorOpen = true)
{
    if (p.X <= -177. || FMath::Abs(p.Y) >= 400. || p.Z >= 660.) return false;
    if(FMath::Abs(p.Y)>=276. && p.X<=-134. && p.Z<318.)return false;
    // 前墙外表面在中间一段更靠外，两侧收进；屋外的门廊不算实体。
    if (p.X >= (FMath::Abs(p.Y) < 185. ? 283. : 249.)) return false;
    const bool room = p.X > RoomX0 + 16. && p.X < RoomX1 - 16. && FMath::Abs(p.Y) < RoomY - 16. &&
                      p.Z > RoomZ0 + 14. && p.Z < RoomZ1 - 16.;
    const bool door = doorOpen && p.X >= RoomX1 - 16. && FMath::Abs(p.Y - DoorY) < 64. && p.Z > RoomZ0 + 14. && p.Z < 290.;
    return !(room || door);
}
} // namespace Den
