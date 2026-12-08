#if WITH_DEV_AUTOMATION_TESTS
#include "PaperStage.h"
#include "StoryCutscene.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "EngineUtils.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FStoryWalkingTracks, "Paperbound.Story.WalkingTracks",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FStoryWalkingTracks::RunTest(const FString&)
{
    UWorld* world = AutomationCommon::GetAnyGameWorld();
    if (!world) return false;
    TActorIterator<APaperStage> stages(world);
    if (!stages) return false;
    auto* stage = *stages;
    const int previousScene = stage->Scene;
    // 从正常阁楼出生点自动走去书桌。同一秒内，高刷和普通帧率都应保持连续前进。
    double firstDistance=0.;
    for (int hz:{30,240})
    {
        stage->Open(0);
        stage->Walk.Route(stage->Approach(1));
        auto* hero=stage->HeroSkin();
        if (!TestNotNull(TEXT("阿禾实机蒙皮"),hero)) return false;
        const FVector origin=hero->GetComponentLocation();
        FVector previous=origin;
        int stationary=0;
        for(int frame=0;frame<hz;++frame)
        {
            stage->Tick(1.f/hz);
            const FVector current=hero->GetComponentLocation();
            if (frame>1 && FVector::Dist2D(current,previous)<.001) ++stationary;
            previous=current;
        }
        const double travel=FVector::Dist2D(origin,previous);
        TestTrue(TEXT("走向书桌时每个显示帧都有实际位移"),travel>60. && stationary==0);
        if(hz==30) firstDistance=travel;
        else TestTrue(TEXT("不同帧率一秒内走出相同步程"),FMath::Abs(firstDistance-travel)<2.);
    }
    stage->Open(1);
    const auto& scene = Cutscene(ECutscene::Prologue);
    const FName tags[] = {TEXT("OldDonkey"), TEXT("LaneHound"), TEXT("LaneRooster"), TEXT("Cat")};
    TInlineComponentArray<USkeletalMeshComponent*> skins(stage);
    constexpr double dt = 1./60.;
    for (const auto& track : scene.Tracks)
    {
        USkeletalMeshComponent* body = nullptr;
        for (auto* skin : skins)
            if (skin->GetAttachParent() && skin->GetAttachParent()->ComponentHasTag(tags[track.Animal]))
                body = skin;
        if (!TestNotNull(tags[track.Animal].ToString(),body)) continue;
        if (!TestTrue(TEXT("实机蒙皮包含可采样的双足"),body->GetBoneIndex(TEXT("foot0"))>=0 && body->GetBoneIndex(TEXT("foot1"))>=0)) continue;
        double largestStep=0., heldDrift=0., minFoot=MAX_dbl, maxFoot=-MAX_dbl;
        bool airbornePose=false;
        FVector2D previous;
        const int first = FMath::CeilToInt(FMath::Max(track.From,track.Keys[0].Time)/dt);
        const int last = FMath::CeilToInt(track.Keys.Last().Time/dt)+3;
        for (int frame=first; frame<=last; ++frame)
        {
            const double time=frame*dt;
            stage->PoseAnimalsForCutscene(&scene,time,1.);
            const FVector2D at(body->GetComponentLocation());
            if (frame>first)
            {
                const double step=FVector2D::Distance(at,previous);
                largestStep=FMath::Max(largestStep,step);
                body->TickAnimation(dt,false);
                body->RefreshBoneTransforms();
                if (track.Animal==3 && body->GetRelativeLocation().Z>100.)
                {
                    auto* player=body->GetSingleNodeInstance();
                    airbornePose |= player && player->GetCurrentAsset() && player->GetCurrentAsset()->GetFName()==TEXT("Leap_Cat")
                        && player->GetCurrentTime()>.2f;
                }
                if (step>.15)
                {
                    const FVector diff=body->GetSocketTransform(TEXT("foot0"),RTS_Component).GetLocation()
                                      -body->GetSocketTransform(TEXT("foot1"),RTS_Component).GetLocation();
                    minFoot=FMath::Min(minFoot,diff.X);
                    maxFoot=FMath::Max(maxFoot,diff.X);
                }
            }
            for (int i=1;i<track.Keys.Num();++i)
                if (track.Keys[i].At==track.Keys[i-1].At && time>=track.Keys[i-1].Time && time<=track.Keys[i].Time)
                    heldDrift=FMath::Max(heldDrift,FVector2D::Distance(at,track.Keys[i].At));
            previous=at;
        }
        if(track.Animal==3)TestTrue(TEXT("橘猫越过篱笆时播放专用收腿动作"),airbornePose);
        AddInfo(FString::Printf(TEXT("%s stride span %.2f cm, max frame displacement %.2f cm, rest drift %.3f cm"),
            *tags[track.Animal].ToString(),maxFoot-minFoot,largestStep,heldDrift));
        TestTrue(TEXT("镜头中的双脚实际交替前后摆动"),maxFoot-minFoot>3.);
        TestTrue(TEXT("经过路点时无逐帧跳位"),largestStep<2.5);
        TestTrue(TEXT("停步段与最后落点稳定"),heldDrift<.01 && previous.Equals(track.Keys.Last().At,.01));
    }
    // 两条舞台轨迹共用真实身体长轴；同时演出时检验两具身体之间始终有实际空隙。
    double closestPair=MAX_dbl;
    for(int frame=38*60;frame<=110*60;++frame)
    {
        stage->PoseAnimalsForCutscene(&scene,frame*dt,1.);
        const auto& donkey=stage->Walk.Animals[0];
        const auto& dog=stage->Walk.Animals[1];
        FVector n0(donkey.Center-donkey.Facing*donkey.HalfLine,0.), n1(donkey.Center+donkey.Facing*donkey.HalfLine,0.);
        FVector d0(dog.Center-dog.Facing*dog.HalfLine,0.), d1(dog.Center+dog.Facing*dog.HalfLine,0.), a, b;
        FMath::SegmentDistToSegmentSafe(n0,n1,d0,d1,a,b);
        closestPair=FMath::Min(closestPair,FVector::Dist(a,b)-donkey.Radius-dog.Radius);
    }
    AddInfo(FString::Printf(TEXT("Prologue hound and donkey minimum body gap %.1f cm"),closestPair));
    TestTrue(TEXT("相遇、同行及停步时猎犬和驴的身体各有位置"),closestPair>12.);
    stage->EndAnimalTracks();
    // 阿禾停在门口观察时，三人也要能让开玩家、绕过家具，并在走出门廊后收步。
    stage->Open(1);
    stage->Walking=true;
    stage->Walk.Pos=stage->DenDoorDock();
    stage->Walk.Yaw=4.;
    stage->Reflect(2,0);
    stage->SetDenStoryState(1);
    TArray<FVector> last;
    for (const auto& pirate:stage->Pirates) last.Add(pirate.Skin->GetRelativeLocation());
    double biggestPlanarJump=0.;
    for (int i=0;i<1200;++i)
    {
        stage->Tick(dt);
        for (int n=0;n<last.Num();++n)
        {
            const FVector here=stage->Pirates[n].Skin->GetRelativeLocation();
            biggestPlanarJump=FMath::Max(biggestPlanarJump,FVector::Dist2D(here,last[n]));
            last[n]=here;
        }
    }
    for (const auto& pirate:stage->Pirates)
    {
        const auto loc=pirate.Skin->GetRelativeLocation();
        AddInfo(FString::Printf(TEXT("Den escape state %d at (%.0f,%.0f), waypoint %d"),pirate.State,loc.X,loc.Y,pirate.Waypoint));
        TestTrue(TEXT("受惊后用跑步穿过真实门洞，抵达院外再收步"),pirate.State==3 && loc.X>Den::StepX0);
    }
    TestTrue(TEXT("逃离时无水平瞬移"),biggestPlanarJump<2.2);
    stage->Open(previousScene);
    return true;
}
#endif
