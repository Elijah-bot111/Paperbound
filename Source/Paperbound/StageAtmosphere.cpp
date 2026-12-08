#include "PaperStage.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkyLight.h"

// 舞台光在开场一次建好，章节切换时只改方向与强度。外景是低角度的金色斜阳，
// 主光方位与天空着色器里的日盘一致（指向太阳的向量为 .52,-.78,.32），所以长影与天光同向。
void APaperStage::MakeAtmosphere()
{
    UWorld *world = GetWorld();
    Sun = world->SpawnActor<ADirectionalLight>();
    auto *sun = Cast<UDirectionalLightComponent>(Sun->GetLightComponent());
    sun->SetMobility(EComponentMobility::Movable);
    sun->SetLightColor(FColor(255, 198, 150));
    sun->SetIntensity(3.3f);
    sun->SetCastShadows(true);
    sun->SetLightSourceAngle(1.4f);
    sun->SetDynamicShadowDistanceMovableLight(16000.f);
    sun->SetDynamicShadowCascades(4);
    sun->SetCascadeDistributionExponent(2.4f);
    sun->ContactShadowLength = 0.03f;
    sun->bEnableLightShaftOcclusion = true;
    sun->SetOcclusionMaskDarkness(0.35f);
    sun->bEnableLightShaftBloom = true;
    sun->BloomScale = 0.2f;
    sun->BloomThreshold = 1.f;
    sun->BloomTint = FColor(255, 210, 165);
    sun->VolumetricScatteringIntensity = 2.2f;
    // 主光与补光优先级分开，前向着色与体积雾才不会每次都提示"多个方向光竞争"。
    sun->ForwardShadingPriority = 1;

    // 背光面的冷紫补光不投影，只把暗部从死黑里托起来。
    Fill = world->SpawnActor<ADirectionalLight>();
    auto *fill = Cast<UDirectionalLightComponent>(Fill->GetLightComponent());
    fill->SetMobility(EComponentMobility::Movable);
    Fill->SetActorRotation({-40.f, -56.f, 0.f});
    fill->SetLightColor(FColor(200, 192, 255));
    fill->SetIntensity(0.45f);
    fill->SetCastShadows(false);
    fill->VolumetricScatteringIntensity = 0.f;
    fill->ForwardShadingPriority = 0;

    Sky = world->SpawnActor<ASkyLight>();
    auto *sky = Sky->GetLightComponent();
    sky->SetMobility(EComponentMobility::Movable);
    Sky->SetActorLocation({600.f, 0.f, 2400.f});
    sky->SourceType = SLS_CapturedScene;
    sky->SkyDistanceThreshold = 9000.f; // 天空球半径 14300，岛体都在阈值之内，不会被拍进环境光。
    sky->bLowerHemisphereIsBlack = true;
    sky->LowerHemisphereColor = FLinearColor(0.17f, 0.15f, 0.21f);
    sky->SetIntensity(2.3f);

    Haze = world->SpawnActor<AExponentialHeightFog>();
    Haze->SetActorLocation({0.f, 0.f, -120.f});
    auto *fog = Haze->GetComponent();
    fog->SetFogDensity(0.026f);
    fog->SetFogHeightFalloff(0.04f);
    fog->SetFogCutoffDistance(12000.f); // 天空球自带天色，不再被雾盖成灰白。
    fog->SetFogInscatteringColor(FLinearColor(0.50f, 0.38f, 0.56f));
    fog->SetDirectionalInscatteringColor(FLinearColor(1.f, 0.55f, 0.30f));
    fog->SetDirectionalInscatteringExponent(14.f);
    fog->SetStartDistance(400.f);
    fog->SetVolumetricFog(true);
    fog->SetVolumetricFogScatteringDistribution(0.35f);
    fog->SetVolumetricFogExtinctionScale(1.1f);
    fog->SetVolumetricFogAlbedo(FColor(255, 238, 230));
    fog->SetVolumetricFogDistance(7000.f);

    auto &pp = Camera->PostProcessSettings;
    pp.bOverride_BloomIntensity = true;
    pp.BloomIntensity = 0.6f;
    pp.bOverride_BloomThreshold = true;
    pp.BloomThreshold = 1.0f;
    pp.bOverride_VignetteIntensity = true;
    pp.VignetteIntensity = 0.15f;
    pp.bOverride_AmbientOcclusionIntensity = true;
    pp.AmbientOcclusionIntensity = 0.8f;
    pp.bOverride_AmbientOcclusionRadius = true;
    pp.AmbientOcclusionRadius = 80.f;
    pp.bOverride_WhiteTemp = true;
    pp.WhiteTemp = 7100.f;
    // 参考图整体偏玫瑰金而不是柠檬黄：全局增益压一点绿，饱和度收回到接近原色。
    pp.bOverride_ColorGain = true;
    pp.ColorGain = FVector4(1.01f, 0.96f, 1.f, 1.f);
    pp.bOverride_ColorSaturation = true;
    pp.ColorSaturation = FVector4(0.96f, 0.96f, 0.96f, 1.f);
    pp.bOverride_ColorContrast = true;
    pp.ColorContrast = FVector4(1.05f, 1.05f, 1.05f, 1.f);
    pp.bOverride_ColorGainShadows = true;
    pp.ColorGainShadows = FVector4(1.f, 0.94f, 1.08f, 1.f);
    pp.bOverride_ColorGainHighlights = true;
    pp.ColorGainHighlights = FVector4(1.04f, 1.f, 0.95f, 1.f);
}

// 外景用斜阳与薄雾；阁楼把主光换成从左窗斜射进来的角度，让窗棂的影子落在地板中央。
void APaperStage::DressAtmosphere()
{
    const bool island = Scene >= 1;
    auto *sun = Cast<UDirectionalLightComponent>(Sun->GetLightComponent());
    auto *fill = Cast<UDirectionalLightComponent>(Fill->GetLightComponent());
    auto *sky = Sky->GetLightComponent();
    auto *fog = Haze->GetComponent();
    sun->SetLightColor(FColor(255,198,150));
    if (Scene == 0)
    {
        Sun->SetActorRotation({-30.f, 150.f, 0.f});
        sun->SetIntensity(3.4f);
        // 阁楼是封闭房间：不投影的冷紫补光和天光会直接照在灰泥墙上，把参考图的暖桃色冲成灰白。
        fill->SetIntensity(0.10f);
        sky->SetIntensity(0.28f);
        fog->SetFogDensity(0.012f);
    }
    else
    {
        Sun->SetActorRotation({-18.7f, 123.7f, 0.f});
        sun->SetIntensity(3.3f);
        fill->SetIntensity(island ? 0.45f : 0.3f);
        sky->SetIntensity(island ? 2.3f : 0.6f);
        fog->SetFogDensity(island ? 0.026f : 0.012f);
    }
    if (island)
        sky->RecaptureSky();
}
