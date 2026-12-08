#include "PaperStage.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Components/SkeletalMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"

namespace
{
// 后窗朝西。落脚点取自原始蒙皮背部截面，而非包含耳朵和尾巴的外框。
struct FClimb { int Animal; const TCHAR* Name; FVector2D Start, End; double Back, Pitch, Yaw, Begin, Duration, Arc; };
const FClimb Quartet[]={
    {0,TEXT("OldDonkey"),{-224.,0.},{-224.,0.},0.,0.,0.,0.,.8,0.},
    {1,TEXT("LaneHound"),{-310.,-32.},{-264.,0.},78.9,20.,0.,.72,.85,35.},
    {3,TEXT("Cat"),{-289.,45.},{-284.,-3.},111.75,18.,0.,1.58,.84,32.},
    {2,TEXT("LaneRooster"),{-311.,-60.},{-293.5,3.},126.9,6.,-75.,2.40,1.02,45.}
};
constexpr double ChorusAt=3.5, RevealDoor=4.35, ReturnAt=9.6;
}

void APaperStage::SetDenStoryState(int phase)
{
    if (Scene!=1 || DenStoryPhase==phase) return;
    if (phase==0 || phase==2)
    {
        DenStoryPhase=phase;
        DenConcertClock=-1.;
        if (IsValid(ConcertVoice)) ConcertVoice->Stop();
        ConcertVoice=nullptr;
        for (auto& skin:ConcertAnimals) if(IsValid(skin)) { Scenery.Remove(skin.Get()); skin->DestroyComponent(); }
        ConcertAnimals.Reset();
        DenAligning=false;
        DenPush=0.;
        DenDoorAngle=DenDoorTarget=phase==2 ? 1. : 0.;
        if (phase==0)
        {
            SetDenWatchBeat(-1);
            CalmPirates();
            Walk.Walls.RemoveAll([](const StoryObstacle& wall){
                const auto at=Den::ToLocal(wall.Mid);
                return at.Equals({189.,88.75},.01) || at.Equals({194.9,-81.1},.01);
            });
            Walk.DenDoorOpen=false;
        }
        SetPiratesVisible(phase==0);
        AnimateDen(0.);
        return;
    }
    if (DenStoryPhase!=0 || Animals.Num()!=4) return;
    DenStoryPhase=1;
    DenConcertClock=0.;
    Walk.Stop();
    for (const auto& part:Quartet)
    {
        auto* original=Animals[part.Animal].Skin.Get();
        if (!original) continue;
        auto* skin=NewObject<USkeletalMeshComponent>(this);
        AddInstanceComponent(skin);
        skin->SetupAttachment(DenRoot);
        skin->SetSkeletalMesh(original->GetSkeletalMeshAsset());
        skin->ComponentTags.Add(TEXT("BremenMusician"));
        for(int slot=0;slot<original->GetNumMaterials();++slot) skin->SetMaterial(slot,original->GetMaterial(slot));
        skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        skin->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        skin->RegisterComponent();
        Scenery.Add(skin);
        ConcertAnimals.Add(skin);
        const FString base=FString(TEXT("/Game/Mill/Animals/"))+part.Name+TEXT("/Idle_")+part.Name;
        if (part.Animal==0)
        {
            if(auto* brace=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Mill/Animals/OldDonkey/Brace_OldDonkey.Brace_OldDonkey")))
            { skin->PlayAnimation(brace,false); continue; }
        }
        if(auto* idle=LoadObject<UAnimSequence>(nullptr,*(base+TEXT(".Idle_")+part.Name))) skin->PlayAnimation(idle,true);
    }
    TickDenConcert(0.);
}

void APaperStage::TickDenConcert(double dt)
{
    if (DenConcertClock<0.) return;
    const double old=DenConcertClock;
    DenConcertClock+=dt;
    const double floor=Walk.FloorZ(Den::ToWorld(Quartet[0].End));
    for(int i=0;i<ConcertAnimals.Num();++i)
    {
        auto* skin=ConcertAnimals[i].Get();
        const auto& part=Quartet[i];
        const double u=FMath::Clamp((DenConcertClock-part.Begin)/part.Duration,0.,1.);
        const FVector2D pos=FMath::Lerp(part.Start,part.End,FMath::SmoothStep(0.,1.,u));
        const double startZ=Walk.FloorZ(Den::ToWorld(part.Start));
        const double z=FMath::Lerp(startZ,floor+part.Back,u)+4.*u*(1.-u)*part.Arc;
        // 驴撑窗后背脊前高后低。落地前逐渐抬起胸口，让每只爪有自己的接触点。
        const double settle=FMath::SmoothStep(.12,.92,u);
        skin->SetRelativeLocationAndRotation(FVector(pos,z-Den::AnchorZ),FRotator(part.Pitch*settle,part.Yaw*settle,0.));
        if(i==2 && old<part.Begin && DenConcertClock>=part.Begin && CatLeap)
        {
            skin->PlayAnimation(CatLeap,false);
            if(auto* player=skin->GetSingleNodeInstance())player->SetPlayRate(CatLeap->GetPlayLength()/part.Duration);
        }
    }
    if(old<ChorusAt && DenConcertClock>=ChorusAt)
    {
        if (MusicEnabled && GetWorld()->AllowAudioPlayback())
            if (auto* sound=LoadObject<USoundWave>(nullptr,TEXT("/Game/Audio/Music/S_ForestQuartet.S_ForestQuartet")))
                ConcertVoice=UGameplayStatics::SpawnSound2D(this,sound,.66f);
        DenDoorTarget=1.;
        ScarePirates();
    }
    if(DenConcertClock>=ReturnAt)
    {
        DenConcertClock=-1.;
        for(auto& skin:ConcertAnimals)skin->SetVisibility(false,true);
    }
}

void APaperStage::FrameDenConcert()
{
    if (CutsceneActive || StoryShot.Active || DenConcertClock<0.) return;
    FVector eye,look;
    if(DenConcertClock<ChorusAt-.12)
    {
        const double rise=FMath::SmoothStep(.4,3.3,DenConcertClock);
        const double z=Walk.FloorZ(Den::ToWorld(Quartet[0].End))-Den::AnchorZ;
        eye={-384.,-345.+20.*rise,z+104.+30.*rise};
        look={-205.,-1.,z+55.+44.*rise};
    }
    else if(DenConcertClock<RevealDoor+.58)
    {
        eye={140.,245.,238.}; look={64.,-13.,117.};
    }
    else
    {
        const double pull=FMath::SmoothStep(RevealDoor,ReturnAt,DenConcertClock);
        eye={570.+130.*pull,-30.-25.*pull,175.};
        look={215.+145.*pull,0.,117.-32.*pull};
    }
    eye=Den::ToWorld(eye);look=Den::ToWorld(look);
    Camera->SetWorldLocationAndRotation(eye,(look-eye).Rotation());
    Camera->SetFieldOfView(DenConcertClock>=ChorusAt-.12 && DenConcertClock<RevealDoor+.58?82.f:54.f);
}
