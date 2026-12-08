#if WITH_DEV_AUTOMATION_TESTS
#include "PaperStage.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMillGardenGateTest,"Paperbound.Story.GardenGate",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)

bool FMillGardenGateTest::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();
    if(!world)return false;
    TActorIterator<APaperStage> stages(world);
    if(!stages)return false;
    auto* stage=*stages;
    auto* skin=stage->HeroSkin();
    if(!skin)return false;
    const int oldScene=stage->Scene;
    const double timeout=FPlatformTime::Seconds()+35;
    // 逐帧取样交给引擎自己的组件 tick：把动作时钟定在第 f/30 秒，等引擎把新姿势真正求值到骨骼上再量。
    // 手动 SetPosition 之后直接调 TickAnimation/RefreshBoneTransforms 并不可靠——组件那一帧派发的并行求值
    // 任务还挂着时 RefreshBoneTransforms 会套用旧结果直接返回，手腕永远停在待机姿势，间距随帧序随机翻车。
    struct FSweep
    {
        TWeakObjectPtr<AActor> Handle;
        double MaxGap=0.,Deadline=0.;
        FVector WorstHand=FVector::ZeroVector,WorstBrass=FVector::ZeroVector,OriginHand=FVector::ZeroVector;
        int Frame=0,Sample=0;
        FString Trace;
        bool Reached=false,LatchOnGate=true,ClosedHeld=true,Logged=false;
    };
    auto sweep=MakeShared<FSweep>();
    stage->Open(1);
    AddCommand(new FFunctionLatentCommand([this,stage,skin,world,oldScene,timeout,sweep]()
    {
        AActor* handle=nullptr;
        for(TActorIterator<AActor> it(world);it;++it)
            if(it->ActorHasTag(TEXT("GardenLatchHandle")) && !it->IsHidden()){handle=*it;break;}
        if(!handle && FPlatformTime::Seconds()<timeout)return false;
        if(!TestNotNull(TEXT("已载入原篱门的实体黄铜指扣"),handle)){stage->Open(oldScene);return true;}
        stage->Open(1);stage->Tick(0);
        // 岛屿网格与蒙皮可能还在异步编译；等编译结束并空跑几帧，骨骼与地面的高度才和实机一致。
        FAssetCompilingManager::Get().FinishAllCompilation();
        if(GShaderCompilingManager)GShaderCompilingManager->FinishAllCompilation();
        for(int warm=0;warm<4;++warm)stage->Tick(0.f);
        TestFalse(TEXT("合奏之前门闩仍锁住"),stage->CanPushGardenGate());
        stage->PoseGardenGate(GardenGate::ClipEnd);
        TestEqual(TEXT("锁定阶段跳过动作也不能提前推开"),stage->Walk.GateAngle,GardenGate::Closed);
        stage->Reflect(2,0);
        TestTrue(TEXT("合奏完成后可以自己开门"),stage->CanPushGardenGate());
        TestTrue(TEXT("院外能沿实路走到扣手前"),stage->Walk.Route(stage->Approach(6)));
        stage->Walk.Stop();stage->Walk.Pos=stage->Approach(6);stage->Walk.Yaw=90.;stage->Tick(0);
        TestFalse(TEXT("关门时石径中线被门板占据"),stage->Walk.Clear({-9,214}));
        if(!TestTrue(TEXT("真实角色推门动作已加载"),stage->PlayStoryGesture(EStoryGesture::OpenGate))){stage->Open(oldScene);return true;}
        sweep->Handle=handle;sweep->Deadline=FPlatformTime::Seconds()+240;
        return true;
    }));
    AddCommand(new FFunctionLatentCommand([this,stage,skin,sweep]()
    {
        auto* player=skin->GetSingleNodeInstance();
        if(!TestNotNull(TEXT("推门使用实际的骨骼动画播放器"),player))return true;
        if(!sweep->Logged)
        {
            sweep->Logged=true;
            // 速率置零后动作时钟只由本测试推进，取样不受帧间隔影响。
            player->SetPlayRate(0.f);
            AddInfo(FString::Printf(TEXT("动作资产 %s 时长 %.3f 速率 %.2f 网格编译中 %d 骨骼数 %d"),
                player->GetCurrentAsset()?*player->GetCurrentAsset()->GetName():TEXT("无"),
                player->GetCurrentAsset()?player->GetCurrentAsset()->GetPlayLength():0.f,
                player->GetPlayRate(),
                skin->GetSkeletalMeshAsset()&&skin->GetSkeletalMeshAsset()->IsCompiling()?1:0,
                skin->GetNumBones()));
        }
        if(FPlatformTime::Seconds()>sweep->Deadline)return true;
        const int phase=sweep->Frame%3;
        if(phase==0)
        {
            player->SetPosition(sweep->Sample/30.f,false);
            sweep->Frame++;return false;
        }
        if(phase==1){sweep->Frame++;return false;}
        const double elapsed=sweep->Sample/30.;
        const FVector local=skin->GetComponentTransform().InverseTransformPosition(stage->StoryGestureHand(false));
        if(sweep->Sample==0)sweep->OriginHand=local;
        if(sweep->Sample==0||sweep->Sample==8||sweep->Sample==16||sweep->Sample==24||sweep->Sample==35)
            sweep->Trace+=FString::Printf(TEXT("第 %d 帧 时间 %.3f 手局部 %s\n"),sweep->Sample,player->GetCurrentTime(),*local.ToString());
        sweep->Frame++;sweep->Sample++;
        stage->PoseGardenGate(elapsed);
        const FVector brass=sweep->Handle->GetActorTransform().TransformPosition(GardenGate::Grip);
        if(!brass.Equals(stage->GardenLatchContact(),.12))sweep->LatchOnGate=false;
        if(elapsed<16./30.)
        {
            if(!FMath::IsNearlyEqual(stage->Walk.GateAngle,GardenGate::Closed,.03))sweep->ClosedHeld=false;
            return false;
        }
        const FVector hand=stage->StoryGestureHand(false);
        const double gap=FVector::Distance(hand,brass);
        if(gap>sweep->MaxGap){sweep->MaxGap=gap;sweep->WorstHand=hand;sweep->WorstBrass=brass;}
        sweep->Reached=true;
        return sweep->Sample>35;
    }));
    AddCommand(new FFunctionLatentCommand([this,stage,skin,oldScene,sweep]()
    {
        AddInfo(sweep->Trace);
        AddInfo(FString::Printf(TEXT("实际蒙皮右腕到扣手最大间距 %.2f cm"),sweep->MaxGap));
        AddInfo(FString::Printf(TEXT("主角 %s 缩放 %.3f 偏航 %.2f"),*skin->GetComponentLocation().ToString(),skin->GetComponentScale().X,skin->GetComponentRotation().Yaw));
        AddInfo(FString::Printf(TEXT("最差帧 手 %s 扣手 %s"),*sweep->WorstHand.ToString(),*sweep->WorstBrass.ToString()));
        TestTrue(TEXT("伸手前门扇保持关闭"),sweep->ClosedHeld);
        TestTrue(TEXT("扣手保持在实际旋转的门板上"),sweep->LatchOnGate);
        TestTrue(TEXT("动作推进到扣手触碰帧"),sweep->Reached);
        TestTrue(TEXT("推门动作真的带动了蒙皮手腕"),(skin->GetComponentTransform().InverseTransformPosition(stage->StoryGestureHand(false))-sweep->OriginHand).Size()>10.);
        TestTrue(TEXT("掌根在指扣的触及范围之内"),sweep->Reached && sweep->MaxGap<6.0);
        const double pressed=stage->Walk.GateAngle;
        TestTrue(TEXT("手指按下时门扇随手前送"),pressed>GardenGate::Closed+4 && pressed<GardenGate::Closed+6);
        // 非常规大帧或直接跳过也须尊重门扇扫过的整段体积。
        const int blocker=stage->Walk.Animals.Add({{-3.,258.},{1.,0.},10.,8.});
        stage->PoseGardenGate(GardenGate::ClipEnd);
        TestTrue(TEXT("跳过时不会扫进小动物"),stage->Walk.GateAngle<GardenGate::Open-5.);
        stage->Walk.Animals.RemoveAt(blocker);
        stage->Walk.Pos={-35,273};
        stage->PoseGardenGate(GardenGate::ClipEnd);
        TestTrue(TEXT("演员挡住门扇时保留安全开角"),stage->Walk.ClearGate(stage->Walk.Pos,stage->Walk.GateAngle) && stage->Walk.GateAngle<GardenGate::Open-5.);
        stage->Walk.Pos=stage->GardenGateApproach();
        for(int frame=0;frame<80;++frame)stage->Tick(1.f/60.f);
        TestTrue(TEXT("让开后门扇能够继续打开"),FMath::IsNearlyEqual(stage->Walk.GateAngle,GardenGate::Open,.03));
        {
            FString blocked;
            for(int y=184;y<=249;y+=5)
            {
                const FVector2D p(-9.,double(y));
                if(stage->Walk.Clear(p))continue;
                FString why;
                for(int i=0;i<stage->Walk.Animals.Num();++i)
                    if(stage->Walk.Animals[i].DistanceTo(p)<22.)
                        why+=FString::Printf(TEXT(" 动物%d(%.0f,%.0f)距%.1f"),i,stage->Walk.Animals[i].Center.X,stage->Walk.Animals[i].Center.Y,stage->Walk.Animals[i].DistanceTo(p));
                if(!stage->Walk.ClearScenery(p))why+=TEXT(" 场景障碍");
                if(!stage->Walk.ClearGate(p,stage->Walk.GateAngle))why+=FString::Printf(TEXT(" 门扇(开角%.1f)"),stage->Walk.GateAngle);
                blocked+=FString::Printf(TEXT(" y=%d:%s"),y,*why);
            }
            if(!blocked.IsEmpty())AddInfo(TEXT("中线受阻 ")+blocked);
        }
        for(int y=184;y<=249;y+=5)TestTrue(TEXT("开门后人物可以沿中线穿过"),stage->Walk.Clear({-9.,double(y)}));
        TestFalse(TEXT("打开的门不会重复触发演出"),stage->CanPushGardenGate());
        stage->StopStoryGesture();stage->Open(1);stage->Reflect(3,1);
        for(int frame=0;frame<90;++frame)stage->Tick(1.f/60.f);
        TestTrue(TEXT("带题记回访仍可直接过门"),FMath::IsNearlyEqual(stage->Walk.GateAngle,GardenGate::Open,.03));
        stage->Open(oldScene);
        return true;
    }));
    return true;
}
#endif
