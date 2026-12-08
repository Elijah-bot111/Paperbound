#if WITH_DEV_AUTOMATION_TESTS
#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Level.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "PaperboundBoard.h"
#include "PaperboundMode.h"
#include "SceneView.h"
#include "SceneViewExtension.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"
#include "UObject/UObjectIterator.h"

namespace
{
// 读取本机最终选用的方法。DX11/SM5 可以将请求的时域方法降级，单看控制台值无法区分。
class FReadMotionView final : public FSceneViewExtensionBase
{
public:
    FReadMotionView(const FAutoRegister& registration,FViewport* gameViewport)
        : FSceneViewExtensionBase(registration),Viewport(gameViewport){}
    void BeginRenderViewFamily(FSceneViewFamily& family) override
    {
        if(family.RenderTarget!=Viewport || family.Views.IsEmpty())return;
        const auto* view=family.Views[0];
        Method=int(view->AntiAliasingMethod);Blur=view->FinalPostProcessSettings.MotionBlurAmount;
        ++Frames;
    }
    FViewport* Viewport;
    int Method=INDEX_NONE,Frames=0;
    float Blur=-1.f;
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAheMotionReadability,"Paperbound.Mill.AheMotionReadability",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FAheMotionReadability::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();
    auto* mode=world?Cast<APaperboundMode>(world->GetAuthGameMode()):nullptr;
    if(!mode || !mode->Presentation() || !GEngine->GameViewport)return false;
    auto b=StaticCastSharedPtr<SPaperboundBoard>(mode->Presentation());
    auto* stage=b->Stage.Get();auto* pc=world->GetFirstPlayerController();
    if(!stage || !pc || !pc->PlayerCameraManager || !stage->HeroSkin())return false;
    auto* gc=GEngine->GameViewport.Get();
    const auto oldState=b->State;const auto oldLayer=b->Screen;const bool oldHints=b->Hints;
    const auto oldSound=b->Sound;TWeakObjectPtr<AActor> oldView=pc->GetViewTarget();
    const int oldScene=stage->Scene;
    auto* aa=IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod"));
    auto* quality=IConsoleManager::Get().FindConsoleVariable(TEXT("r.MotionBlurQuality"));
    const int actualAA=aa->GetInt(),actualBlur=quality->GetInt();
    TestEqual(TEXT("项目使用逐帧抗锯齿"),actualAA,1);
    TestEqual(TEXT("画质分级不会打开运动模糊"),actualBlur,0);
    const bool fixed=FApp::UseFixedTimeStep();
    const double oldDelta=FApp::GetFixedDeltaTime();
    const FString out=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Saved/Review/AheMotion"));
    IFileManager::Get().MakeDirectory(*out,true);
    auto* shot=world->SpawnActor<ACameraActor>();
    auto reader=FSceneViewExtensions::NewExtension<FReadMotionView>(gc->Viewport);
    struct FTrial {int Frame=0,Files=0;double Speed=0.;FVector Start=FVector::ZeroVector,End=FVector::ZeroVector;FDelegateHandle Hook;};
    auto input=[b](FKey key,bool down){
        auto geo=FGeometry::MakeRoot(FVector2f(1100.f,619.f),FSlateLayoutTransform());
        FKeyEvent event(key,FModifierKeysState(),0,false,0,0);
        if(down)b->OnKeyDown(geo,event);else b->OnKeyUp(geo,event);
    };
    b->Sound=false;b->Hints=false;b->State.Visit(1);stage->Open(1);b->Enter(SPaperboundBoard::Layer::Walk);
    const double timeout=FPlatformTime::Seconds()+45.;
    AddCommand(new FFunctionLatentCommand([this,world,stage,timeout](){
        for(TActorIterator<AActor> actor(world);actor;++actor)
            if(actor->ActorHasTag(TEXT("FlourMill")) && actor->GetLevel()->bIsVisible && !actor->IsHidden())
            {
                int actors=0,skins=0;
                for(TActorIterator<APaperStage> s(world);s;++s)if(!s->IsHidden())++actors;
                for(TObjectIterator<USkeletalMeshComponent> c;c;++c)
                    if(c->GetWorld()==world && c->IsRegistered() && c->IsVisible() &&
                        c->GetSkeletalMeshAsset()==stage->HeroSkin()->GetSkeletalMeshAsset())++skins;
                TestEqual(TEXT("实机只有一个绘本舞台"),actors,1);
                TestEqual(TEXT("世界中只显示一套阿禾蒙皮"),skins,1);
                return true;
            }
        if(FPlatformTime::Seconds()<timeout)return false;
        AddError(TEXT("磨坊未载入，无法检查角色运动"));return true;
    }));
    for(int i=0;i<4;++i)
    {
        const bool legacy=i%2==0,follow=i>=2;
        const FString label=FString(follow?TEXT("Follow"):TEXT("Fixed"))+(legacy?TEXT("Before"):TEXT("Current"));
        auto trial=MakeShared<FTrial>();
        AddCommand(new FFunctionLatentCommand([=](){
            aa->SetWithCurrentPriority(legacy?4:actualAA);quality->SetWithCurrentPriority(legacy?4:actualBlur);
            FApp::SetFixedDeltaTime(1./60);FApp::SetUseFixedTimeStep(true);
            stage->Open(1);b->Enter(SPaperboundBoard::Layer::Walk);
            stage->Walk.Pos={-805,-16};stage->Walk.Yaw=0.;stage->Tick(0.f);
            if(auto* p=stage->HeroSkin()->GetSingleNodeInstance())p->SetPosition(0.f,false);
            if(follow)pc->SetViewTarget(stage);
            else
            {
                const FVector eye(-656,-370,118),at(-656,-16,53);
                shot->SetActorLocationAndRotation(eye,(at-eye).Rotation());shot->GetCameraComponent()->SetFieldOfView(47);
                pc->SetViewTarget(shot);
            }
            pc->PlayerCameraManager->SetGameCameraCutThisFrame();
            reader->Method=INDEX_NONE;reader->Frames=0;
            trial->Hook=gc->OnBeginDraw().AddLambda([=](){
                const int f=trial->Frame++;
                // 镜头先积累连续的静止画面，再按实际 W/Shift 起跑。每个游戏渲染帧都继续走和摆臂。
                if(f==18){input(EKeys::LeftShift,true);input(EKeys::W,true);trial->Start=stage->HeroSkin()->GetComponentLocation();}
                if(f==55){input(EKeys::W,false);input(EKeys::LeftShift,false);}
                if(f>=30 && f<=54)trial->Speed=FMath::Max(trial->Speed,stage->Walk.Velocity.Size());
                if(f==73)trial->End=stage->HeroSkin()->GetComponentLocation();
                if((f>=35 && f<47) || (f>=68 && f<72))
                {
                    const auto file=out/FString::Printf(TEXT("%s_%02d.png"),*label,f);
                    FScreenshotRequest::RequestScreenshot(file,false,false);++trial->Files;
                }
            });
            return true;
        }));
        AddCommand(new FFunctionLatentCommand([this,trial,reader,gc,legacy,label](){
            if(trial->Frame<74)return false;
            gc->OnBeginDraw().Remove(trial->Hook);
            AddInfo(FString::Printf(TEXT("%s 实际 AA=%d, 相机最终运动模糊 %.3f, 跑速 %.0f cm/s, 位移 %.0f cm, 连续运动及停步取景 %d 张"),
                *label,reader->Method,reader->Blur,trial->Speed,FVector::Distance(trial->Start,trial->End),trial->Files));
            TestTrue(TEXT("真实输入触发奔跑和位移"),trial->Speed>210. && FVector::Distance(trial->Start,trial->End)>100.);
            TestTrue(TEXT("实际游戏渲染器产生有效视图"),reader->Frames>=72 && reader->Method!=INDEX_NONE);
            TestEqual(TEXT("已请求完整运动与停步取帧"),trial->Files,16);
            if(!legacy)
            {
                TestEqual(TEXT("当前实际使用 FXAA"),reader->Method,int(AAM_FXAA));
                TestTrue(TEXT("相机后处理没有施加模糊"),FMath::IsNearlyZero(reader->Blur));
            }
            return true;
        }));
    }
    AddCommand(new FFunctionLatentCommand([=](){
        aa->SetWithCurrentPriority(actualAA);quality->SetWithCurrentPriority(actualBlur);
        FApp::SetUseFixedTimeStep(fixed);FApp::SetFixedDeltaTime(oldDelta);
        b->State=oldState;b->Hints=oldHints;b->Sound=oldSound;stage->Open(oldScene);b->Enter(oldLayer);
        pc->SetViewTarget(oldView.IsValid()?oldView.Get():stage);shot->Destroy();return true;
    }));
    return true;
}
#endif
