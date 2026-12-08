#include "PaperStage.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace
{
FVector2D Facing(double yaw) {return FVector2D(1,0).GetRotated(yaw);}
}

void APaperStage::MakeMillAnimals()
{
    // 半径是躯干宽度，线段是身体的长轴。旧窗台上的猫在关卡流入时由活动猫接替。
    struct FAnimal { const TCHAR* Name; FVector2D Home; double Yaw,Cruise,HalfLine,Radius; TArray<FVector2D> Places; };
    const FAnimal cast[]={
        // 老驴是木门边的叙事角色，固定占地，速度为零时仍播放呼吸待机。
        {TEXT("OldDonkey"),{87,124},-92,0,34,22,{}},
        {TEXT("LaneHound"),{57,-187},130,54,16,11,{{-450,-115},{-300,115},{340,-146},{675,70},{490,310},{-185,445}}},
        {TEXT("LaneRooster"),{83,-229},105,29,8,8,{{-284,-96},{-122,100},{55,-165},{292,-144},{235,140},{-385,40}}},
        // 从围栏西侧起步，走访西坡、野花坪与门前空地。终点离建筑和树根留出转身距离。
        {TEXT("Cat"),{-100,275},-124,29,8,7,{{-395,420},{-500,165},{-465,655},{-225,400},{-85,135},{258,170}}}
    };
    for(const auto& a:cast)
    {
        const FString folder=FString(TEXT("/Game/Mill/Animals/"))+a.Name+TEXT("/");
        const FString meshName=FString(TEXT("SK_"))+a.Name, gaitName=FString(TEXT("BS_"))+a.Name;
        auto* skin=LoadObject<USkeletalMesh>(nullptr,*(folder+meshName+TEXT(".")+meshName));
        auto* gait=LoadObject<UBlendSpace1D>(nullptr,*(folder+gaitName+TEXT(".")+gaitName));
        if(!ensureMsgf(skin && gait,TEXT("Missing walking animal %s"),a.Name)) continue;
        if (meshName==TEXT("SK_Cat"))
        {
            CatGait=gait;
            CatLeap=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Mill/Animals/Cat/Leap_Cat.Leap_Cat"));
        }
        auto& animal=Animals.AddDefaulted_GetRef();
        auto* root=Joint(FVector(a.Home,Walk.FloorZ(a.Home)));
        root->ComponentTags.Add(FName(a.Name));root->SetRelativeRotation({0,a.Yaw,0});
        auto* body=NewObject<USkeletalMeshComponent>(this);AddInstanceComponent(body);body->SetupAttachment(root);
        body->SetSkeletalMesh(skin);body->SetCollisionEnabled(ECollisionEnabled::NoCollision);body->RegisterComponent();
        body->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        Scenery.Add(body);body->PlayAnimation(gait,true);
        Shadow({0,0,.6},{2*(a.HalfLine+a.Radius),a.Radius*1.75},root);
        animal.Root=root;animal.Skin=body;animal.Position=a.Home;animal.Destinations=a.Places;
        animal.Yaw=a.Yaw;animal.Cruise=a.Cruise;animal.HalfLine=a.HalfLine;animal.Radius=a.Radius;
        animal.Random.Initialize(3217+Animals.Num()*353);animal.Wait=.7+Animals.Num()*.41;
        Walk.Animals.Add({a.Home,Facing(a.Yaw),a.HalfLine,a.Radius});
    }
    UpdateAnimalStops();
}

// 环境通行图已按玩家半径膨胀；沿长轴取头、腹、尾三个位置核对贴地与净空。
bool APaperStage::AnimalCanStand(int index,FVector2D pos,double yaw) const
{
    const auto& animal=Animals[index];const auto dir=Facing(yaw);
    const double z=Walk.FloorZ(pos);
    for(double offset:{-animal.HalfLine,0.,animal.HalfLine})
    {
        const auto point=pos+dir*offset;
        if(!Walk.ClearScenery(point) || FMath::Abs(Walk.FloorZ(point)-z)>7.+animal.HalfLine*.25) return false;
        if(FVector2D::Distance(point,Walk.Pos)<animal.Radius+24.) return false;
        for(int j=0;j<Walk.Animals.Num();++j)
            if(index!=j && Walk.Animals[j].DistanceTo(point)<animal.Radius+4.) return false;
        // 给已选中的自动行走路线留空间，动物不会在玩家点地之后挤进同一段路。
        auto prev=Walk.Pos;
        for(auto next:Walk.Path)
        {
            const auto line=next-prev;
            const double u=FMath::Clamp(FVector2D::DotProduct(point-prev,line)/FMath::Max(1.,line.SquaredLength()),0.,1.);
            if(FVector2D::Distance(point,prev+line*u)<animal.Radius+24.) return false;
            prev=next;
        }
    }
    return true;
}

bool APaperStage::AnimalCanCross(int index,FVector2D from,FVector2D to) const
{
    const auto delta=to-from;
    const double yaw=FMath::RadiansToDegrees(FMath::Atan2(delta.Y,delta.X));
    // 场景占地每格 4 厘米。两侧也检查，避免沿墙走过去后身体无法调头。
    const FVector2D side=FVector2D(-delta.Y,delta.X).GetSafeNormal()*Animals[index].HalfLine;
    const int steps=FMath::Max(1,FMath::CeilToInt(delta.Size()/4.));
    for(int n=0;n<=steps;++n)
    {
        const FVector2D p=from+delta*(double(n)/steps);
        if(!Walk.ClearScenery(p+side) || !Walk.ClearScenery(p-side) || !AnimalCanStand(index,p,yaw))return false;
    }
    return true;
}

// 岛上草场互相连通。用门旁空地、篱笆端头等作为绕行点，直达时无需搜索。
bool APaperStage::PlanAnimalRoute(int index,FVector2D goal)
{
    auto& a=Animals[index];
    // 到站后可以向任何方向转身；不把仅能沿某个角度挤进的墙角当作休息点。
    for(double yaw:{0.,45.,90.,135.})
        if(!AnimalCanStand(index,goal,yaw))return false;
    if(AnimalCanCross(index,a.Position,goal))
    {
        a.Route={goal};
        return true;
    }
    TArray<FVector2D> points={a.Position,goal,{-400,65},{-175,70},{35,45},{70,-110},
        {220,-102},{362,-120},{472,35},{640,165},{435,280},{248,302},{-132,337},
        {-155,377},{-374,357},{-384,550},{-460,322},{-195,-165},{-370,-182}};
    // 阿禾挡在门口或路中间时，可以从身旁绕过，不会仅因玩家站得近就钉在原地。
    for(const FVector2D offset:{FVector2D(68,0),FVector2D(-68,0),FVector2D(0,68),FVector2D(0,-68)})
        points.Add(Walk.Pos+offset);
    TArray<double> costs;costs.Init(MAX_dbl,points.Num());costs[0]=0.;
    TArray<int> previous;previous.Init(INDEX_NONE,points.Num());
    TBitArray<> visited(false,points.Num());
    while(true)
    {
        int current=INDEX_NONE;double best=MAX_dbl;
        for(int n=0;n<points.Num();++n)
        {
            if(visited[n] || costs[n]==MAX_dbl)continue;
            const double estimate=costs[n]+FVector2D::Distance(points[n],goal);
            if(estimate<best){best=estimate;current=n;}
        }
        if(current==INDEX_NONE)return false;
        if(current==1)break;
        visited[current]=true;
        for(int n=1;n<points.Num();++n)
        {
            if(visited[n])continue;
            const double length=FVector2D::Distance(points[current],points[n]);
            const double cost=costs[current]+length;
            if(length>535. || cost>=costs[n] || !AnimalCanCross(index,points[current],points[n]))continue;
            costs[n]=cost;previous[n]=current;
        }
    }
    a.Route.Reset();
    for(int n=1;n!=0;n=previous[n])a.Route.Insert(points[n],0);
    return true;
}

void APaperStage::UpdateAnimalStops()
{
    if(Animals.IsEmpty() || !Animals[0].Root.IsValid() || !Animals[0].Root->ComponentHasTag(TEXT("OldDonkey"))) return;
    const auto& donkey=Animals[0];
    Marks[0]=FVector(donkey.Position,Walk.FloorZ(donkey.Position)+137.);
    // 先找身侧可到达的位置。向马蹄接点击目标会被动态占地挡住。
    for(double offset:{-90.,90.,150.,-150.,180.,0.})
    {
        const auto stop=donkey.Position+Facing(donkey.Yaw+offset)*73.;
        if(Walk.Clear(stop)){Stops[0]=stop;return;}
    }
}

void APaperStage::TickAnimals(double dt)
{
    if(dt<=0 || Animals.IsEmpty() || (DenWatchBeat>=5 && DenWatchBeat<=14))return;
    for(int i=0;i<Animals.Num();++i)
    {
        auto& a=Animals[i];auto* root=a.Root.Get();auto* skin=a.Skin.Get();if(!root || !skin)continue;
        if(a.Destinations.IsEmpty())continue;
        const auto old=a.Position;
        if(Walking && a.Wait>0.)a.Wait=FMath::Max(0.,a.Wait-dt);
        if(Walking && a.Wait<=0. && a.Route.IsEmpty())
        {
            const int count=a.Destinations.Num(),first=a.Random.RandRange(0,count-1);
            for(int trial=0;trial<count;++trial)
            {
                const int place=(first+trial)%count;
                if(place==a.LastPlace || place==a.PreviousPlace)continue;
                const FVector2D offset(a.Random.FRandRange(-25.,25.),a.Random.FRandRange(-25.,25.));
                const auto goal=a.Destinations[place]+offset;
                if(FVector2D::Distance(a.Position,goal)<145. || !PlanAnimalRoute(i,goal))continue;
                a.GoingTo=place;break;
            }
            if(a.Route.IsEmpty())a.Wait=a.Random.FRandRange(.8f,1.6f);
        }
        if(Walking && !a.Route.IsEmpty() && a.Wait<=0.)
        {
            const auto ahead=a.Route[0]-a.Position;const double remaining=ahead.Size();
            const double targetYaw=FMath::RadiansToDegrees(FMath::Atan2(ahead.Y,ahead.X));
            const double yaw=FMath::FixedTurn(a.Yaw,targetYaw,dt*145.);
            if(AnimalCanStand(i,a.Position,yaw))
            {
                a.Yaw=yaw;
                const double error=FMath::Abs(FMath::FindDeltaAngleDegrees(yaw,targetYaw));
                const double desired=a.Cruise*FMath::Clamp((62.-error)/44.,0.,1.)*
                    (a.Route.Num()==1?FMath::Clamp(remaining/21.,.24,1.):1.);
                const double speed=FMath::FInterpConstantTo(a.Speed,desired,dt,a.Cruise*2.8);
                const auto step=FMath::Min(remaining,speed*dt);
                const auto direction=(ahead.GetSafeNormal()+Facing(yaw)*.45).GetSafeNormal();
                const auto next=remaining<=step+.1?a.Route[0]:a.Position+direction*step;
                if(!AnimalCanStand(i,next,yaw)){a.Route.Reset();a.Wait=.7;}
                else
                {
                    a.Position=next;
                    if(a.Position.Equals(a.Route[0],.1))
                    {
                        a.Route.RemoveAt(0);
                        if(a.Route.IsEmpty())
                        {
                            // 只有真正抵达才记作走过。临时被玩家或伙伴挡住仍可重新绕路。
                            a.PreviousPlace=a.LastPlace;a.LastPlace=a.GoingTo;
                            a.Wait=a.Random.FRandRange(1.4f,4.1f);
                        }
                    }
                }
            }
            else{a.Route.Reset();a.Wait=.85;}
        }
        // 骨骼混合只取真实位移；原地观察、转身和受阻时都回到待机。
        a.Speed=FVector2D::Distance(old,a.Position)/dt;
        root->SetRelativeLocationAndRotation(FVector(a.Position,Walk.FloorZ(a.Position)),{0,a.Yaw,0});
        Walk.Animals[i]={a.Position,Facing(a.Yaw),a.HalfLine,a.Radius};
        if(auto* player=skin->GetSingleNodeInstance())
            player->SetBlendSpacePosition({FMath::Clamp(100.*a.Speed/a.Cruise,0.,100.),0,0});
    }
    UpdateAnimalStops();
}
