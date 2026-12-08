#if WITH_DEV_AUTOMATION_TESTS
#include "PaperStage.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace
{
// 让角色按住方向键走完整段，包括转弯时的加速度。碰撞导致原地踏步时报告实际卡点。
bool WalkLane(FAutomationTestBase& test,StoryMovement walk,const TArray<FVector2D>& course,
              const TCHAR* name,bool reverse)
{
    auto stop=[&](int32 index){return course[reverse?course.Num()-1-index:index];};
    walk.Stop();
    walk.Pos=stop(0);
    for(int32 i=1;i<course.Num();++i)
    {
        const FVector2D target=stop(i);
        const int32 limit=FMath::CeilToInt(FVector2D::Distance(walk.Pos,target)/StoryMovement::WalkSpeed*60.)+90;
        for(int32 frame=0;frame<limit && !walk.Pos.Equals(target,2.);++frame)
        {
            const FVector2D delta=target-walk.Pos;
            // 靠近拐点时按比例收小输入，避免转向时绕过被挡的路段。
            walk.Step(1./60.,delta.GetClampedToMaxSize(8.)/8.);
        }
        if(!walk.Pos.Equals(target,2.))
        {
            test.AddError(FString::Printf(TEXT("%s %s行走卡在 (%.1f,%.1f)，本段终点 (%.1f,%.1f)"),
                name,reverse?TEXT("返程"):TEXT("去程"),walk.Pos.X,walk.Pos.Y,target.X,target.Y));
            return false;
        }
    }
    return true;
}

// 采样的是角色中心可落脚的带宽，实际净宽还包括碰撞系统为角色预留的身体半径。
void CheckWidth(FAutomationTestBase& test,const StoryMovement& walk,const TArray<FVector2D>& course,
                const TCHAR* name,double margin)
{
    for(int32 i=1;i<course.Num();++i)
    {
        const FVector2D delta=course[i]-course[i-1];
        const FVector2D normal=FVector2D(-delta.Y,delta.X).GetSafeNormal();
        const int32 samples=FMath::Max(1,FMath::CeilToInt(delta.Size()/4.));
        for(int32 j=0;j<=samples;++j)
        {
            const FVector2D center=course[i-1]+delta*(double(j)/samples);
            for(double offset:{-margin,0.,margin})
            {
                const FVector2D p=center+normal*offset;
                if(!walk.Clear(p))
                {
                    test.AddError(FString::Printf(TEXT("%s 第 %d 段偏离中线 %.0f 厘米受阻，世界坐标 (%.1f,%.1f)"),
                        name,i,offset,p.X,p.Y));
                    return;
                }
            }
        }
    }
}

// 从远端只发一次寻路指令，交由正式的点击移动逐帧走到终点。
void CheckClick(FAutomationTestBase& test,StoryMovement walk,const TArray<FVector2D>& course,bool reverse,const TCHAR* name)
{
    walk.Stop();
    const FVector2D from=reverse?course.Last():course[0],to=reverse?course[0]:course.Last();
    walk.Pos=from;
    if(!test.TestTrue(FString(name)+TEXT(" 单击可规划整程"),walk.Route(to)))return;
    double planned=0.;
    FVector2D current=from;
    for(const FVector2D p:walk.Path){planned+=FVector2D::Distance(current,p);current=p;}
    double directCourse=0.;
    for(int32 i=1;i<course.Num();++i)directCourse+=FVector2D::Distance(course[i-1],course[i]);
    test.TestTrue(FString(name)+TEXT(" 一次点击无需绕远路"),planned<=1.3*directCourse);
    const int32 frameLimit=FMath::CeilToInt((planned/StoryMovement::WalkSpeed+walk.Path.Num()+2.)*60.);
    FVector2D offRoad=walk.Pos;
    bool stayedOnRoad=walk.OnRoad(walk.Pos);
    for(int32 frame=0;frame<frameLimit && !walk.Path.IsEmpty();++frame)
    {
        walk.Step(1./60.,FVector2D::ZeroVector);
        if(stayedOnRoad && !walk.OnRoad(walk.Pos))
        {
            offRoad=walk.Pos;
            stayedOnRoad=false;
        }
    }
    test.TestTrue(FString::Printf(TEXT("%s %s单击全程在路面上，首次离路坐标 (%.1f,%.1f)"),
        name,reverse?TEXT("返程"):TEXT("去程"),offRoad.X,offRoad.Y),stayedOnRoad);
    test.TestTrue(FString::Printf(TEXT("%s 单击实际抵达，落点 (%.1f,%.1f)"),name,walk.Pos.X,walk.Pos.Y),
                  walk.Path.IsEmpty() && walk.Pos.Equals(to,.5));
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDenApproachRouteTest,"Paperbound.Den.ApproachRoute",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FDenApproachRouteTest::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();
    if(!TestNotNull(TEXT("游戏世界"),world))return false;
    TActorIterator<APaperStage> stages(world);
    if(!stages){AddError(TEXT("游戏世界中没有绘本舞台"));return false;}
    APaperStage* stage=*stages;
    const int32 oldScene=stage->Scene;
    const StoryMovement oldWalk=stage->Walk;
    const auto oldAxis=stage->Axis;
    const int32 oldPhase=stage->DenStoryPhase,oldBeat=stage->DenWatchBeat;
    const double oldConcert=stage->DenConcertClock,oldAngle=stage->DenDoorAngle,oldTarget=stage->DenDoorTarget;
    if(oldScene!=1)stage->Open(1);
    else stage->SetDenStoryState(0);
    const auto restore=[stage,oldScene,oldWalk,oldAxis,oldPhase,oldBeat,oldConcert,oldAngle,oldTarget]()
    {
        if(oldScene!=1)stage->Open(oldScene);
        else
        {
            stage->SetDenStoryState(0);
            stage->SetDenStoryState(oldPhase);
            stage->SetDenWatchBeat(oldBeat);
            if(oldPhase==1)
            {
                stage->DenConcertClock=oldConcert;
                stage->TickDenConcert(0.);
            }
            stage->DenDoorAngle=oldAngle;
            stage->DenDoorTarget=oldTarget;
            stage->AnimateDen(0.);
        }
        stage->RestoreHeroPose(oldWalk.Pos,oldWalk.Yaw);
        stage->Walk=oldWalk;
        stage->Axis=oldAxis;
    };
    StoryMovement walk=stage->Walk;
    walk.DenDoorOpen=false;
    auto W=[](double x,double y){return Den::ToWorld(FVector2D(x,y));};
    // 首段从果园环线与岛上主路的岔口出发，随后两条支路分别抵达真正的剧情交互位置。
    const TArray<FVector2D> approach={{-690.,-16.},W(1182,-20),W(1070,6),W(955,66)};
    auto porch=approach;
    porch.Append({W(848,88),W(735,69),W(620,22),W(520,3),W(460,3),stage->DenDoorDock()});
    auto window=approach;
    window.Append({W(844,141),W(790,214),W(520,260),W(365,437),W(235,485),W(100,472),
                   W(-85,463),W(-170,452),W(-185,417),W(-187,396),W(-216,333),W(-275,237),
                   W(-285,150),stage->Approach(11)});
    for(bool rear:{false,true})
    {
        const TArray<FVector2D>& course=rear?window:porch;
        const TCHAR* name=rear?TEXT("岔路至后窗"):TEXT("岔路至前门");
        CheckWidth(*this,walk,course,name,20.);
        for(bool reverse:{false,true})
        {
            WalkLane(*this,walk,course,name,reverse);
            CheckClick(*this,walk,course,reverse,name);
        }
    }
    // 疏通走廊之后仍应拒绝进入水井、河道、关门的屋内、实体墙及临崖护栏。
    for(const FVector2D p:{W(620,-430),W(600,-560),W(238,3),W(0,300),W(-434,20),W(-480,20)})
    {
        TestFalse(FString::Printf(TEXT("危险位置或实体 (%.0f,%.0f) 仍阻挡行走"),p.X,p.Y),walk.Clear(p));
        TestFalse(TEXT("单击障碍不可抵达"),walk.Route(p));
    }
    walk.DenDoorOpen=true;
    TestTrue(TEXT("开门后可进入门洞"),walk.Clear(W(238,3)));
    TestFalse(TEXT("开门后侧墙仍有碰撞"),walk.Clear(W(0,300)));
    const FVector2D stall(-1520.,-228.);
    TestFalse(TEXT("移到路旁的花摊在新位置仍挡住角色"),walk.ClearScenery(stall));
    TestFalse(TEXT("不能点击走进花摊内部"),walk.Route(stall));

    // 还原真正的晚饭后剧情，保留驴的动态身体碰撞，重新走过两侧路肩和台阶。
    stage->SetDenWatchBeat(9);
    walk=stage->Walk;
    if(TestTrue(TEXT("居家剧情已将四只动物放回现场"),stage->DenWatchBeat==9 && walk.Animals.Num()==4))
    {
        const FVector2D donkey=walk.Animals[0].Center;
        TestTrue(TEXT("老驴留在前院，角色不能穿过它的身体"),walk.DenDoorOpen &&
            FVector2D::Distance(donkey,W(504,150))<55. && walk.ClearScenery(donkey) && !walk.Clear(donkey));
        CheckWidth(*this,walk,porch,TEXT("老驴居家时的门前道路"),20.);
        for(bool reverse:{false,true})
        {
            WalkLane(*this,walk,porch,TEXT("老驴居家时的门前道路"),reverse);
            CheckClick(*this,walk,porch,reverse,TEXT("老驴居家时的门前道路"));
        }
    }

    if(!FParse::Param(FCommandLine::Get(),TEXT("DenApproachShots")))
    {
        restore();
        return true;
    }
    APlayerController* pc=world->GetFirstPlayerController();
    if(!TestNotNull(TEXT("复核机位的玩家控制器"),pc)){restore();return false;}
    TWeakObjectPtr<AActor> oldView=pc->GetViewTarget();
    ACameraActor* camera=world->SpawnActor<ACameraActor>();
    if(!TestNotNull(TEXT("复核相机"),camera)){restore();return false;}
    if(auto* gameplay=stage->FindComponentByClass<UCameraComponent>())
    {
        camera->GetCameraComponent()->PostProcessSettings=gameplay->PostProcessSettings;
        camera->GetCameraComponent()->PostProcessBlendWeight=gameplay->PostProcessBlendWeight;
    }
    const bool wasTicking=stage->IsActorTickEnabled();
    stage->SetActorTickEnabled(false);
    pc->SetViewTarget(camera);
    world->FlushLevelStreaming(EFlushLevelStreamingType::Full);
    const FString dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Saved/Review/DenApproach"));
    IFileManager::Get().MakeDirectory(*dir,true);
    struct FShot{const TCHAR* File;FVector Eye,LookAt;FVector2D Hero;double Yaw;float Fov;};
    const FShot shots[]={
        {TEXT("01_MillFork"),{1140,-54,172},{720,105,57},{987,57},163.,68.f},
        {TEXT("02_PorchEntrance"),{797,-165,190},{307,19,99},{610,18},177.,61.f},
        {TEXT("03_WindowApproach"),{-110,630,220},{-220,259,80},{-171,449},-110.,67.f},
    };
    for(const auto shot:shots)
    {
        AddCommand(new FFunctionLatentCommand([camera,pc,stage,shot]()
        {
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            stage->RestoreHeroPose(Den::ToWorld(shot.Hero),shot.Yaw);
            camera->SetActorLocationAndRotation(Den::ToWorld(shot.Eye),(shot.LookAt-shot.Eye).Rotation());
            camera->GetCameraComponent()->SetFieldOfView(shot.Fov);
            pc->SetViewTarget(camera);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.65f));
        AddCommand(new FFunctionLatentCommand([dir,shot]()
        {
            FScreenshotRequest::RequestScreenshot(dir/(FString(shot.File)+TEXT(".png")),false,false);
            return true;
        }));
    }
    AddCommand(new FFunctionLatentCommand([camera,pc,oldView,stage,wasTicking,restore]()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return false;
        if(oldView.IsValid())pc->SetViewTarget(oldView.Get());
        camera->Destroy();
        stage->SetActorTickEnabled(wasTicking);
        restore();
        return true;
    }));
    return true;
}
#endif
