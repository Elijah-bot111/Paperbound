#include "PaperStage.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"

// 用同一个旋转中心连接两台机位。即使玩家从人物另一侧触发，也不会直线穿过阿禾。
FVector BlendEye(FVector start,FVector end,FVector pivot,double t)
{
    const FVector a=start-pivot,b=end-pivot;
    if(a.IsNearlyZero() || b.IsNearlyZero())return FMath::Lerp(start,end,t);
    const FRotator aa=a.Rotation(),bb=b.Rotation();
    const FRotator at(FMath::Lerp(aa.Pitch,bb.Pitch,t),aa.Yaw+FMath::FindDeltaAngleDegrees(aa.Yaw,bb.Yaw)*t,0.);
    return pivot+at.Vector()*FMath::Lerp(a.Size(),b.Size(),t);
}

FVector APaperStage::SafeStoryEye(FVector anchor,FVector eye,bool checkGround) const
{
    const FTransform stage=GetActorTransform();
    auto usable=[&](FVector world)
    {
        const FVector p=stage.InverseTransformPosition(world);
        if(checkGround && p.Z<Walk.FloorZ(FVector2D(p))+13.)return false;
        if(Scene!=0)return true;
        return p.X>=-614. && p.X<=367. && FMath::Abs(p.Y)<=389.
            && p.Z<466.-234.*FMath::Abs(p.Y)/409.;
    };
    const FVector ray=eye-anchor;
    const double length=ray.Size();
    if(length<1.)return anchor;
    double fraction=1.;
    const FCollisionQueryParams query(SCENE_QUERY_STAT(StoryGestureCamera),true,Scene==0?nullptr:this);
    FHitResult hit;
    // 起点球体若已陷进桌面、书脊或门扇，命中距离为零会把机位压回锚点、镜头直接朝天；这种起点穿透不参与避障。
    if(GetWorld()->SweepSingleByChannel(hit,anchor,eye,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(9.f),query) &&
       !hit.bStartPenetrating)
        fraction=FMath::Max(0.,(double(hit.Distance)-4.)/length);
    const int samples=FMath::Clamp(FMath::CeilToInt(length*fraction/14.),1,160);
    for(int i=1;i<=samples;++i)
        if(!usable(anchor+ray*(fraction*i/samples)))
            return anchor+ray*(fraction*(i-1)/samples);
    return anchor+ray*fraction;
}

void APaperStage::StartStoryCamera(EStoryGesture gesture,FVector worldContact,double durationSeconds)
{
    if(!Camera || durationSeconds<=0. || worldContact.ContainsNaN())return;
    const FTransform base=StoryShot.Active?StoryShot.Normal:Camera->GetComponentTransform();
    const float baseFov=StoryShot.Active?StoryShot.NormalFov:Camera->FieldOfView;
    StoryShot=FStoryShot{};
    auto& shot=StoryShot;
    shot.Active=true;
    shot.Gesture=gesture;
    shot.Length=durationSeconds;
    shot.From=Camera->GetComponentTransform();
    shot.FromFov=Camera->FieldOfView;
    shot.Normal=base;shot.NormalFov=baseFov;
    shot.Contact=worldContact;
    const FVector foot=GetActorTransform().TransformPosition({Walk.Pos.X,Walk.Pos.Y,Walk.FloorZ(Walk.Pos)});
    shot.Forward=(worldContact-foot).GetSafeNormal2D();
    if(shot.Forward.IsNearlyZero())shot.Forward=FRotator(0,Walk.Yaw,0).Vector();
    shot.Right=FVector::CrossProduct(FVector::UpVector,shot.Forward).GetSafeNormal();
    const FVector anchor=FMath::Lerp(foot+FVector(0,0,82),worldContact,.48)+FVector(0,0,21);
    // 优先玩家所在侧；若柱子或树干挡住该侧，就在动作开始前选定另一侧。
    if(FVector::DotProduct(shot.From.GetLocation()-anchor,shot.Right)<0.)shot.Right*=-1.;
    const FVector side=shot.Right*121.,offset=shot.Forward*(-22.)+FVector(0,0,43.);
    const double same=FVector::Distance(SafeStoryEye(anchor,anchor+offset+side),anchor);
    const double opposite=FVector::Distance(SafeStoryEye(anchor,anchor+offset-side),anchor);
    if(opposite>same+25.)shot.Right*=-1.;
}

void APaperStage::EndStoryCamera(bool immediate)
{
    auto& shot=StoryShot;
    if(!shot.Active || !Camera)return;
    if(immediate)
    {
        Camera->SetWorldLocationAndRotation(shot.Normal.GetLocation(),shot.Normal.GetRotation());
        Camera->SetFieldOfView(shot.NormalFov);
        shot=FStoryShot{};
    }
    else if(!shot.Returning)
    {
        shot.From=Camera->GetComponentTransform();shot.FromFov=Camera->FieldOfView;
        shot.Returning=true;shot.Clock=0.;
    }
}

// 常态环视先照常计算，供退镜使用。剧情机位只覆盖本帧相机，从不写回玩家的朝向和滚轮距离。
void APaperStage::UpdateStoryCamera(double dt)
{
    auto& s=StoryShot;
    if(!s.Active)return;
    s.Normal=Camera->GetComponentTransform();s.NormalFov=Camera->FieldOfView;
    s.Clock+=dt;
    const FVector foot=GetActorTransform().TransformPosition({Walk.Pos.X,Walk.Pos.Y,Walk.FloorZ(Walk.Pos)});
    const FVector chest=foot+FVector(0,0,82);
    const FVector anchor=FMath::Lerp(chest,s.Contact,.48)+FVector(0,0,21);
    FVector end=anchor,look=anchor;
    double fov=56.,blend=1.;
    if(s.Returning)
    {
        if(s.Clock>=.53) {s=FStoryShot{};return;}
        blend=FMath::SmoothStep(0.,.53,s.Clock);
        end=s.Normal.GetLocation();
        look=end+s.Normal.GetRotation().GetForwardVector()*FVector::Distance(end,anchor);
        fov=s.NormalFov;
    }
    else
    {
        const double progress=FMath::Clamp(s.Clock/s.Length,0.,1.);
        const double move=FMath::SmoothStep(.18,.89,progress);
        blend=FMath::SmoothStep(0.,.30,progress);
        FVector hand=s.Contact;
        if(GestureClip)
        {
            const FVector actual=StoryGestureHand(false)*.56+StoryGestureHand(true)*.44;
            if(FVector::DistSquared(actual,s.Contact)<FMath::Square(110.))hand=actual;
        }
        // 主体是手边道具，骨骼位置只轻微参与构图；揉鞋、敲拍时画面不会追着手腕抖。
        const FVector detail=FMath::Lerp(s.Contact,hand,.20);
        switch(s.Gesture)
        {
        case EStoryGesture::TurnPage:
            look=FMath::Lerp(FMath::Lerp(chest,s.Contact,.42),detail+FVector(0,0,1),move);
            end=FMath::Lerp(chest-s.Forward*124+s.Right*148+FVector(0,0,72),
                s.Contact-s.Forward*20+s.Right*80+FVector(0,0,68),move);
            fov=FMath::Lerp(61.,46.,move);break;
        case EStoryGesture::OpenGate:
            look=FMath::Lerp(detail,FMath::Lerp(chest,s.Contact,.66)+s.Forward*54+FVector(0,0,1),move);
            end=FMath::Lerp(s.Contact-s.Forward*45+s.Right*94+FVector(0,0,36),
                chest-s.Forward*211+s.Right*108+FVector(0,0,69),move);
            fov=FMath::Lerp(46.,64.,move);break;
        case EStoryGesture::PlayTune:
            look=FMath::Lerp(chest,s.Contact,.45)+FVector(0,0,4);
            end=chest+s.Right*FMath::Lerp(167.,141.,move)+s.Forward*FMath::Lerp(-53.,14.,move)+FVector(0,0,35);
            fov=FMath::Lerp(60.,53.,move);break;
        case EStoryGesture::FitShoe:
            look=FMath::Lerp(FMath::Lerp(chest,s.Contact,.56),detail,move);
            // 从鞋锥所在一侧俯看鞋口，阿禾的肩膀与鞋楦分列画面两边。
            end=look+FMath::Lerp(FVector(29,146,124),FVector(26,92,85),move);
            fov=FMath::Lerp(49.,42.,move);break;
        case EStoryGesture::TendLamp:
            look=FMath::Lerp(FMath::Lerp(chest,s.Contact,.68),detail+FVector(0,0,9),move);
            // 让托灯的手在孩子侧前方显出轮廓，高机位以雪地为底。
            end=look+FMath::Lerp(FVector(25,146,143),FVector(23,89,111),move);
            fov=FMath::Lerp(48.,42.,move);break;
        }
    }
    // 两个纸景章节沿走廊中轴推进，避免绕到绘景侧边。其余房间可以绕主体运镜。
    const bool alongAisle=s.Gesture==EStoryGesture::FitShoe || s.Gesture==EStoryGesture::TendLamp;
    const FVector path=alongAisle?FMath::Lerp(s.From.GetLocation(),end,blend):BlendEye(s.From.GetLocation(),end,anchor,blend);
    const FVector eye=SafeStoryEye(anchor,path);
    const FVector previousAim=s.From.GetLocation()+s.From.GetRotation().GetForwardVector()*FVector::Distance(s.From.GetLocation(),anchor);
    const FVector aim=FMath::Lerp(previousAim,look,blend);
    Camera->SetWorldLocationAndRotation(eye,(aim-eye).Rotation());
    Camera->SetFieldOfView(FMath::Lerp(double(s.FromFov),fov,blend));
    if(Character)
    {
        const double distance=FMath::PointDistToSegment(eye,foot+FVector(0,0,37),foot+FVector(0,0,116));
        const bool visible=distance>33.;
        if(Character->IsVisible()!=visible)Character->SetVisibility(visible,true);
    }
    if(!s.Returning && s.Clock>=s.Length)EndStoryCamera();
}
