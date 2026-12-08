#include "PaperStage.h"
#include "StoryCutscene.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"

namespace
{
FVector2D YawDir(double yaw)
{
    return FVector2D(1, 0).GetRotated(yaw);
}
// 同向路段共用切线，使经过路点时速度连续。停步与折返处切线为零。
FVector2D TrackVelocity(const TArray<FCutsceneTrackKey>& keys, int i)
{
    if (i <= 0 || i + 1 >= keys.Num()) return FVector2D::ZeroVector;
    const auto& key = keys[i];
    const FVector2D before = (key.At - keys[i-1].At) / (key.Time - keys[i-1].Time);
    const FVector2D after = (keys[i+1].At - key.At) / (keys[i+1].Time - key.Time);
    auto tangent = [](double a, double b) { return a*b > 0. ? 2.*a*b/(a+b) : 0.; };
    return {tangent(before.X,after.X), tangent(before.Y,after.Y)};
}
} // namespace

// 前传里的动物不走寻路，直接按轨道摆位：位置、朝向与步态混合都由过场主时钟决定。
void APaperStage::PoseAnimalsForCutscene(const FCutscene *cutscene, double time, double timelineRate)
{
    AnimalTracks = true;
    if (!cutscene || Animals.IsEmpty())
        return;
    for (const auto &track : cutscene->Tracks)
    {
        if (!Animals.IsValidIndex(track.Animal) || track.Keys.IsEmpty() || !Walk.Animals.IsValidIndex(track.Animal))
            continue;
        auto &a = Animals[track.Animal];
        auto *root = a.Root.Get();
        auto *skin = a.Skin.Get();
        if (!root || !skin)
            continue;
        // 登场之前不出镜：轮到它的镜头开始时才出现在路边。
        const bool shown = time >= track.From;
        if (root->IsVisible() != shown)
            root->SetVisibility(shown, true);
        if (!shown)
            continue;
        // 取当前时刻两侧相邻的路点，片头和片尾保持各自的端点。
        int end = 1;
        while (end < track.Keys.Num() && track.Keys[end].Time <= time) ++end;
        const int start = end - 1;
        end = FMath::Min(end, track.Keys.Num()-1);
        const auto& from = track.Keys[start];
        const auto& to = track.Keys[end];
        const double span = to.Time - from.Time;
        const double u = span > 0. ? FMath::Clamp((time-from.Time)/span,0.,1.) : 0.;
        const FVector2D m0 = span * TrackVelocity(track.Keys,start);
        const FVector2D m1 = span * TrackVelocity(track.Keys,end);
        const FVector2D delta = to.At - from.At;
        const FVector2D at = from.At + delta * (u*u*(3.-2.*u))
                                     + m0 * (u*(1.-u)*(1.-u)) + m1 * (u*u*(u-1.));
        const FVector2D derivative = delta*(6.*u*(1.-u)) + m0*((1.-u)*(1.-3.*u)) + m1*(u*(3.*u-2.));
        const double speed = span > 0. ? derivative.Size()/span : 0.;
        const double scriptedYaw = from.Yaw + FMath::FindDeltaAngleDegrees(from.Yaw,to.Yaw)*FMath::SmoothStep(0.,1.,u);
        const double targetYaw = speed>track.Pace*.28 ? FMath::RadiansToDegrees(FMath::Atan2(derivative.Y,derivative.X)) : scriptedYaw;
        const double yaw = (a.TrackAt<0. || time<a.TrackAt || time-a.TrackAt>.25) ? targetYaw
            : FMath::FixedTurn(a.Yaw,targetYaw,(time-a.TrackAt)*300.);
        a.TrackAt=time;
        a.Position = at;
        a.Yaw = yaw;
        a.Speed = speed;
        a.Route.Reset();
        // 抵达下一关键点的这一段可以带一段抛物线跳起，猫就是这样翻过篱笆的。
        const bool leaping=to.Hop>0. && span>0.;
        const double air=FMath::Clamp((u-.12)/.72,0.,1.);
        const double lift=to.Hop*4.*air*(1.-air);
        root->SetRelativeLocationAndRotation(FVector(at, Walk.FloorZ(at)), {0, yaw, 0});
        skin->SetRelativeLocation(FVector(0.,0.,lift));
        auto &print = Walk.Animals[track.Animal];
        print.Center = at;
        print.Facing = YawDir(yaw);
        print.HalfLine = a.HalfLine;
        print.Radius = a.Radius;
        if (track.Animal==3 && CatLeap && CatGait)
        {
            if (leaping)
            {
                auto* playback=skin->GetSingleNodeInstance();
                const bool starting=!playback || playback->GetCurrentAsset()!=CatLeap;
                if (starting) skin->PlayAnimation(CatLeap,false);
                if (auto* clip=skin->GetSingleNodeInstance())
                {
                    const double length=CatLeap->GetPlayLength();
                    if (starting || FMath::Abs(clip->GetCurrentTime()-u*length)>.08)
                        clip->SetPosition(u*length,false);
                    clip->SetPlayRate(timelineRate*length/span);
                }
                continue;
            }
            if (auto* clip=skin->GetSingleNodeInstance();clip && clip->GetCurrentAsset()==CatLeap)
                skin->PlayAnimation(CatGait,true);
        }
        if (auto *player = skin->GetSingleNodeInstance())
        {
            // 步幅以各自动物的原始行走动画为准；加减速调整步频，慢镜头同时放慢抬脚与位移。
            const double strideRate = speed / track.Pace;
            const double weight = FMath::SmoothStep(0., .35, strideRate);
            player->SetBlendSpacePosition({100.*weight, 0, 0});
            player->SetPlayRate(timelineRate * FMath::Lerp(1., strideRate, weight));
        }
    }
}

// 轨道结束后把动物交还给常态：位置保持不动，稍等片刻再各自散去。
void APaperStage::EndAnimalTracks()
{
    if (!AnimalTracks)
        return;
    AnimalTracks = false;
    for (int i = 0; i < Animals.Num(); ++i)
    {
        if (auto *root = Animals[i].Root.Get())
            if (!root->IsVisible())
                root->SetVisibility(true, true);
        auto& animal = Animals[i];
        if (auto* skin = animal.Skin.Get())
            if (auto* player = skin->GetSingleNodeInstance())
            {
                player->SetPlayRate(1.);
                player->SetBlendSpacePosition(FVector::ZeroVector);
            }
        animal.TrackAt=-1.;
        if (auto* skin=animal.Skin.Get())
        {
            skin->SetRelativeLocation(FVector::ZeroVector);
            if (auto* clip=skin->GetSingleNodeInstance();CatLeap && CatGait && clip && clip->GetCurrentAsset()==CatLeap) skin->PlayAnimation(CatGait,true);
        }
        animal.Speed = 0.;
        Animals[i].Route.Reset();
        Animals[i].Wait = 1.2 + i * .5;
    }
}

void APaperStage::SetHeroHidden(bool hidden)
{
    HeroHidden = hidden;
    if (Character && Character->IsVisible() == hidden)
        Character->SetVisibility(!hidden, true);
}

// 前传的道具：老驴被留下时的那辆旧车，停在路北的草地上，车辕卸了套搭在地上。
void APaperStage::BuildPrologueProps()
{
    const FVector2D at(-1010., 170.);
    auto *cart = Joint({at.X, at.Y, Walk.FloorZ(at)});
    cart->SetRelativeRotation({0, -20., 0});
    constexpr uint32 wood = 0x9a6d47, dark = 0x6d4b33, iron = 0x4b4744, sack = 0xcdb891;
    // 车轮：圆柱绕纵轴放倒，轴线沿车身横向。
    for (double side : {-1., 1.})
        Form(Tube, {0, side * 46., 34.}, {68., 68., 9.}, dark, {0., 0., 90.}, cart);
    Rod({0, -52., 34.}, {0, 52., 34.}, 7., iron, cart);
    Form(Block, {0, 0., 52.}, {128., 78., 10.}, wood, {}, cart);
    for (double side : {-1., 1.})
    {
        Rod({-62., side * 38., 60.}, {62., side * 38., 60.}, 5., dark, cart);
        for (double post : {-58., 0., 58.})
            Rod({post, side * 38., 56.}, {post, side * 38., 78.}, 4., dark, cart);
        Rod({62., side * 26., 50.}, {168., side * 22., 6.}, 5.5, wood, cart);
    }
    Form(Orb, {-18., 6., 72.}, {58., 44., 30.}, sack, {}, cart);
    Form(Orb, {22., -10., 70.}, {44., 38., 24.}, sack, {}, cart);
    Shadow({0, 0, .8}, {150., 110.}, cart);
    Walk.Walls.Add({at, FVector2D(70., 48.)});
}
