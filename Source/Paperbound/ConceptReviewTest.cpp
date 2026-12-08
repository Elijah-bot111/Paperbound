#if WITH_DEV_AUTOMATION_TESTS
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "AssetCompilingManager.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "PaperStage.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "ShaderCompiler.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

// 读取 Saved/Review/ConceptViews.json，按其中的机位清单逐个取景并写入 Saved/Review/Concept。
// 机位、主角站位与场景都写在 JSON 里，改清单不需要重新编译。
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FConceptReview, "Paperbound.Mill.ConceptReview",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

namespace
{
struct FConceptView
{
    FString Name;
    FVector Eye = FVector::ZeroVector, At = FVector::ZeroVector;
    FRotator Rot = FRotator::ZeroRotator;
    bool UseRot = false;
    float Fov = 60.f, Wait = .45f;
    int Scene = 1;
    bool HasHero = false;
    FVector2D HeroPos = FVector2D::ZeroVector;
    double HeroYaw = 0.;
    bool HideHero = false;
};

FVector JsonVec(const TSharedPtr<FJsonObject> &o, const TCHAR *field, const FVector &fallback)
{
    const TArray<TSharedPtr<FJsonValue>> *arr = nullptr;
    if (!o.IsValid() || !o->TryGetArrayField(field, arr) || arr->Num() < 3)
        return fallback;
    return FVector((*arr)[0]->AsNumber(), (*arr)[1]->AsNumber(), (*arr)[2]->AsNumber());
}
} // namespace

bool FConceptReview::RunTest(const FString &)
{
    UWorld *world = AutomationCommon::GetAnyGameWorld();
    if (!world)
        return false;
    TActorIterator<APaperStage> stages(world);
    if (!stages)
    {
        AddError(TEXT("缺少绘本舞台"));
        return false;
    }
    auto *stage = *stages;
    // 复核图固定用 1600x900 取景，窗口尺寸不受桌面大小限制。
    if (GEngine)
    {
        GEngine->Exec(world, TEXT("r.SetRes 1600x900w"));
        GEngine->Exec(world, TEXT("r.Streaming.PoolSize 0"));
        GEngine->Exec(world, TEXT("r.Streaming.FullyLoadUsedTextures 1"));
    }
    auto *pc = world->GetFirstPlayerController();
    if (!pc || !pc->PlayerCameraManager)
        return false;

    const FString configPath = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("ArtSource/Mill/ConceptViews.json"));
    FString text;
    if (!FFileHelper::LoadFileToString(text, *configPath))
    {
        AddError(FString::Printf(TEXT("读不到机位清单 %s"), *configPath));
        return false;
    }
    TSharedPtr<FJsonObject> root;
    const TSharedRef<TJsonReader<>> reader = TJsonReaderFactory<>::Create(text);
    if (!FJsonSerializer::Deserialize(reader, root) || !root.IsValid())
    {
        AddError(TEXT("机位清单不是合法 JSON"));
        return false;
    }
    const FString dest = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Saved/Review/Concept"));
    IFileManager::Get().MakeDirectory(*dest, true);

    TArray<FConceptView> views;
    for (const TSharedPtr<FJsonValue> &value : root->GetArrayField(TEXT("views")))
    {
        const TSharedPtr<FJsonObject> o = value->AsObject();
        if (!o.IsValid())
            continue;
        FConceptView v;
        v.Name = o->GetStringField(TEXT("name"));
        v.Eye = JsonVec(o, TEXT("eye"), FVector::ZeroVector);
        v.At = JsonVec(o, TEXT("at"), FVector::ZeroVector);
        if (o->HasField(TEXT("rot")))
        {
            const FVector r = JsonVec(o, TEXT("rot"), FVector::ZeroVector);
            v.Rot = FRotator(r.X, r.Y, r.Z);
            v.UseRot = true;
        }
        v.Fov = o->HasField(TEXT("fov")) ? float(o->GetNumberField(TEXT("fov"))) : 60.f;
        v.Wait = o->HasField(TEXT("wait")) ? float(o->GetNumberField(TEXT("wait"))) : .45f;
        v.Scene = o->HasField(TEXT("scene")) ? int32(o->GetNumberField(TEXT("scene"))) : 1;
        if (o->HasField(TEXT("hero")))
        {
            const TSharedPtr<FJsonObject> h = o->GetObjectField(TEXT("hero"));
            v.HasHero = true;
            const FVector p = JsonVec(h, TEXT("pos"), FVector::ZeroVector);
            v.HeroPos = FVector2D(p.X, p.Y);
            v.HeroYaw = h->HasField(TEXT("yaw")) ? h->GetNumberField(TEXT("yaw")) : 0.;
        }
        v.HideHero = o->HasField(TEXT("hide_hero")) && o->GetBoolField(TEXT("hide_hero"));
        views.Add(v);
    }
    if (!TestTrue(TEXT("机位清单非空"), views.Num() > 0))
        return false;

    const bool ticking = stage->IsActorTickEnabled();
    const int oldScene = stage->Scene;
    const auto oldPos = stage->Walk.Pos;
    const double oldYaw = stage->Walk.Yaw;
    const bool walking = stage->Walking;
    TWeakObjectPtr<AActor> oldView = pc->GetViewTarget();

    stage->SetActorTickEnabled(false);
    auto *shot = world->SpawnActor<ACameraActor>();
    auto *camera = shot->GetCameraComponent();
    if (auto *gameplay = stage->FindComponentByClass<UCameraComponent>())
    {
        camera->PostProcessSettings = gameplay->PostProcessSettings;
        camera->PostProcessBlendWeight = gameplay->PostProcessBlendWeight;
    }
    pc->SetViewTarget(shot);
    // 先翻到磨坊岛，等关卡流入后机位才取得到实景。
    if (stage->Scene != 1)
        stage->Open(1);
    auto *hero = stage->HeroSkin();
    const double timeout = FPlatformTime::Seconds() + 40.;
    AddCommand(new FFunctionLatentCommand([this, world, stage, timeout]() {
        for (TActorIterator<AActor> a(world); a; ++a)
            if (a->ActorHasTag(TEXT("FlourMill")) && a->GetLevel()->bIsVisible && !a->IsHidden())
            {
                stage->Tick(1.f / 60);
                FAssetCompilingManager::Get().FinishAllCompilation();
                if (GShaderCompilingManager)
                    GShaderCompilingManager->FinishAllCompilation();
                return true;
            }
        if (FPlatformTime::Seconds() < timeout)
            return false;
        AddError(TEXT("磨坊没有流入，实景取景失败"));
        return true;
    }));
    // 材质着色器要等首帧真的画出来才提交编译，先空跑几帧再等编译结束，否则取景会拍到默认材质。
    AddCommand(new FWaitLatentCommand(1.5f));
    AddCommand(new FFunctionLatentCommand([]() {
        FAssetCompilingManager::Get().FinishAllCompilation();
        if (GShaderCompilingManager)
            GShaderCompilingManager->FinishAllCompilation();
        return true;
    }));

    for (const FConceptView &view : views)
    {
        AddCommand(new FFunctionLatentCommand([stage, shot, pc, hero, view]() {
            if (FScreenshotRequest::IsScreenshotRequested())
                return false;
            if (stage->Scene != view.Scene)
                stage->Open(view.Scene);
            stage->Walk.Stop();
            stage->Walking = false;
            if (view.HasHero)
            {
                stage->Walk.Pos = view.HeroPos;
                stage->Walk.Yaw = view.HeroYaw;
            }
            stage->Tick(0.f);
            if (hero)
                hero->SetVisibility(!view.HideHero, true);
            shot->SetActorLocationAndRotation(view.Eye,
                                              view.UseRot ? view.Rot : (view.At - view.Eye).Rotation());
            shot->GetCameraComponent()->SetFieldOfView(view.Fov);
            pc->PlayerCameraManager->UpdateCamera(1.f / 24);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.25f));
        AddCommand(new FFunctionLatentCommand([]() {
            FAssetCompilingManager::Get().FinishAllCompilation();
            if (GShaderCompilingManager)
                GShaderCompilingManager->FinishAllCompilation();
            return true;
        }));
        AddCommand(new FWaitLatentCommand(view.Wait));
        AddCommand(new FFunctionLatentCommand([dest, view]() {
            if (FScreenshotRequest::IsScreenshotRequested())
                return false;
            FScreenshotRequest::RequestScreenshot(dest / (view.Name + TEXT(".png")), false, false);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.35f));
    }

    AddCommand(new FFunctionLatentCommand([this, dest, views, shot, pc, stage, oldScene, oldPos, oldYaw, walking, oldView, ticking]() {
        if (FScreenshotRequest::IsScreenshotRequested())
            return false;
        for (const FConceptView &view : views)
            TestTrue(FString::Printf(TEXT("%s 已写入取景目录"), *view.Name),
                     IFileManager::Get().FileSize(*(dest / (view.Name + TEXT(".png")))) > 2048);
        stage->SetActorTickEnabled(ticking);
        stage->Open(oldScene);
        stage->Walking = walking;
        stage->Walk.Pos = oldPos;
        stage->Walk.Yaw = oldYaw;
        pc->SetViewTarget(oldView.IsValid() ? oldView.Get() : stage);
        shot->Destroy();
        return true;
    }));
    return true;
}
#endif
