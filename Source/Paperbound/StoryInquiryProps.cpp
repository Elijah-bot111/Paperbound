#include "StoryInquirySites.h"
#include "PaperStage.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

void PlaceStoryInquiryProps(APaperStage& Stage,int Scene,TArray<TObjectPtr<USceneComponent>>& Parts)
{
    if(Scene<1 || Scene>3)
        return;

    // 尺寸表示玩家需要绕开的底座。摆在窗台上的篮子复用原桌子的碰撞。
    struct FProp
    {
        const TCHAR* Mesh;
        FVector2D HalfFootprint;
        double Elevation;
    };
    static const FProp Props[3][3]={
        {{TEXT("SM_WindRack"),{7,42},0}, {TEXT("SM_LetterSign"),{9,9},0}, {TEXT("SM_BridgeLamp"),{14,15},0}},
        {{TEXT("SM_LeatherCase"),{14,19},0}, {TEXT("SM_WaxSpools"),{10,16},0}, {TEXT("SM_GiftBasket"),{0,0},56.5}},
        {{TEXT("SM_BreadHamper"),{12,18},0}, {TEXT("SM_RootNiche"),{20,20},0}, {TEXT("SM_WatersideLight"),{16,17},0}}
    };
    for(int Index=0;Index<3;++Index)
    {
        const FProp& Prop=Props[Scene-1][Index];
        const FString Path=FString::Printf(TEXT("/Game/Mill/Inquiry/%s.%s"),Prop.Mesh,Prop.Mesh);
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
        if(!ensureMsgf(Mesh,TEXT("Missing physical story prop: %s"),*Path))
            continue;
        const FVector2D Position(InquirySite(Scene,Index).Mark);
        auto* Component=NewObject<UStaticMeshComponent>(&Stage);
        Stage.AddInstanceComponent(Component);
        Component->SetupAttachment(Stage.GetRootComponent());
        Component->SetStaticMesh(Mesh);
        Component->SetRelativeLocation(FVector(Position,Stage.Walk.FloorZ(Position)+Prop.Elevation));
        Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Component->ComponentTags.Add(TEXT("StoryInquiryProp"));
        Component->RegisterComponent();
        Parts.Add(Component);
        if(!Prop.HalfFootprint.IsNearlyZero())
            Stage.Walk.Walls.Add({Position,Prop.HalfFootprint});
    }
}

