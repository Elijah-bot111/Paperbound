#if WITH_DEV_AUTOMATION_TESTS
#include "PaperStage.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "Misc/AutomationTest.h"
#include "Misc/App.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAheStoryGestureTest,"Paperbound.Story.AheGestures",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FAheStoryGestureTest::RunTest(const FString&)
{
    auto* world=AutomationCommon::GetAnyGameWorld();
    if(!world)return false;
    TActorIterator<APaperStage> stages(world);
    if(!stages)return false;
    auto* stage=*stages;auto* skin=stage->HeroSkin();
    if(!skin)return false;
    const int oldScene=stage->Scene;
    const bool fixed=FApp::UseFixedTimeStep();const double oldDelta=FApp::GetFixedDeltaTime();
    FApp::SetFixedDeltaTime(1./60);FApp::SetUseFixedTimeStep(true);
    stage->Open(0);
    struct FCase {EStoryGesture Id;float First,Second;const TCHAR* Name;};
    struct FTake {
        int Phase=0;double Deadline=0;
        FVector Origin,Right,Left;FQuat Neck;
    };
    const FCase cases[]={
        {EStoryGesture::TurnPage,16/30.f,36/30.f,TEXT("翻页")},{EStoryGesture::PlayTune,17/30.f,23/30.f,TEXT("敲奏")},
        {EStoryGesture::FitShoe,22/30.f,37/30.f,TEXT("试鞋")},{EStoryGesture::TendLamp,21/30.f,39/30.f,TEXT("举灯")},
        {EStoryGesture::OpenGate,16/30.f,35/30.f,TEXT("推门")}
    };
    for(const auto& check:cases)
    {
        auto take=MakeShared<FTake>();
        AddCommand(new FFunctionLatentCommand([=,this](){
            auto local=[&](bool left){return skin->GetComponentTransform().InverseTransformPosition(stage->StoryGestureHand(left));};
            if(!take->Phase){
                if(!TestTrue(FString(check.Name)+TEXT("资源可播放"),stage->PlayStoryGesture(check.Id)))return true;
                take->Deadline=FPlatformTime::Seconds()+20;take->Phase=1;return false;
            }
            if(FPlatformTime::Seconds()>take->Deadline){AddError(FString(check.Name)+TEXT("未播放至预期帧"));stage->StopStoryGesture();return true;}
            auto* player=skin->GetSingleNodeInstance();if(!player){AddError(TEXT("角色缺少动画播放器"));return true;}
            float t=player->GetCurrentTime();
            if(take->Phase==1){
                take->Origin=local(false);take->Neck=skin->GetSocketQuaternion(TEXT("head"));take->Phase=2;
            }
            if(take->Phase==2 && t>=check.First){
                take->Right=local(false);take->Left=local(true);
                TestTrue(FString(check.Name)+TEXT("实际角色手腕移动"),(take->Right-take->Origin).Size()>13.);
                TestTrue(FString(check.Name)+TEXT("颈部协同运动"),take->Neck.AngularDistance(skin->GetSocketQuaternion(TEXT("head")))>.025);
                TestTrue(FString(check.Name)+TEXT("双手分开"),(take->Right-take->Left).Size()>6.);
                take->Phase=4;return false;
            }
            if(take->Phase==4 && t>=check.Second){
                const FVector a=take->Right,b=local(false),l=take->Left,other=local(true);
                switch(check.Id){
                    case EStoryGesture::TurnPage:TestTrue(TEXT("右手横过书页，左手稳定压纸"),FMath::Abs(b.Y-a.Y)>10 && (other-l).Size()<4);break;
                    case EStoryGesture::PlayTune:TestTrue(TEXT("右手落锤，左手稳住乐器"),a.Z-b.Z>9 && (other-l).Size()<3);break;
                    case EStoryGesture::FitShoe:TestTrue(TEXT("双手俯身理鞋"),a.Z<64 && b.Z<65 && other.Z<69);break;
                    case EStoryGesture::TendLamp:TestTrue(TEXT("双手举灯"),b.Z-a.Z>9 && other.Z-l.Z>5);break;
                    case EStoryGesture::OpenGate:TestTrue(TEXT("右手持续向前推闩"),b.X-a.X>4);break;
                }
                AddInfo(FString::Printf(TEXT("%s 右手局部 %s -> %s，左手 %s -> %s"),check.Name,*a.ToCompactString(),*b.ToCompactString(),*l.ToCompactString(),*other.ToCompactString()));
                take->Phase=5;
            }
            if(take->Phase==5 && !stage->IsStoryGesturePlaying()){
                TestTrue(FString(check.Name)+TEXT("末帧自然回到步态"),player->GetAnimationAsset()->GetName()==TEXT("BS_AheGaits"));return true;
            }
            return false;
        }));
    }
    AddCommand(new FFunctionLatentCommand([=,this](){
        stage->PlayStoryGesture(EStoryGesture::TurnPage);stage->Open(oldScene);
        TestTrue(TEXT("换场能从进行中的动作恢复步态"),!stage->IsStoryGesturePlaying() && skin->GetSingleNodeInstance()->GetAnimationAsset()->GetName()==TEXT("BS_AheGaits"));
        FApp::SetFixedDeltaTime(oldDelta);FApp::SetUseFixedTimeStep(fixed);return true;
    }));
    return true;
}
#endif
