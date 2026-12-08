#include "PaperStage.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
struct FHandStation
{
    EStoryGesture Gesture;
    const TCHAR* Bench;
    const TCHAR* Tool;
    FVector Rest,Focus;
    FVector2D Mid,Half;
};
const FHandStation Stations[]={
    {EStoryGesture::PlayTune,TEXT("Soundboard"),TEXT("MusicMallet"),{10.6,14.,58.8},{27.,4.,48.},{26.,0.},{14.,18.}},
    {EStoryGesture::FitShoe,TEXT("ShoeClamp"),TEXT("StitchAwl"),{14.,12.,53.4},{25.,-1.5,48.5},{26.,0.},{12.,15.}},
    {EStoryGesture::TendLamp,TEXT("LanternStand"),TEXT("StarLantern"),{21.,5.,58.},{20.,4.,58.},{21.,5.},{9.,9.}}
};
}

// 工作台在探索时就可见。工具休息时搁在木叉、鞋锥套或灯座上，每章只创建一套。
void APaperStage::DressStoryHandProps()
{
    StoryWorkbench=nullptr;StoryHandTool=nullptr;
    if(Scene<1 || Scene>3)return;
    const FHandStation& station=Stations[Scene-1];
    const FVector2D dock=Stops[1];
    const FVector surface(dock,Walk.FloorZ(dock));
    auto spawn=[&](const TCHAR* asset,FName tag,const FVector& where){
        const FString path=FString::Printf(TEXT("/Game/Mill/Handwork/SM_%s.SM_%s"),asset,asset);
        auto* mesh=LoadObject<UStaticMesh>(nullptr,*path);
        if(!ensureMsgf(mesh,TEXT("未导入故事道具 %s"),asset))return static_cast<UStaticMeshComponent*>(nullptr);
        auto* part=NewObject<UStaticMeshComponent>(this);
        AddInstanceComponent(part);part->SetupAttachment(GetRootComponent());
        part->SetStaticMesh(mesh);part->SetRelativeLocation(where);
        part->SetCollisionEnabled(ECollisionEnabled::NoCollision);part->ComponentTags.Add(tag);
        part->RegisterComponent();Scenery.Add(part);return part;
    };
    StoryToolRest=surface+station.Rest;
    StoryWorkbench=spawn(station.Bench,TEXT("StoryWorkBench"),surface);
    StoryHandTool=spawn(station.Tool,TEXT("StoryHandTool"),StoryToolRest);
    if(!StoryWorkbench || !StoryHandTool)return;
    // 矮台可以探手够到，步行碰撞按支撑轮廓和实际腿部半径计算。
    Walk.Walls.Add({dock+station.Mid,station.Half,8.});
    Marks[1]=surface+station.Focus+FVector(0,0,13);
}

FVector APaperStage::PrepareStoryHandProps(EStoryGesture gesture)
{
    if(!StoryWorkbench || !StoryHandTool || Scene<1 || Scene>3 || Stations[Scene-1].Gesture!=gesture)
        return GetActorTransform().TransformPosition(LocationOf(1));
    ClearStoryHandProps();
    return StoryWorkbench->GetComponentTransform().TransformPosition(Stations[Scene-1].Focus);
}

void APaperStage::PoseStoryHandProps(EStoryGesture gesture,double elapsed)
{
    if(!StoryWorkbench || !StoryHandTool || Scene<1 || Scene>3 || Stations[Scene-1].Gesture!=gesture)return;
    const FTransform base=StoryWorkbench->GetComponentTransform();
    const FVector wrist=base.InverseTransformPosition(StoryGestureHand(false));
    FVector handle;
    FQuat orientation=FQuat::Identity;
    double grip=0.;
    switch(gesture)
    {
    case EStoryGesture::PlayTune:
        // 粗绳缠柄压在掌心，锤头位于柄前。三个低点分别接触排列在台面上的音条。
        grip=FMath::SmoothStep(.17,.42,elapsed)*(1.-FMath::SmoothStep(1.79,1.99,elapsed));
        handle=wrist+FVector(2.7,-.55,-1.9);
        handle.Z=FMath::Max(55.45,handle.Z);
        break;
    case EStoryGesture::FitShoe:
    {
        // 鞋楦被铜夹夹在工作台上。右手拿起锥子沿鞋侧走针，左手按在鞋帮。
        grip=FMath::SmoothStep(.21,.46,elapsed)*(1.-FMath::SmoothStep(1.53,1.85,elapsed));
        handle=wrist+FVector(3.4,-.3,.4);
        // 柄沿手掌试探，针尖落到鞋帮靠玩家一侧的缝线上，离开时随手拔出。
        const FVector tip(1.6,-6.3,-4.5);
        const double pass=FMath::SmoothStep(.72,1.44,elapsed);
        const FVector seam(20.5+3.4*pass,2.25,48.3-.8*pass);
        const FVector direction=(seam-handle).GetSafeNormal();
        orientation=FQuat::FindBetweenNormals(tip.GetSafeNormal(),direction);
        const double stitch=FMath::SmoothStep(.54,.74,elapsed)*(1.-FMath::SmoothStep(1.42,1.58,elapsed));
        const double draw=1.7*FMath::Square(FMath::Sin(PI*pass));
        handle=FMath::Lerp(handle,seam-direction*(tip.Size()+draw),stitch);
        break;
    }
    case EStoryGesture::TendLamp:
        // 提手先碰掌心才离开灯座。返回时把底座放平，再松开手柄。
        grip=FMath::SmoothStep(.63,.82,elapsed)*(1.-FMath::SmoothStep(1.54,1.86,elapsed));
        handle=wrist+FVector(3.7,-1.4,.30);
        handle.Z=FMath::Max(58.,handle.Z);
        break;
    default:return;
    }
    const FVector local=FMath::Lerp(Stations[Scene-1].Rest,handle,grip);
    StoryHandTool->SetWorldLocationAndRotation(base.TransformPosition(local),base.GetRotation()*FQuat::Slerp(FQuat::Identity,orientation,grip));
}

void APaperStage::ClearStoryHandProps()
{
    if(IsValid(StoryHandTool))StoryHandTool->SetRelativeLocationAndRotation(StoryToolRest,FRotator::ZeroRotator);
}

