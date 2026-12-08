#include "PaperStage.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

// 阁楼的墙梁、窗帘与窗外树林均有独立的体积；绕到书桌后面仍可看到另一侧。
void APaperStage::BuildAtticRoom()
{
    auto model=[&](const TCHAR* folder,const TCHAR* name,bool castsShadow,FVector origin=FVector::ZeroVector,
                   float scale=1.f,float yaw=0.f)
    {
        const FString path=FString::Printf(TEXT("/Game/Mill/%s/%s.%s"),folder,name,name);
        auto* mesh=LoadObject<UStaticMesh>(nullptr,*path);
        if(!ensureMsgf(mesh,TEXT("Missing attic model %s"),name))return;
        auto* part=NewObject<UStaticMeshComponent>(this);
        AddInstanceComponent(part);
        part->SetupAttachment(GetRootComponent());
        part->SetStaticMesh(mesh);
        part->SetMobility(EComponentMobility::Movable);
        part->SetRelativeLocationAndRotation(origin,FRotator(0,yaw,0));
        part->SetRelativeScale3D(FVector(scale));
        part->SetCastShadow(castsShadow);
        part->SetCollisionEnabled(castsShadow ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
        part->SetCollisionResponseToAllChannels(ECR_Ignore);
        if(castsShadow)part->SetCollisionResponseToChannel(ECC_Camera,ECR_Block);
        part->RegisterComponent();
        Scenery.Add(part);
    };
    // 房间用真建模的墙梁窗（SM_GrandmotherAttic）。原先的 Rooms/AtticRoom 是把概念画投影到 144×84 网格上的"贴画"，
    // 书架、拱窗和灰泥墙全是画出来的；换成真几何后墙上不再有假书架。
    model(TEXT("Attic"),TEXT("SM_GrandmotherAttic"),true);
    model(TEXT("Attic"),TEXT("SM_AtticNeedlework"),true);
    model(TEXT("Attic"),TEXT("SM_WindowHills"),false);
    // 窗外近树沿真实草坡种植。较远处的彩绘丘陵从枝叶的间隙露出。
    struct FOrchardTree {float X,Y,Size,Yaw;};
    static constexpr FOrchardTree orchard[]={{400,-813,3.15f,26},{-80,-749,2.58f,98},
        {855,-1161,2.70f,174},{-351,815,2.9f,128},{405,885,2.7f,37},{812,1025,2.9f,225}};
    for(const auto& tree:orchard)
    {
        const FVector at(tree.X,tree.Y,-134.f+(FMath::Abs(tree.Y)-455.f)*.22f);
        model(TEXT("Tripo"),TEXT("SM_FieldOakFar"),false,at,tree.Size,tree.Yaw);
        model(TEXT("Tripo"),TEXT("SM_FieldLeafMiddle"),false,at,tree.Size,tree.Yaw);
    }
    // 斜阳从窗框外射入，窗棂在地板上投下真实的影子。室内反光保留背光面的木纹。
    auto place=[&](UPointLightComponent* light,FVector at,FColor tint,float power,float radius,bool shadow)
    {
        AddInstanceComponent(light);
        light->SetupAttachment(GetRootComponent());
        light->SetMobility(EComponentMobility::Movable);
        light->SetRelativeLocation(at);
        light->bUseInverseSquaredFalloff=false;
        light->SetAttenuationRadius(radius);
        light->SetIntensity(power);
        light->SetLightColor(FLinearColor(tint));
        light->SetCastShadows(shadow);
        light->RegisterComponent();
        Scenery.Add(light);
    };
    auto* sun=NewObject<USpotLightComponent>(this);
    const FVector windowSun(17,-724,386);
    place(sun,windowSun,FColor(255,208,155),5.1f,1450.f,true);
    sun->SetRelativeRotation((FVector(210,-110,47)-windowSun).Rotation());
    sun->SetInnerConeAngle(21);sun->SetOuterConeAngle(38);sun->SetSourceRadius(12);
    place(NewObject<UPointLightComponent>(this),{66,-160,220},FColor(255,200,152),1.80f,1100.f,false);
    place(NewObject<UPointLightComponent>(this),{-310,180,204},FColor(248,198,154),1.55f,1050.f,false);
}
