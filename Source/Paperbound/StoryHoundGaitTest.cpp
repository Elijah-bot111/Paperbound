#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Algo/Sort.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHoundGaitReview,"Paperbound.Story.HoundGait",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FHoundGaitReview::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();
    const FString path=TEXT("/Game/Mill/Animals/LaneHound/");
    auto* mesh=LoadObject<USkeletalMesh>(nullptr,*(path+TEXT("SK_LaneHound.SK_LaneHound")));
    auto* clip=LoadObject<UAnimSequence>(nullptr,*(path+TEXT("Walk_LaneHound.Walk_LaneHound")));
    if(!world || !TestNotNull(TEXT("实装猎犬游戏模型"),mesh) || !TestNotNull(TEXT("实装猎犬步态"),clip))return false;
    const auto* render=mesh->GetResourceForRendering();
    if(!render || render->LODRenderData.IsEmpty()) return false;
    const auto& lod=render->LODRenderData[0];
    auto* weights=lod.GetSkinWeightVertexBuffer();
    const auto& positions=lod.StaticVertexBuffers.PositionVertexBuffer;
    if(!weights || !positions.GetVertexData())return false;
    TArray<int> paw[4];
    for(uint32 i=0;i<positions.GetNumVertices();++i)
    {
        const FVector3f p=positions.VertexPosition(i);
        if(p.Z<1.8f) paw[(p.X>0.f?0:2)+(p.Y>0.f?0:1)].Add(i);
    }
    for(const auto& pad:paw) if(!TestTrue(TEXT("足爪真实顶点"),pad.Num()>8))return false;
    auto* skin=NewObject<USkeletalMeshComponent>(world);
    skin->SetSkeletalMesh(mesh);skin->RegisterComponentWithWorld(world);
    skin->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    skin->PlayAnimation(clip,false);
    double lowest[4]={100.,100.,100.,100.},highest[4]={},worstStand=0.,worstStretch=0.;
    for(int frame=0;frame<=48;++frame)
    {
        skin->GetSingleNodeInstance()->SetPosition(clip->GetPlayLength()*frame/48.f,false);
        skin->TickAnimation(0.f,false);skin->RefreshBoneTransforms();
        TArray<FMatrix44f> matrices;skin->CacheRefToLocalMatrices(matrices);
        TArray<FVector3f> posed;skin->ComputeSkinnedPositions(skin,posed,matrices,lod,*weights);
        double contact[4];
        for(int leg=0;leg<4;++leg)
        {
            const auto& pad=paw[leg];double z=MAX_dbl;
            const int a=pad[0];
            for(int v:pad)
            {
                z=FMath::Min(z,double(posed[v].Z));
                const double before=(positions.VertexPosition(a)-positions.VertexPosition(v)).Size();
                worstStretch=FMath::Max(worstStretch,FMath::Abs(double((posed[a]-posed[v]).Size())-before));
            }
            lowest[leg]=FMath::Min(lowest[leg],z);highest[leg]=FMath::Max(highest[leg],z);
            contact[leg]=FMath::Abs(z);
        }
        // 慢步是四拍，任一采样帧应有至少两爪贴近地面。
        Algo::Sort(contact);
        worstStand=FMath::Max(worstStand,contact[1]);
    }
    skin->DestroyComponent();
    AddInfo(FString::Printf(TEXT("Hound gait: second supporting paw %.2f cm, largest paw shape deviation %.2f cm"),worstStand,worstStretch));
    for(int leg=0;leg<4;++leg)
    {
        AddInfo(FString::Printf(TEXT("Paw %d lowest %.2f cm, highest %.2f cm"),leg,lowest[leg],highest[leg]));
        TestTrue(TEXT("每爪都有承重与抬起，且不陷入地面"),lowest[leg]>-.7 && lowest[leg]<.75 && highest[leg]>1.65);
    }
    TestTrue(TEXT("走路时至少两爪着地"),worstStand<1.3);
    TestTrue(TEXT("趾掌不拉长"),worstStretch<.45);
    return true;
}
#endif
