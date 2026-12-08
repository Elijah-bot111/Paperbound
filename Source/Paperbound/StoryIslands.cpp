#include "PaperStage.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

// 章节切换时独立回收本岛与天空。阁楼是书的出发点，岛屿之间通过目录翻页。
void APaperStage::BuildIsland()
{
    auto install=[&](const TCHAR* meshName, const TCHAR* surface=nullptr, bool block=false)
    {
        auto* mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Mill/Tripo/%s.%s"),meshName,meshName));
        if(!ensure(mesh)) return;
        auto* part=NewObject<UStaticMeshComponent>(this);AddInstanceComponent(part);
        part->SetupAttachment(GetRootComponent());part->SetStaticMesh(mesh);
        if(surface) part->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,surface));
        part->SetCollisionEnabled(block ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
        part->SetCollisionResponseToAllChannels(ECR_Ignore);
        if(block) part->SetCollisionResponseToChannel(ECC_Camera,ECR_Block);
        if(surface) part->SetCastShadow(false);
        part->RegisterComponent();Scenery.Add(part);
    };
    if(Scene!=1) return;
    install(TEXT("SM_IsleSkyBowl"),TEXT("/Game/Mill/Tripo/M_IsleDay.M_IsleDay"));
    PlantLeaves();
}
