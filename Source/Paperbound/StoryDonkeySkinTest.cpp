#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDonkeySkinTest,"Paperbound.Story.DonkeyHooves",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FDonkeySkinTest::RunTest(const FString&)
{
    auto* world=AutomationCommon::GetAnyGameWorld();
    auto* mesh=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Mill/Animals/OldDonkey/SK_OldDonkey.SK_OldDonkey"));
    if (!world || !TestNotNull(TEXT("老驴的游戏网格"),mesh)) return false;
    auto* data=mesh->GetResourceForRendering();
    if(!data || data->LODRenderData.IsEmpty()) return false;
    const auto& lod=data->LODRenderData[0];
    auto* weights=lod.GetSkinWeightVertexBuffer();
    const auto& positions=lod.StaticVertexBuffers.PositionVertexBuffer;
    if (!weights || !positions.GetVertexData() || !TestTrue(TEXT("蒙皮权重可供逐顶点核对"),positions.GetNumVertices()>1000)) return false;

    TArray<int32> soles[4];
    float floor[]={FLT_MAX,FLT_MAX,FLT_MAX,FLT_MAX};
    auto part=[](FVector3f p) {return (p.X> -12.f?0:2)+(p.Y>0.f?0:1);};
    for(uint32 i=0;i<positions.GetNumVertices();++i)
    {
        const FVector3f at=positions.VertexPosition(i);
        const int leg=part(at);floor[leg]=FMath::Min(floor[leg],at.Z);
    }
    for(uint32 i=0;i<positions.GetNumVertices();++i)
    {
        const FVector3f at=positions.VertexPosition(i);
        const int leg=part(at);
        if(at.Z<floor[leg]+3.f) soles[leg].Add(i);
    }
    for(const auto& sole:soles) if(!TestTrue(TEXT("四蹄分别取得真实网格顶点"),sole.Num()>6))return false;
    auto* skin=NewObject<USkeletalMeshComponent>(world);
    skin->SetSkeletalMesh(mesh);skin->RegisterComponentWithWorld(world);
    skin->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    for(const FString action:{FString(TEXT("Walk")),FString(TEXT("Brace"))})
    {
        const FString name=action+TEXT("_OldDonkey");
        auto* clip=LoadObject<UAnimSequence>(nullptr,*(TEXT("/Game/Mill/Animals/OldDonkey/")+name+TEXT(".")+name));
        if (!TestNotNull(name,clip))continue;
        skin->PlayAnimation(clip,false);
        double worstLengthError=0.,lowest=MAX_dbl,highest[4]={},lastZ[4]={},lowestPerHoof[4]={1000.,1000.,1000.,1000.};
        for (int frame=0;frame<=48;++frame)
        {
            auto* player=skin->GetSingleNodeInstance();
            player->SetPosition(clip->GetPlayLength()*frame/48.f,false);
            skin->TickAnimation(0.f,false);skin->RefreshBoneTransforms();
            TArray<FMatrix44f> matrices;skin->CacheRefToLocalMatrices(matrices);
            TArray<FVector3f> posed;skin->ComputeSkinnedPositions(skin,posed,matrices,lod,*weights);
            if(!TestTrue(TEXT("采样的是完整蒙皮"),posed.Num()==(int)positions.GetNumVertices()))break;
            for(int leg=0;leg<4;++leg)
            {
                const int32 anchor=soles[leg][0];
                double z=MAX_dbl;
                for(int32 i:soles[leg])
                {
                    z=FMath::Min(z,double(posed[i].Z));
                    const double before=(positions.VertexPosition(anchor)-positions.VertexPosition(i)).Size();
                    const double now=(posed[anchor]-posed[i]).Size();
                    worstLengthError=FMath::Max(worstLengthError,FMath::Abs(now-before));
                }
                highest[leg]=FMath::Max(highest[leg],z);lowest=FMath::Min(lowest,z);
                lowestPerHoof[leg]=FMath::Min(lowestPerHoof[leg],z);lastZ[leg]=z;
            }
        }
        AddInfo(FString::Printf(TEXT("%s sole span error %.3f cm, minimum %.2f cm, last %.2f / %.2f / %.2f / %.2f cm; maximum %.2f / %.2f / %.2f / %.2f cm"),
            *name,worstLengthError,lowest,lastZ[0],lastZ[1],lastZ[2],lastZ[3],highest[0],highest[1],highest[2],highest[3]));
        TestTrue(TEXT("蹄底轮廓在全片保持刚性"),worstLengthError<.6);
        TestTrue(TEXT("蹄底不会穿入地面"),lowest>-.65);
        for(int leg=0;leg<4;++leg)
        {
            if(action==TEXT("Walk")) TestTrue(TEXT("各蹄均有落地和收蹄"),lowestPerHoof[leg]<.7 && highest[leg]>2.);
            else TestTrue(TEXT("搭窗终点前蹄上沿后蹄着地"),FMath::Abs(lastZ[leg]-(leg<2?40.:0.))<1.);
        }
    }
    skin->DestroyComponent();
    return true;
}
#endif

