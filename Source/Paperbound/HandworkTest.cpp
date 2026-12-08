#if WITH_DEV_AUTOMATION_TESTS
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "PaperStage.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FStoryWorkTableTest,"Paperbound.Story.HandworkContact",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FStoryWorkTableTest::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();
    if(!world)return false;
    TActorIterator<APaperStage> stages(world);if(!stages)return false;
    auto* stage=*stages;auto* skin=stage->HeroSkin();if(!skin)return false;
    const int originalScene=stage->Scene;
    const bool fixed=FApp::UseFixedTimeStep();const double delta=FApp::GetFixedDeltaTime();
    FApp::SetFixedDeltaTime(1./60);FApp::SetUseFixedTimeStep(true);
    const EStoryGesture gestures[]={EStoryGesture::PlayTune,EStoryGesture::FitShoe,EStoryGesture::TendLamp};
    // 鞋匠铺与星空两页已从流程删除，只剩磨坊页的敲谱；恢复那两页时把上限改回 3。
    for(int chapter=1;chapter<=1;++chapter)
    {
        const auto gesture=gestures[chapter-1];
        struct FProbe{
            double Deadline=0.,Nearest=1000.,Highest=0.,InitialZ=0.;
            int Hits=0;bool InsideStrike=false;
            TWeakObjectPtr<UStaticMeshComponent> Tool,Bench;
            FVector Nest=FVector::ZeroVector;
        };
        auto probe=MakeShared<FProbe>();
        AddCommand(new FFunctionLatentCommand([=,this](){
            if(!probe->Tool.IsValid())
            {
                stage->Open(chapter);
                const FVector2D dock=stage->Approach(1);const double floor=stage->Walk.FloorZ(dock);
                TestTrue(TEXT("保留任务落脚点的净空"),stage->Walk.ClearScenery(dock));
                TestFalse(TEXT("角色不能走穿工作台中心"),stage->Walk.ClearScenery(dock+FVector2D(25,0)));
                stage->Walk.Pos=dock;stage->Walk.Yaw=0.;stage->Walk.Stop();stage->Tick(0.f);
                for(auto* c:stage->GetComponentsByTag(UStaticMeshComponent::StaticClass(),TEXT("StoryHandTool")))probe->Tool=Cast<UStaticMeshComponent>(c);
                for(auto* c:stage->GetComponentsByTag(UStaticMeshComponent::StaticClass(),TEXT("StoryWorkBench")))probe->Bench=Cast<UStaticMeshComponent>(c);
                if(!TestTrue(TEXT("进入章节即可见成套工具和支撑"),probe->Tool.IsValid() && probe->Bench.IsValid()))return true;
                probe->Nest=probe->Tool->GetRelativeLocation();
                const FVector focus=stage->PrepareStoryHandProps(gesture);
                TestTrue(TEXT("镜头焦点在工作台上方"),focus.Z>floor+40 && focus.Z<floor+70);
                if(!stage->PlayStoryGesture(gesture)){AddError(TEXT("缺少道具对应动作"));return true;}
                probe->InitialZ=probe->Nest.Z;probe->Deadline=FPlatformTime::Seconds()+30.;
                return false;
            }
            if(FPlatformTime::Seconds()>probe->Deadline){AddError(TEXT("工具跟手检查超时"));return true;}
            auto* tool=probe->Tool.Get();auto* bench=probe->Bench.Get();if(!tool || !bench)return true;
            if(stage->IsStoryGesturePlaying())
            {
                const double t=skin->GetSingleNodeInstance()->GetCurrentTime();
                stage->PoseStoryHandProps(gesture,t);
                const FTransform base=bench->GetComponentTransform();
                const FVector grip=base.InverseTransformPosition(tool->GetComponentLocation());
                if(t>.7 && t<1.5)
                    TestTrue(TEXT("握柄始终处于右手范围内"),FVector::Distance(tool->GetComponentLocation(),stage->StoryGestureHand(false))<9.5);
                if(chapter==1){
                    const FVector head=base.InverseTransformPosition(tool->GetComponentTransform().TransformPosition({11.7,0,-6.2}));
                    if(t>.56 && t<1.78 && head.X>22 && head.X<39 && FMath::Abs(head.Y)<13){
                        const double gap=head.Z-2.-47.5;
                        TestTrue(TEXT("锤头没有贯穿音板"),gap>-.7);
                        const bool down=gap<1.65;
                        if(down && !probe->InsideStrike)++probe->Hits;
                        probe->InsideStrike=down;
                    }
                }
                if(chapter==2 && t>.76 && t<1.42){
                    const FVector tip=base.InverseTransformPosition(tool->GetComponentTransform().TransformPosition({1.6,-6.3,-4.5}));
                    const double pass=FMath::SmoothStep(.72,1.44,t);
                    const FVector seam(20.5+3.4*pass,2.25,48.3-.8*pass);
                    probe->Nearest=FMath::Min(probe->Nearest,FVector::Distance(tip,seam));
                    TestTrue(TEXT("锥尖留在鞋帮边缘"),FVector::Distance(tip,seam)<2.1);
                }
                if(chapter==3){
                    const double lift=tool->GetRelativeLocation().Z-probe->InitialZ;
                    TestTrue(TEXT("灯底不穿入烛台"),lift>-.05);probe->Highest=FMath::Max(probe->Highest,lift);
                }
                return false;
            }
            stage->ClearStoryHandProps();
            TestTrue(TEXT("结束后工具回到物理支架"),tool->GetRelativeLocation().Equals(probe->Nest,.01));
            if(chapter==1)TestEqual(TEXT("三次落锤触及音板"),probe->Hits,3);
            if(chapter==2)TestTrue(TEXT("针尖实际触及鞋帮"),probe->Nearest<.35);
            if(chapter==3)TestTrue(TEXT("星灯被真实提起"),probe->Highest>9.);
            AddInfo(FString::Printf(TEXT("章节%d 落锤%d次，鞋缝最近%.2f cm，灯升高%.2f cm"),chapter,probe->Hits,probe->Nearest,probe->Highest));
            return true;
        }));
    }
    AddCommand(new FFunctionLatentCommand([=,this](){
        stage->Open(0);
        TestTrue(TEXT("离开故事不再渲染旧物件"),stage->GetComponentsByTag(UStaticMeshComponent::StaticClass(),TEXT("StoryHandTool")).IsEmpty());
        stage->Open(originalScene);FApp::SetFixedDeltaTime(delta);FApp::SetUseFixedTimeStep(fixed);return true;
    }));
    return true;
}
#endif
