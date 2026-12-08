#if WITH_DEV_AUTOMATION_TESTS
#include "PaperStage.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Level.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMillIslandRevisionArt, "Paperbound.Mill.IslandRevisionArt",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FMillIslandRevisionArt::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();
    if(!world)return false;
    TActorIterator<APaperStage> stages(world);
    if(!stages)return false;
    auto* stage=*stages;
    auto* pc=world->GetFirstPlayerController();
    auto* hero=stage->HeroSkin();
    if(!pc || !hero || !pc->PlayerCameraManager)return false;
    const bool ticking=stage->IsActorTickEnabled(), heroTick=hero->IsComponentTickEnabled(), walking=stage->Walking;
    const int oldScene=stage->Scene;
    const auto oldPos=stage->Walk.Pos;
    const double oldYaw=stage->Walk.Yaw;
    TWeakObjectPtr<AActor> oldView=pc->GetViewTarget();
    stage->Open(1);
    stage->SetActorTickEnabled(false);
    auto* shot=world->SpawnActor<ACameraActor>();
    auto* camera=shot->GetCameraComponent();
    if(auto* gameplay=stage->FindComponentByClass<UCameraComponent>())
    {
        camera->PostProcessSettings=gameplay->PostProcessSettings;
        camera->PostProcessBlendWeight=gameplay->PostProcessBlendWeight;
    }
    pc->SetViewTarget(shot);
    // 写入本工程固定的复核目录，不随命令行的独立玩家存档位置改变。
    const FString dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Saved/Review/IslandRevision"));
    IFileManager::Get().MakeDirectory(*dest,true);
    const auto aim=[shot,pc](const FVector& eye,const FVector& at,float fov)
    {
        shot->SetActorLocationAndRotation(eye,(at-eye).Rotation());
        shot->GetCameraComponent()->SetFieldOfView(fov);
        pc->PlayerCameraManager->UpdateCamera(1.f/24);
    };
    const double timeout=FPlatformTime::Seconds()+35.;
    AddCommand(new FFunctionLatentCommand([this,world,stage,timeout]()
    {
        for(TActorIterator<AActor> a(world);a;++a)
            if(a->ActorHasTag(TEXT("FlourMill")) && a->GetLevel()->bIsVisible && !a->IsHidden())
            {
                TSet<FName> labels;
                for (const AActor* actor : a->GetLevel()->Actors)
                    if (IsValid(actor)) for (const FName label : actor->Tags) labels.Add(label);
                for (const TCHAR* expected : {TEXT("EastRye"),TEXT("NorthFlowers"),TEXT("SouthFlowers"),
                    TEXT("FlourHandcart"),TEXT("MillerWeighbench"),TEXT("DeliveryCask"),TEXT("WestFlowerStall"),
                    TEXT("WestRiverRest"),TEXT("WestNetMending"),TEXT("NorthHeatherSkep"),TEXT("NorthCedarSkep"),TEXT("NorthLacedSkep"),
                    TEXT("StreamRestSeat"),TEXT("ValleyRestSeat")})
                    TestTrue(FString::Printf(TEXT("不来梅关卡已流入 %s"),expected),labels.Contains(FName(expected)));
                stage->Tick(1.f/60);return true;
            }
        if(FPlatformTime::Seconds()<timeout)return false;
        AddError(TEXT("磨坊没有流入，实景复核失败"));return true;
    }));
    struct FView {const TCHAR* File;FVector Eye,At;float Fov;};
    const FView views[]={
        {TEXT("MillRear"),{3050,-156,415},{2320,-156,365},57},
        {TEXT("MillRearQuarter"),{2770,41,460},{2320,-156,370},58},
        {TEXT("MillFront"),{1640,-202,400},{2320,-156,368},59},
        {TEXT("MillAndGatehouse"),{-490,-2290,1100},{990,110,205},61},
        {TEXT("GateCourtHigh"),{-260,-97,320},{-9,214,42},56},
        {TEXT("GateAlongPath"),{-97,12,105},{-9,214,46},54},
        {TEXT("LaneStones"),{-340,-425,66},{-238,-296,8},49},
        {TEXT("BrookStones"),{35,-492,65},{126,-390,8},50},
        {TEXT("BridgeSouthLanding"),{943,-687,155},{610,-690,29},55},
        {TEXT("BridgeNorthLanding"),{907,-286,145},{610,-340,37},55},
        {TEXT("BridgeProfile"),{1140,-506,170},{610,-514,68},57},
        {TEXT("FloristFromLane"),{-1395,270,108},{-1520,84,57},57},
        {TEXT("BrookTeaGarden"),{-1033,-453,124},{-1210,-344,42},59},
        {TEXT("StreamSeatJoinery"),{-507,-289,55},{-410,-170,38},55},
        {TEXT("BenchTowardBrook"),{-447,42,111},{-406,-550,7},68},
        {TEXT("ValleySeatFromPath"),{-1726,1601,205},{-1583,1483,116},62},
        {TEXT("BenchTowardValley"),{-1846,1627,221},{-1230,1300,90},66},
        {TEXT("MendingAtTheBridge"),{182,-1104,142},{329,-930,73},59},
        {TEXT("MillWeighHouse"),{1720,-386,326},{1960,-247,235},57},
        {TEXT("MillHarvestCart"),{2025,-570,340},{2280,-416,230},57},
        {TEXT("NorthSkeps"),{-54,1616,246},{-360,1508,129},63},
        {TEXT("EastRyeWalk"),{1964,1155,313},{2320,1020,245},64},
        {TEXT("SouthFlowerBend"),{402,-2136,311},{442,-1888,183},60},
        {TEXT("IslandOverview"),{-4960,-5680,4320},{400,30,-75},61},
        {TEXT("IslandNorthTrail"),{-2360,520,318},{-1920,1190,205},59},
        {TEXT("IslandEastTrail"),{3100,1140,760},{2220,1360,198},59},
        {TEXT("IslandSouthTrail"),{-125,-1980,313},{560,-2170,185},59}
    };
    for(const auto view:views)
    {
        AddCommand(new FFunctionLatentCommand([stage,aim,view]()
        {
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            if(FCString::Strcmp(view.File,TEXT("GateAlongPath"))==0)
            {
                stage->Walk.Stop();stage->Walk.Pos={-9,60};stage->Walk.Yaw=90.;
                stage->Tick(0.f);
            }
            if(FCString::Strcmp(view.File,TEXT("ValleySeatFromPath"))==0)
            {
                stage->Walk.Stop();stage->Walk.Pos={-1647,1585};stage->Walk.Yaw=-54.;stage->Tick(0.f);
            }
            aim(view.Eye,view.At,view.Fov);return true;
        }));
        AddCommand(new FWaitLatentCommand(.35f));
        AddCommand(new FFunctionLatentCommand([dest,view]()
        {
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            FScreenshotRequest::RequestScreenshot(dest/(FString(view.File)+TEXT(".png")),false,false);
            return true;
        }));
    }

    // 每个时刻只推进一次正式步态混合，用两个机位连续拍同一姿势，方便逐帧对齐。
    constexpr int frames=48;
    AddCommand(new FFunctionLatentCommand([stage,hero]()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return false;
        stage->Walk.Stop();stage->Walking=false;stage->Walk.Pos={-760,-16};stage->Walk.Yaw=0.;
        stage->Walk.Running=true;stage->Axis=FVector2D::ZeroVector;
        hero->SetComponentTickEnabled(false);hero->SetVisibility(true,true);
        // 起跑过渡已在既有走跑试验覆盖；此处先到达巡航速度，再拍摄两个稳定循环以上。
        for(int i=0;i<12;++i)
        {
            stage->Walk.Step(1./24,{1,0});stage->Tick(0.f);
            hero->TickAnimation(1.f/24,false);hero->RefreshBoneTransforms();
        }
        return true;
    }));
    for(int f=0;f<frames;++f)
    {
        for(int side=0;side<2;++side)
            AddCommand(new FFunctionLatentCommand([this,stage,hero,aim,dest,f,side]()
            {
                if(FScreenshotRequest::IsScreenshotRequested())return false;
                if(side==0)
                {
                    stage->Walk.Step(1./24,{1,0});stage->Tick(0.f);
                    hero->SetVisibility(true,true);hero->TickAnimation(1.f/24,false);hero->RefreshBoneTransforms();
                    if(f==24)TestTrue(TEXT("实拍为正式移动中的全速跑步"),stage->Walk.Blend>1.9);
                }
                const FVector foot(stage->Walk.Pos,stage->Walk.FloorZ(stage->Walk.Pos));
                aim(foot+(side?FVector(2,-282,78):FVector(276,-9,76)),foot+FVector(0,0,64),53.);
                const FString file=FString::Printf(TEXT("%s%03d.png"),side?TEXT("RunSide"):TEXT("RunFront"),f);
                FScreenshotRequest::RequestScreenshot(dest/file,false,false);
                return true;
            }));
    }
    AddCommand(new FFunctionLatentCommand([this,dest,shot,pc,stage,hero,oldScene,oldPos,oldYaw,walking,oldView,ticking,heroTick]()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return false;
        for(const TCHAR* last:{TEXT("MillRear.png"),TEXT("GateAlongPath.png"),TEXT("BridgeSouthLanding.png"),
            TEXT("IslandOverview.png"),TEXT("RunFront047.png"),TEXT("RunSide047.png")})
            TestTrue(FString::Printf(TEXT("%s 实际写入取景目录"),last),IFileManager::Get().FileSize(*(dest/last))>2048);
        hero->SetComponentTickEnabled(heroTick);stage->SetActorTickEnabled(ticking);
        stage->Open(oldScene);stage->Walking=walking;stage->Walk.Pos=oldPos;stage->Walk.Yaw=oldYaw;
        pc->SetViewTarget(oldView.IsValid()?oldView.Get():stage);shot->Destroy();return true;
    }));
    return true;
}
#endif

