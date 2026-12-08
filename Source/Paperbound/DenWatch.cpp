#include "PaperStage.h"
#include "Animation/AnimSequence.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Components/DirectionalLightComponent.h"

// 晚饭后的动物直接使用岛上原有的四副骨架。外出时猫独自守灶，返场时恢复岛上的活动位置。
void APaperStage::SetDenWatchBeat(int beat)
{
    if (Scene!=1 || beat==DenWatchBeat || Animals.Num()!=4 || Walk.Animals.Num()!=4) return;
    const int previous=DenWatchBeat;
    const bool home=beat>=5 && beat<=14;
    const bool travelling=beat>=10 && beat<=13;
    if(home && DenStoryPhase!=2) SetDenStoryState(2);
    DenWatchBeat=beat;
    const bool midnight=beat>=5 && beat<=8;
    const bool wasNight=previous>=5 && previous<=8;
    if (Sun && midnight!=wasNight)
    {
        auto* light=Sun->GetLightComponent();
        light->SetLightColor(midnight?FColor(177,195,239):FColor(255,198,150));
        light->SetIntensity(midnight?.74f:3.3f);
    }
    if(home || (previous>=5 && previous<=14))
    {
        // 老驴在院灯西侧歇脚，让出台阶前从石路进院的通道。
        const FVector2D places[]={{504.,150.},{194.,48.},{184.,117.},{5.,185.}};
        const double angles[]={160.,-45.,-95.,0.};
        for(int i=0;i<4;++i)
        {
            auto& animal=Animals[i];
            auto* root=animal.Root.Get();
            if(!root || !animal.Skin.IsValid())continue;
            const bool visible=!home || !travelling || i==3;
            const FVector2D pos=home ? Den::ToWorld(places[i]) : animal.Position;
            const double yaw=home ? angles[i] : animal.Yaw;
            const double z=(home && i==2) ? Den::AnchorZ+231. : Walk.FloorZ(pos);
            root->SetVisibility(visible,true);
            root->SetRelativeLocationAndRotation(FVector(pos,z),FRotator(0.,yaw,0.));
            if(auto* anim=animal.Skin->GetSingleNodeInstance())anim->SetBlendSpacePosition(FVector::ZeroVector);
            // 屋梁高于人物的头，外出的伙伴也不占地。
            const bool onFloor=visible && !(home && i==2);
            Walk.Animals[i]={pos,FVector2D(1.,0.).GetRotated(yaw),animal.HalfLine,onFloor?animal.Radius:-10000.};
        }
        if(!home) UpdateAnimalStops();
    }
    if(Pirates.Num()!=3 || !Pirates[2].Skin.IsValid())return;
    auto& scout=Pirates[2];
    auto* body=scout.Skin.Get();
    ScoutRoute.Reset();
    if (beat<5 || beat>8)
    {
        if(previous>=5 && previous<=8){body->SetVisibility(false,true);scout.State=3;}
        return;
    }
    const FVector2D stations[]={{45.,174.},{163.,36.},{314.,25.},{480.,10.}};
    const auto target=stations[beat-5];
    const bool walkToNext=previous==beat-1 && previous>=4;
    body->SetVisibility(true,true);
    scout.RunSpeed=scout.GaitWeight=scout.Clock=0.;
    scout.Waypoint=0;
    scout.Waiting=false;
    if(!walkToNext)
    {
        // 读档直接恢复本节现场；新一节从上一处用蒙皮步态抵达。
        body->SetRelativeLocationAndRotation(FVector(target,Walk.FloorZ(Den::ToWorld(target))-Den::AnchorZ),
            FRotator(0.,beat==5?90.:0.,0.));
        scout.State=3;
        if(auto* idle=LoadObject<UAnimSequence>(nullptr,*scout.IdlePath))body->PlayAnimation(idle,true);
        return;
    }
    if(beat==5)
    {
        body->SetRelativeLocationAndRotation({191.,8.,Den::RoomZ0},{0.,90.,0.});
        ScoutRoute.Add({126.,64.});
        ScoutRoute.Add({68.,142.});
    }
    if(beat==6)ScoutRoute.Add({111.,138.});
    if(beat==7)ScoutRoute.Add({225.,25.});
    ScoutRoute.Add(target);
    if(beat>5)
    {
        if(auto* fright=LoadObject<UAnimSequence>(nullptr,*scout.StartlePath))
        {
            scout.Clock=0.;
            scout.StartleLength=fright->GetPlayLength();
            scout.State=1;
            body->PlayAnimation(fright,false);
            return;
        }
    }
    scout.State=2;
    if(PirateGaits.IsValidIndex(2) && PirateGaits[2])
    {
        body->PlayAnimation(PirateGaits[2],true);
    }
    else if(auto* run=LoadObject<UAnimSequence>(nullptr,*scout.RunPath))body->PlayAnimation(run,true);
}

