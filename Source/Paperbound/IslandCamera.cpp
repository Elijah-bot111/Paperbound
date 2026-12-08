#include "PaperStage.h"
#include "DenLayout.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

// 自由环视围绕角色胸口平滑改变方位。停止拖动后保留玩家选择的方向。
void APaperStage::Aim(double yawDelta, double pitchDelta)
{
    if(StoryShot.Active || (FMath::IsNearlyZero(yawDelta) && FMath::IsNearlyZero(pitchDelta))) return;
    Arrival=0.;
    Look=FRotator::NormalizeAxis(Look+yawDelta);
    TargetPitch=FMath::Clamp(TargetPitch+pitchDelta,-68.,22.);
}
void APaperStage::Zoom(double steps)
{
    if(StoryShot.Active)return;
    Arrival=0.;
    if (Overview) Overview=false;
    TargetArm=FMath::Clamp(TargetArm*FMath::Pow(.86,steps),165.,Scene==0 ? 450. : 720.);
}
void APaperStage::ToggleIslandView()
{
    if (Scene==1 && !StoryShot.Active) { Arrival=0.; Overview=!Overview; }
}
void APaperStage::LandOnPage() { if(Scene==1) { Arrival=2.25; VistaBlend=1.; SafeArm=9100.; } }

void APaperStage::UpdateCamera(double dt)
{
    if(Scene>=3)
    {
        if(Character) Character->SetVisibility(true,true);
        const double yaw=FMath::Clamp(Look,-7.,7.);
        CameraYaw=dt>0. ? FMath::FInterpTo(CameraYaw,yaw,dt,6.) : yaw;
        Camera->SetRelativeLocationAndRotation(FVector(-800+Walk.Pos.X*.07,Walk.Pos.Y*.075,236+Walk.Pos.X*.014),FRotator(-10+FMath::Clamp((TargetPitch+14.)*.24,-5.,5.),CameraYaw,0));
        Camera->SetFieldOfView(58.f);return;
    }
    const double ease=dt>0. ? 1.-FMath::Exp(-11.*dt) : 1.;
    CameraYaw=FRotator::NormalizeAxis(CameraYaw+ease*FMath::FindDeltaAngleDegrees(CameraYaw,Look));
    Pitch=FMath::Lerp(Pitch,TargetPitch,ease); Arm=FMath::Lerp(Arm,TargetArm,ease);
    const FVector foot(Walk.Pos.X,Walk.Pos.Y,Walk.FloorZ(Walk.Pos));
    const FVector pivot=foot+FVector(Walk.Velocity*.105,101.*HeroScale);
    FollowPivot=FMath::Lerp(FollowPivot,pivot,dt>0. ? 1.-FMath::Exp(-9.*dt) : 1.);
    if (!Axis.IsNearlyZero() || !Walk.Path.IsEmpty()) { Arrival=0.; Overview=false; }
    Arrival=FMath::Max(0.,Arrival-dt);
    const double vista=Overview ? 1. : FMath::SmoothStep(0.,1.,Arrival/2.25);
    VistaBlend=FMath::Lerp(VistaBlend,vista,dt>0. ? 1.-FMath::Exp(-(Overview?3.8:5.5)*dt) : 1.);
    const FVector center=Scene==1 ? FVector(400,0,-260) : FVector(0,0,55);
    const FVector focus=FMath::Lerp(FollowPivot,center,VistaBlend);
    const FRotator angle(FMath::Lerp(Pitch,-21.+(Pitch+14.)*.42,VistaBlend),CameraYaw,0);
    const FVector back=-angle.Vector();
    const double wanted=FMath::Lerp(Arm,Scene==1 ? 9100. : 3160.,VistaBlend);
    double clear=wanted;
    if (VistaBlend<.40)
    {
        FHitResult hit;
        FCollisionQueryParams query(SCENE_QUERY_STAT(BookCamera),true,Scene==0 ? nullptr : this);
        if(GetWorld()->SweepSingleByChannel(hit,focus,focus+back*wanted,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(18.f),query))
            clear=FMath::Clamp(double(hit.Distance)-5.,20.,wanted);
        if (Scene==0)
        {
            for(int i=1;i<=36;++i)
            {
                const double t=clear*i/36.;const FVector p=focus+back*t;
                const double rafters=486.-234.*FMath::Abs(p.Y)/409.-24.;
                if(p.X< -612 || p.X>366 || FMath::Abs(p.Y)>386 || p.Z>rafters)
                { clear=FMath::Max(20.,t-clear/36.);break; }
            }
        }
        else
        {
            // 强盗屋的外壳是单层表面，没有可靠的碰撞；沿视线按解析遮挡步进，镜头会被门框和墙拉回屋内。
            for (int i = 1; i <= 60; ++i)
            {
                const double t = wanted * i / 60.;
                const FVector p = focus + back * t;
                if (!Den::InRegion(FVector2D(p))) continue;
                const FVector local=Den::ToLocal(p);
                bool blocked=Den::Solid(local,Walk.DenDoorOpen);
                if(!blocked && Den::AtGalleryRail(FVector2D(local)))
                {
                    const double railBase=Den::GalleryHeight(local.Y,Walk.MillGround(FVector2D(p)));
                    blocked=local.Z>=railBase-2. && local.Z<=railBase+65.;
                }
                if (blocked)
                {
                    clear = FMath::Min(clear, FMath::Max(20., t - wanted / 60.));
                    break;
                }
            }
        }
        // 地表、桥面与导航共用高度，向上看时镜头也不会钻进坡地。
        for(int i=1;i<=30;++i)
        {
            const double t=clear*i/30.; const FVector p=focus+back*t;
            if(p.Z<Walk.FloorZ(FVector2D(p))+14.) {clear=FMath::Max(20.,t-clear/30.);break;}
        }
    }
    SafeArm=clear<SafeArm || dt<=0. ? clear : FMath::Lerp(SafeArm,clear,1.-FMath::Exp(-9.*dt));
    const FVector eye=focus+back*SafeArm;
    // 门边退无可退时，隐藏离近裁面太近的身体，退出遮挡后恢复。
    if(Character)
    {
        const FVector head=foot+FVector(0,0,118.*HeroScale);
        const FVector chest=foot+FVector(0,0,53.*HeroScale);
        const double space=FMath::PointDistToSegment(eye,chest,head);
        const bool visible=!HeroHidden && space>(Character->IsVisible()?56.:70.);
        if(visible!=Character->IsVisible()) Character->SetVisibility(visible,true);
    }
    Camera->SetRelativeLocationAndRotation(eye,angle);
    Camera->SetFieldOfView(Scene==0 ? 66.f : 67.f);
}
