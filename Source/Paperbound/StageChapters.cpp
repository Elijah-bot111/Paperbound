#include "Animation/BlendSpace1D.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "PaperStage.h"
#include "StoryInquirySites.h"
#include "ProceduralMeshComponent.h"

namespace
{
constexpr uint32 wood = 0xa57850, bark = 0x72533b, cream = 0xeed6aa, gold = 0xd7ad65;
}
// 每个地点各有站立点和交互目标；自动行走终点放在道具前方。
void APaperStage::SetDressing()
{
    auto spot = [&](int i, double x, double y, double height) {
        Marks[i] = {x, y, height};
        Stops[i] = {x - 64, y};
    };
    if (Scene == 0)
    {
        PlaceAtticFurniture();
    }
    else if (Scene == 1)
    {
        spot(0, 87, 124, 137);
        spot(1, 53, -194, 64);
        spot(2, 2108, -134, 293);
        Stops[2]={2102,-134};
        MakeMillAnimals();
        // 强盗屋的室内家具（占地与 build_den.py 写出的 den_layout.json 一致），换算到岛上的世界坐标。
        auto den = [&](double x, double y, double hx, double hy) { Walk.Walls.Add({Den::ToWorld(FVector2D(x, y)), FVector2D(hx, hy)}); };
        den(6., -137.5, 40., 87.5);
        den(-57., -137.5, 13., 77.5);
        den(70., -137.5, 14., 77.5);
        den(-36., 185., 36., 70.);
        den(55., 287., 95., 15.);
        den(-46., -259., 24., 31.);
        den(156., -267.5, 51., 29.5);
        den(154., 266., 46., 26.);
        den(-50., 95., 22., 31.);
    }
    else
    {
        spot(0, 84, -162, 96);
        spot(1, 126, 16, 47);
        spot(2, 211, 226, 44);
        Person({375, 116, 0}, false);
        Traveller = Listener;
        Traveller->SetRelativeScale3D(FVector(.76));
        Traveller->SetRelativeRotation({0, -100, 0});
        Person({84, -162, 0}, true);
        Walk.Walls.Add({{84, -162}, {17, 16}});
        for (int i = 0; i < 9; i++)
        {
            double a = i * 2.4;
            Form(Orb, {215 + 18 * FMath::Cos(a), 222 + 25 * FMath::Sin(a), 2.}, {11, 14, 6},
                 i % 2 ? 0xaa9baa : 0xb6a9ab);
        }
        Form(Tube, {212, 226, 5}, {19, 19, 9}, bark);
        Form(Orb, {212, 226, 13}, {11, 11, 13}, 0xffdfa1);
    }
    PlaceStoryInquiryProps(*this,Scene,Scenery);
    DressStoryHandProps();
}
// 翻页时清理旧碰撞和场景部件，主角、相机与书内的存档继续使用。
void APaperStage::Open(int page)
{
    EndStoryCamera(true);
    StopStoryGesture();
    for (int i = Scenery.Num() - 1; i >= 0; --i)
        if (IsValid(Scenery[i]))
            Scenery[i]->DestroyComponent();
    Scenery.Reset();
    TurningLeaf=nullptr;
    Leaves.Reset();
    Animals.Reset();
    Pirates.Reset();
    if (IsValid(ConcertVoice)) ConcertVoice->Stop();
    ConcertVoice=nullptr;
    ConcertAnimals.Reset();
    DenStoryPhase=0; DenConcertClock=-1.; DenWatchBeat=-1; ScoutRoute.Reset();
    Walk.Animals.Reset();
    Listener = nullptr;
    Traveller = nullptr;
    Homeward = 0;
    Walk.Walls.Reset();
    // 鞋匠铺与星空两页已删除：书只剩阁楼和不来梅的乐师这一页，强盗屋就在这一页的岛上。
    Scene = FMath::Clamp(page, 0, 1);
    Walk.Running=false;Walk.Stop();
    Axis = FVector2D::ZeroVector;
    Walk.Pos = FVector2D(-135., -111.);
    Walk.Yaw = 20.;
    Walk.Travel = 0;
    Look = CameraYaw = Scene==0 ? 8. : 0.;
    Pitch = TargetPitch = Scene==0 ? -13. : -9.;
    Arm = TargetArm = SafeArm = Scene==0 ? 310. : 395.;
    Arrival = VistaBlend = 0.; Overview = false;
    Walk.Chapter = Scene;
    RewardShown = false;
    GiftShown = false;
    MementosOnDisplay = 0;
    GreetTime = -10;
    Walk.InMill = Scene == 1;
    Walk.InDen = Walk.InMill && Den::InRegion(Walk.Pos);
    HeroHidden = false;
    AnimalTracks = false;
    Walk.DenDoorOpen = false;
    DenDoorAngle = DenDoorTarget = DenPush = DenInside = 0.;
    DenAligning = false;
    PivotStride = 0.;
    DenRoot = nullptr;
    DenDoorL = nullptr;
    DenDoorR = nullptr;
    StoryWorkbench = nullptr;
    StoryHandTool = nullptr;
    ShowMill(Walk.InMill);
    BuildIsland();
    if (Scene == 0)
        BuildAtticRoom();
    else
        BuildDen();
    Painted->SetVisibility(false);
    DressAtmosphere();
    SetDressing();
    ShownZ = Walk.FloorZ(Walk.Pos);
    Anim(0);
}
// 读档和重读结束时一次性恢复脚底高度，避免阿禾从上一处地面的高度滑到存档位置。
void APaperStage::RestoreHeroPose(FVector2D position,double yaw)
{
    if(!Walk.Clear(position))return;
    Walk.Stop();
    Walk.Pos=position;
    Walk.Yaw=yaw;
    Walk.InDen=Walk.InMill && Den::InRegion(position);
    Anim(0.);
}
FVector APaperStage::LocationOf(int i) const
{
    if(Scene==1 && i>=8 && i<=11)return DenTaleSite(i).Mark;
    if(Scene==1 && i==7)return DenDoorMark();
    if(Scene==1 && i==6)return GardenLatchContact();
    if(Scene==1 && i>=3 && i<6)return InquirySite(Scene,i-3).Mark;
    return Marks[FMath::Clamp(i, 0, 2)];
}
FVector2D APaperStage::Approach(int i) const
{
    if(Scene==1 && i>=8 && i<=11)return DenTaleSite(i).Stop;
    if(Scene==1 && i==7)return DenDoorDock();
    if(Scene==1 && i==6)return GardenGateApproach();
    if(Scene==1 && i>=3 && i<6)return InquirySite(Scene,i-3).Stop;
    return Stops[FMath::Clamp(i, 0, 2)];
}
int APaperStage::Nearest() const
{
    int best = -1;
    double d = 94;
    for (int i = 0; i < 3; i++)
    {
        double v = (Walk.Pos - FVector2D(Marks[i])).Size();
        if (v < d)
        {
            d = v;
            best = i;
        }
    }
    return best;
}
void APaperStage::Greet(int spot)
{
    if (spot == 0)
        GreetTime = Elapsed;
}
// 距离决定脚步频率，速度控制振幅；静止时逐渐收步，镜头独立平滑跟随。
void APaperStage::Anim(double dt)
{
    if (!Leaves.IsEmpty()) AnimateLeaves();
    const double phase = Walk.Travel * 2 * PI / 85., blend = FMath::Clamp(Walk.Blend, 0., 1.);
    AnimateMill(dt);
    if (Scene == 1) AnimateDen(dt);
    // 台阶与门槛的高度差用平滑过渡，脚步不会在交界处跳变。
    ShownZ = dt > 0. ? FMath::FInterpTo(ShownZ, Walk.FloorZ(Walk.Pos), dt, 14.) : Walk.FloorZ(Walk.Pos);
    Character->SetRelativeLocationAndRotation({Walk.Pos.X, Walk.Pos.Y, ShownZ}, {0, Walk.Yaw, 0});
    if (AheMesh)
    {
        // 使用实际移动速度混合三套骨骼动作，碰墙或松键均沿同一路径逐渐收步。
        if(GestureClip)
        {
            auto* player=AheMesh->GetSingleNodeInstance();
            if (ClosingLeaf && player) PoseStoryPage(player->GetCurrentTime(),true);
            if(!player || !player->IsPlaying() || (ClosingLeaf? player->GetCurrentTime()<=.001f
                    : player->GetCurrentTime()>=GestureClip->GetPlayLength()-.001f))StopStoryGesture();
        }
        if(Gaits && !GestureClip)
            if(auto* player=AheMesh->GetSingleNodeInstance())
            {
                player->SetBlendSpacePosition(FVector(FMath::Clamp(FMath::Max(Walk.Blend,PivotStride)*100.*StoryMovement::WalkSpeed/StoryMovement::RunSpeed,0.,100.),0,0));
                // 模型缩小后单步变短。按当前速度补偿步频，避免脚掌向后滑。
                player->SetPlayRate(FMath::Lerp(1.,1./HeroScale,FMath::Clamp(Walk.Blend,0.,1.)));
            }
    }
    else
    {
        Torso->SetRelativeLocation(
            {0, 0,
             42 + 1.25 * blend * (1 - FMath::Cos(2 * phase)) + .42 * FMath::Sin(Elapsed * 2.2) * (1 - blend)});
        Torso->SetRelativeRotation({-2 * blend, 1.7 * blend * FMath::Sin(phase), 1.2 * blend * FMath::Cos(phase)});
        for (int i = 0; i < 2; i++)
        {
            double s = FMath::Sin(phase + i * PI), lift = FMath::Max(0., -FMath::Cos(phase + i * PI));
            Legs[i]->SetRelativeRotation({23 * blend * s, 0, 0});
            Shins[i]->SetRelativeRotation({-19 * blend * lift, 0, 0});
            Arms[i]->SetRelativeRotation({-19 * blend * s - 2, 0, 0});
        }
    }
    PivotStride = FMath::FInterpTo(PivotStride,0.,dt,12.);
    if (Scene==1 && !AnimalTracks) TickAnimals(dt);
    if (Listener)
    {
        double age = Elapsed - GreetTime;
        double y = BaseListenerYaw;
        if (age < 4)
        {
            auto delta = Walk.Pos - FVector2D(Listener->GetComponentLocation());
            y = FMath::RadiansToDegrees(FMath::Atan2(delta.Y, delta.X));
        }
        auto rot = Listener->GetRelativeRotation();
        rot.Yaw = FMath::FixedTurn(rot.Yaw, y, dt * 110);
        rot.Pitch = age < 2 ? 2.8 * FMath::Sin(age * 5) : .6 * FMath::Sin(Elapsed * 1.5);
        Listener->SetRelativeRotation(rot);
    }
    if (Traveller && RewardShown)
    {
        Homeward = FMath::Min(1., Homeward + dt / 7.);
        double f = FMath::SmoothStep(0., 1., Homeward);
        Traveller->SetRelativeLocationAndRotation(
            {375. + 200 * f, 116. + 207 * f, 1.3 * FMath::Sin(f * 43.) * (1 - f)},
            {0, 44, 1.5 * FMath::Sin(f * 40.) * (1 - f)});
    }
    UpdateCamera(dt);
    UpdateStoryCamera(dt);
    UpdateCutsceneCamera(dt);
    if(IsDenConcertPlaying()) FrameDenConcert();
}
void APaperStage::Tick(float dt)
{
    Super::Tick(dt);
    UpdateSpeechBed(dt);
    double frame = FMath::Min(double(dt), .12);
    Elapsed += frame;
    // 每个渲染帧都走完自己的时长，低帧率时拆小步做碰撞，高刷新率也会逐帧迈进。
    const int steps = FMath::CeilToInt(frame*120. - 1.e-6);
    if (steps>0)
    {
        const FVector2D input=Walking && !IsDenConcertPlaying() ? Axis.GetRotated(CameraYaw) : FVector2D::ZeroVector;
        for (int i=0;i<steps;++i) Walk.Step(frame/steps,input);
    }
    Anim(frame);
}
