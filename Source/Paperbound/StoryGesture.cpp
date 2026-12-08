#include "PaperStage.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/BlendSpace1D.h"
#include "Components/SkeletalMeshComponent.h"

// 交互前用碎步转向，镜头与手部动作等角色正对道具后才开始。
bool APaperStage::FaceInteraction(double targetYaw,double dt)
{
    const double angle = FMath::FindDeltaAngleDegrees(Walk.Yaw,targetYaw);
    const double step = FMath::Min(FMath::Abs(angle), dt*300.);
    Walk.Yaw += FMath::Sign(angle)*step;
    if (dt>0.) PivotStride = FMath::Clamp(step/(dt*300.),0.,1.)*.58;
    Character->SetRelativeRotation(FRotator(0,Walk.Yaw,0));
    return FMath::Abs(angle)-step < .05;
}

bool APaperStage::PlayStoryGesture(EStoryGesture gesture,bool backwards)
{
    if(!AheMesh)return false;
    static const TCHAR* names[]={TEXT("TurnPage"),TEXT("PlayTune"),TEXT("FitShoe"),TEXT("TendLamp"),TEXT("OpenGate")};
    const int index=static_cast<int>(gesture);
    if(index<0 || index>=UE_ARRAY_COUNT(names))return false;
    const FString name=FString("AheARP_")+names[index];
    const FString path=TEXT("/Game/Characters/Ahe/AutoRig/")+name+TEXT(".")+name;
    auto* clip=LoadObject<UAnimSequence>(nullptr,*path);
    if(!ensureMsgf(clip,TEXT("缺少阿禾的剧情动作 %s"),*name))return false;
    GestureClip=clip;
    ClosingLeaf=backwards;
    AheMesh->PlayAnimation(clip,false);
    if(auto* player=AheMesh->GetSingleNodeInstance()){player->SetPlayRate(backwards?-1.f:1.f);player->SetPosition(backwards?clip->GetPlayLength():0.f,false);}
    return true;
}
void APaperStage::StopStoryGesture()
{
    if(!GestureClip)return;
    ClearStoryHandProps();
    GestureClip=nullptr;
    ClosingLeaf=false;
    if(AheMesh)AheMesh->PlayAnimation(Gaits?static_cast<UAnimationAsset*>(Gaits.Get()):IdleClip.Get(),true);
}
FVector APaperStage::StoryGestureHand(bool left) const
{
    if(!AheMesh)return GetActorLocation();
    return AheMesh->GetSocketLocation(left?FName(TEXT("hand_L")):FName(TEXT("hand_R")));
}
