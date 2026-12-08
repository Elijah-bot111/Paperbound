#include "PaperStage.h"
#include "StoryCutscene.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"

// 锚点与坐标架每帧按主角与道具的实际位置重算，镜头只覆盖本帧相机，不写回玩家的朝向和滚轮距离。
void APaperStage::CutsceneFrame(const FCutsceneShot &shot, FVector &anchor, FVector &forward, FVector &right) const
{
    const FTransform stage = GetActorTransform();
    const FVector foot = stage.TransformPosition({Walk.Pos.X, Walk.Pos.Y, Walk.FloorZ(Walk.Pos)});
    switch (shot.Anchor)
    {
    case ECutsceneAnchor::Chest: anchor = foot + FVector(0, 0, 82); break;
    case ECutsceneAnchor::Head: anchor = foot + FVector(0, 0, 116); break;
    case ECutsceneAnchor::Spot: anchor = stage.TransformPosition(LocationOf(shot.Spot)); break;
    case ECutsceneAnchor::Page: anchor = StoryPageContact(); break;
    case ECutsceneAnchor::Latch: anchor = stage.TransformPosition(GardenLatchContact()); break;
    case ECutsceneAnchor::Fixed:
        anchor = stage.TransformPosition(shot.Fixed);
        if (shot.Ground)
            anchor.Z = Walk.FloorZ(FVector2D(shot.Fixed.X, shot.Fixed.Y));
        break;
    }
    const double yaw = shot.Yaw < 0 ? Walk.Yaw : shot.Yaw;
    forward = stage.TransformVectorNoScale(FRotator(0, yaw, 0).Vector());
    right = FVector::CrossProduct(FVector::UpVector, forward).GetSafeNormal();
}

void APaperStage::StartCutsceneCamera(const FCutscene *cutscene)
{
    if (!Camera || !cutscene || cutscene->Shots.IsEmpty())
        return;
    EndStoryCamera(true);
    CutsceneData = cutscene;
    CutsceneTime = 0;
    CutsceneIndex = INDEX_NONE;
    CutsceneLastValid = false;
    CutsceneReturning = false;
    CutsceneActive = true;
}

void APaperStage::SetCutsceneTime(double t)
{
    CutsceneTime = t;
}

void APaperStage::EndCutsceneCamera(bool immediate)
{
    if (!CutsceneActive)
        return;
    if (immediate)
    {
        CutsceneActive = false;
        CutsceneData = nullptr;
        CutsceneReturning = false;
        return;
    }
    if (!CutsceneReturning && Camera)
    {
        CutsceneFrom = CutsceneLastValid ? CutsceneLast : Camera->GetComponentTransform();
        CutsceneFromFov = CutsceneLastValid ? CutsceneLastFov : Camera->FieldOfView;
        CutsceneReturning = true;
        CutsceneReturnClock = 0;
    }
}

void APaperStage::UpdateCutsceneCamera(double dt)
{
    if (!CutsceneActive || !Camera)
        return;
    const FTransform normal = Camera->GetComponentTransform();
    const float normalFov = Camera->FieldOfView;
    if (CutsceneReturning)
    {
        CutsceneReturnClock += dt;
        if (Character && !Character->IsVisible())
            Character->SetVisibility(true, true);
        if (CutsceneReturnClock >= .6)
        {
            CutsceneActive = false;
            CutsceneData = nullptr;
            CutsceneReturning = false;
            return;
        }
        const double k = FMath::SmoothStep(0., .6, CutsceneReturnClock);
        const FVector from = CutsceneFrom.GetLocation(), to = normal.GetLocation();
        const double reach = FVector::Distance(from, to);
        const FVector aimFrom = from + CutsceneFrom.GetRotation().GetForwardVector() * reach;
        const FVector aimTo = to + normal.GetRotation().GetForwardVector() * reach;
        const FVector eye = FMath::Lerp(from, to, k), aim = FMath::Lerp(aimFrom, aimTo, k);
        Camera->SetWorldLocationAndRotation(eye, (aim - eye).Rotation());
        Camera->SetFieldOfView(FMath::Lerp(double(CutsceneFromFov), double(normalFov), k));
        return;
    }
    const FCutscene &c = *CutsceneData;
    const double t = FMath::Clamp(CutsceneTime, 0., c.Length);
    int index = 0;
    for (int i = 0; i < c.Shots.Num(); ++i)
        if (c.Shots[i].Start <= t)
            index = i;
    const FCutsceneShot &shot = c.Shots[index];
    if (index != CutsceneIndex)
    {
        CutsceneIndex = index;
        CutsceneFrom = CutsceneLastValid ? CutsceneLast : normal;
        CutsceneFromFov = CutsceneLastValid ? CutsceneLastFov : normalFov;
    }
    FVector anchor, forward, right;
    CutsceneFrame(shot, anchor, forward, right);
    const double local = t - shot.Start;
    const FCutsceneKey *a = &shot.Keys[0], *b = &shot.Keys.Last();
    for (const auto &key : shot.Keys)
        if (key.Time <= local)
            a = &key;
    for (int i = shot.Keys.Num() - 1; i >= 0; --i)
        if (shot.Keys[i].Time >= local)
            b = &shot.Keys[i];
    double k = b->Time > a->Time ? FMath::Clamp((local - a->Time) / (b->Time - a->Time), 0., 1.) : 1.;
    k = FMath::SmoothStep(0., 1., k);
    auto place = [&](const FVector &offset)
    { return anchor + forward * offset.X + right * offset.Y + FVector(0, 0, offset.Z); };
    const FVector eyeA = place(a->Eye), eyeB = place(b->Eye);
    FVector eye = shot.Arc ? BlendEye(eyeA, eyeB, anchor, k) : FMath::Lerp(eyeA, eyeB, k);
    FVector aim = FMath::Lerp(place(a->Look), place(b->Look), k);
    double fov = FMath::Lerp(a->Fov, b->Fov, k);
    if (shot.Blend > 0 && local < shot.Blend)
    {
        const double m = FMath::SmoothStep(0., shot.Blend, local);
        const FVector from = CutsceneFrom.GetLocation();
        eye = BlendEye(from, eye, anchor, m);
        const FVector fromAim = from + CutsceneFrom.GetRotation().GetForwardVector() * FVector::Distance(from, anchor);
        aim = FMath::Lerp(fromAim, aim, m);
        fov = FMath::Lerp(double(CutsceneFromFov), fov, m);
    }
    const FVector rawEye = eye;
    // 固定锚点可能埋在地面以下（俯瞰镜头），地面采样对它没有意义。
    // 贴地机位由镜头数据自己保证净空；其余镜头照常做避障扫描。
    if (!shot.Ground)
        eye = SafeStoryEye(anchor, eye, shot.Anchor != ECutsceneAnchor::Fixed);
    // 低机位不许钻进地面：按机位所在位置的地面高度托底。
    {
        const FVector here = GetActorTransform().InverseTransformPosition(eye);
        const double floor = Walk.FloorZ(FVector2D(here.X, here.Y));
        if (here.Z < floor + 15.)
            eye = GetActorTransform().TransformPosition(FVector(here.X, here.Y, floor + 15.));
    }
    static int logged = INDEX_NONE;
    if (logged != index)
    {
        logged = index;
        UE_LOG(LogTemp, Display, TEXT("CUTSCENE shot=%d anchor=(%.0f,%.0f,%.0f) raw=(%.0f,%.0f,%.0f) eye=(%.0f,%.0f,%.0f)"),
               index, anchor.X, anchor.Y, anchor.Z, rawEye.X, rawEye.Y, rawEye.Z, eye.X, eye.Y, eye.Z);
    }
    const FRotator facing = (aim - eye).Rotation();
    Camera->SetWorldLocationAndRotation(eye, facing);
    Camera->SetFieldOfView(fov);
    CutsceneLast = FTransform(facing, eye);
    CutsceneLastFov = float(fov);
    CutsceneLastValid = true;
    if (Character)
    {
        const FVector foot = GetActorTransform().TransformPosition({Walk.Pos.X, Walk.Pos.Y, Walk.FloorZ(Walk.Pos)});
        const double distance = FMath::PointDistToSegment(eye, foot + FVector(0, 0, 37), foot + FVector(0, 0, 116));
        const bool visible = !HeroHidden && distance > 33.;
        if (Character->IsVisible() != visible)
            Character->SetVisibility(visible, true);
    }
}

double APaperStage::FacingOf(int spot) const
{
    const FVector mark = LocationOf(spot);
    return FMath::RadiansToDegrees(FMath::Atan2(mark.Y - Walk.Pos.Y, mark.X - Walk.Pos.X));
}
