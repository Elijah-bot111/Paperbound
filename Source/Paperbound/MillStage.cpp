#include "PaperStage.h"
#include "Engine/Level.h"
#include "Engine/LevelStreamingDynamic.h"
#include "EngineUtils.h"
#include "Components/LightComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/AssetManager.h"
#include "Engine/StaticMesh.h"
#include "Engine/StreamableManager.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInterface.h"
#if WITH_EDITOR
#include "StaticMeshCompiler.h"
#include "TextureCompiler.h"
#endif

// 在绘本中流入同一张可编辑关卡；直接打开磨坊地图试玩时复用已有演员。
void APaperStage::ShowMill(bool show)
{
    // 在阁楼读书时先请求磨坊外墙。首次翻页只等待正要展示的网格、着色器和图集。
    static const FSoftObjectPath FacadePath(TEXT("/Game/Mill/Tripo/SM_MillFacade.SM_MillFacade"));
    static const FSoftObjectPath MaterialPath(TEXT("/Game/Mill/Tripo/M_TripoMill.M_TripoMill"));
    static const FSoftObjectPath PaintPath(TEXT("/Game/Mill/Tripo/T_MillBaseColor.T_MillBaseColor"));
    if (!MillFacadeAssets)
    {
        TArray<FSoftObjectPath> Assets{FacadePath,MaterialPath,PaintPath};
        MillFacadeAssets=UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Assets));
    }
    if (show && !MillFacadePrepared && MillFacadeAssets)
    {
        MillFacadeAssets->WaitUntilComplete();
        auto* Mesh=Cast<UStaticMesh>(FacadePath.ResolveObject());
        auto* Paint=Cast<UTexture2D>(PaintPath.ResolveObject());
        auto* Mat=Cast<UMaterialInterface>(MaterialPath.ResolveObject());
        if (ensure(Mesh && Paint && Mat))
        {
#if WITH_EDITOR
            UTexture* Texture=Paint;
            FStaticMeshCompilingManager::Get().FinishCompilation(MakeArrayView(&Mesh,1));
            FTextureCompilingManager::Get().FinishCompilation(MakeArrayView(&Texture,1));
            Mat->EnsureIsComplete();
#endif
            Paint->SetForceMipLevelsToBeResident(5.0f);
            if (!Paint->IsFullyStreamedIn())
            {
                Paint->StreamIn(Paint->GetNumMipsAllowed(false),true);
                Paint->WaitForStreaming();
            }
            MillFacadePrepared=true;
        }
    }
    MillActorsReady = false;
    MillSails.Reset();
    MillGate.Reset();
    GateIron.Reset();GateHandle.Reset();
    GardenGateReleased=false;GardenHandlePitch=0.;GardenPoseTime=-1.;
    Walk.GateAngle=GardenRequestedAngle=GardenGate::Closed;
    Camera->PostProcessSettings.bOverride_AutoExposureBias = show;
    Camera->PostProcessSettings.AutoExposureBias = .1f;
    if (GetWorld()->GetMapName().EndsWith(TEXT("BremenMill")))
    {
        for (TActorIterator<AActor> it(GetWorld()); it; ++it)
            if (it->ActorHasTag(TEXT("MillAuthored"))) it->SetActorHiddenInGame(!show || it->ActorHasTag(TEXT("RetiredScenery")));
        return;
    }
    if (!MillLevel && show)
    {
        bool ok = false;
        MillLevel = ULevelStreamingDynamic::LoadLevelInstance(this, TEXT("/Game/Mill/BremenMill"), FVector::ZeroVector, FRotator::ZeroRotator, ok);
        ensureMsgf(ok,TEXT("BremenMill could not stream"));
    }
    if (MillLevel)
    {
        MillLevel->SetShouldBeVisible(show);
        MillLevel->SetShouldBeLoaded(show);
    }
}

// 风翼绕水平轴转动；门扇以实际铰链为原点，碰撞与画面共用当前开角。
void APaperStage::AnimateMill(double dt)
{
    if (Scene != 1) return;
    if (!MillActorsReady)
    {
        ULevel* level = MillLevel ? MillLevel->GetLoadedLevel() : GetWorld()->PersistentLevel.Get();
        if (!level) return;
        for (AActor* actor : level->Actors)
        {
            if (!IsValid(actor)) continue;
            if (actor->ActorHasTag(TEXT("OldDonkey")) || actor->ActorHasTag(TEXT("SillCat")) || actor->ActorHasTag(TEXT("RetiredScenery"))) actor->SetActorHiddenInGame(true);
            if (actor->ActorHasTag(TEXT("PreviewLight")))
                if (auto* light = actor->FindComponentByClass<ULightComponent>()) light->SetVisibility(false);
            if (actor->ActorHasTag(TEXT("Sails"))) MillSails = actor;
            if (actor->ActorHasTag(TEXT("GateLeaf"))) MillGate = actor;
            if (actor->ActorHasTag(TEXT("GardenLatchIron"))) GateIron=actor;
            if (actor->ActorHasTag(TEXT("GardenLatchHandle"))) GateHandle=actor;
        }
        MillActorsReady = MillGate.IsValid() && MillSails.IsValid() && GateIron.IsValid() && GateHandle.IsValid();
    }
    // 风轴倾角与朝向存在关卡里，这里只驱动绕风轴的自转。
    if (MillSails.IsValid())
    {
        const FRotator pose = MillSails->GetActorRotation();
        MillSails->SetActorRotation({pose.Pitch,pose.Yaw,FMath::Fmod(Elapsed*13.,360.)});
    }
    // 受阻时保存期望开角，等演员离开后继续。
    SwingGardenGate(Walk.GateAngle+FMath::Clamp(GardenRequestedAngle-Walk.GateAngle,-dt*115.,dt*115.));
}
