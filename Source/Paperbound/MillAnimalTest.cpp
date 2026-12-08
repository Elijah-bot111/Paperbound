#if WITH_DEV_AUTOMATION_TESTS
#include "PaperStage.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "Engine/Level.h"
#include "Engine/Texture.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInterface.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMillAnimalTest,"Paperbound.Mill.AnimalRoaming",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FMillAnimalTest::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();if(!world)return false;
    TActorIterator<APaperStage> it(world);if(!it)return false;APaperStage* stage=*it;
    stage->Open(1);stage->Walking=true;stage->Walk.Pos={-310,-40};stage->Axis={0,0};
    if(!TestEqual(TEXT("四只磨坊动物都有独立占地"),stage->Walk.Animals.Num(),4))return false;
    TInlineComponentArray<USkeletalMeshComponent*> activeSkins(stage);
    const auto atStart=stage->Walk.Animals;
    double farthest[4]={},travel[4]={},lateTravel[4]={};
    TSet<FIntPoint> visited[4];
    USceneComponent* rendered[4]={};
    const FName tags[]={TEXT("OldDonkey"),TEXT("LaneHound"),TEXT("LaneRooster"),TEXT("Cat")};
    // 舞台还包含三位海盗及阿禾。按动物根节点逐一核验真实网格、每个材质槽和实际采样的毛色贴图。
    const TCHAR* painted[] = {TEXT("T_OldDonkey"),TEXT("T_LaneHound"),TEXT("T_LaneRooster"),TEXT("T_BakedCat")};
    for(int i=0;i<4;++i)
    {
        const FString animal=tags[i].ToString();
        const FString materialPath=FString::Printf(TEXT("/Game/Mill/Tripo/M_%s.M_%s"),*animal,*animal);
        const FString texturePath=FString::Printf(TEXT("/Game/Mill/Tripo/%s.%s"),painted[i],painted[i]);
        int count=0;
        for(auto* skin:activeSkins)
        {
            if(!skin->GetAttachParent() || !skin->GetAttachParent()->ComponentHasTag(tags[i]))continue;
            ++count;
            rendered[i]=skin;
            auto* mesh=skin->GetSkeletalMeshAsset();
            TestTrue(animal+TEXT(" 装备对应骨骼网格"),mesh && mesh->GetName()==TEXT("SK_")+animal);
            TestTrue(animal+TEXT(" 具有可绘制的材质槽"),skin->GetNumMaterials()>0);
            for(int slot=0;slot<skin->GetNumMaterials();++slot)
            {
                auto* material=skin->GetMaterial(slot);
                if(!TestTrue(animal+TEXT(" 使用本角色的毛色或羽色材质"),material && material->GetPathName()==materialPath))continue;
                TArray<UTexture*> sampled;material->GetUsedTextures(sampled);
                TestTrue(animal+TEXT(" 实际采样与 UV 匹配的手绘贴图"),sampled.ContainsByPredicate([&](const UTexture* texture){
                    return texture && texture->GetPathName()==texturePath;
                }));
            }
        }
        TestEqual(animal+TEXT(" 在磨坊舞台上只有一份活动蒙皮"),count,1);
    }
    bool onLand=true,separated=true,visibleTravel=true;
    for(int frame=0;frame<3600;++frame)
    {
        const auto before=stage->Walk.Animals;
        stage->Tick(1.f/30);
        for(int i=0;i<4;++i)
        {
            const auto& a=stage->Walk.Animals[i];
            farthest[i]=FMath::Max(farthest[i],FVector2D::Distance(atStart[i].Center,a.Center));
            const double distance=FVector2D::Distance(before[i].Center,a.Center);
            travel[i]+=distance;
            if(frame>=2700)lateTravel[i]+=distance;
            visited[i].Add(FIntPoint(FMath::FloorToInt(a.Center.X/160.),FMath::FloorToInt(a.Center.Y/160.)));
            const FVector ground=stage->GetActorTransform().TransformPosition(FVector(a.Center,stage->Walk.FloorZ(a.Center)));
            visibleTravel &= rendered[i] && rendered[i]->GetComponentLocation().Equals(ground,.1);
            onLand &= stage->Walk.ClearScenery(a.Center+a.Facing*a.HalfLine) && stage->Walk.ClearScenery(a.Center-a.Facing*a.HalfLine);
            for(int j=0;j<i;++j)separated &= stage->Walk.Animals[j].DistanceTo(a.Center)>a.Radius;
        }
    }
    TestTrue(TEXT("剧情老驴始终留在木门旁"),travel[0]<.01);
    TestTrue(TEXT("可见的蒙皮模型跟随脚下实际世界坐标"),visibleTravel);
    for(int i=1;i<4;++i)
    {
        AddInfo(FString::Printf(TEXT("%s 累计 %.0f 厘米，离出生点最远 %.0f 厘米，末三十秒 %.0f 厘米，进入 %d 个区域"),
            *tags[i].ToString(),travel[i],farthest[i],lateTravel[i],visited[i].Num()));
        TestTrue(FString::Printf(TEXT("%s 自行穿过多片草场"),*tags[i].ToString()),
            farthest[i]>220. && travel[i]>620. && visited[i].Num()>=5);
        TestTrue(FString::Printf(TEXT("%s 抵达首片草场后仍继续漫步"),*tags[i].ToString()),lateTravel[i]>100.);
    }
    TestTrue(TEXT("采样位置未进入地形障碍"),onLand);TestTrue(TEXT("动物保持间隔"),separated);
    const auto destination=stage->Approach(0);const auto donkey=stage->Walk.Animals[0].Center;
    TestTrue(TEXT("可以到围栏旁与老驴交谈"),stage->Walk.Route(destination));
    for(int t=0;t<1200 && !stage->Walk.Path.IsEmpty();++t)stage->Tick(1.f/60);
    TestTrue(TEXT("老驴原地等待阿禾"),FVector2D::Distance(donkey,stage->Walk.Animals[0].Center)<.1);
    TestTrue(TEXT("到达后可以交谈"),stage->Nearest()==0 && FVector2D::Distance(stage->Walk.Pos,destination)<9.);
    stage->Walking=false;const auto paused=stage->Walk.Animals;
    for(int f=0;f<90;++f)stage->Tick(1.f/60);
    for(int i=0;i<4;++i)TestTrue(TEXT("打开界面后动物停步"),paused[i].Center.Equals(stage->Walk.Animals[i].Center));
    // 鞋匠铺与星空两页已删除，人物章节只剩阁楼。
    stage->Open(0);TestTrue(TEXT("人物章节没有残留动物占地"),stage->Walk.Animals.IsEmpty());
    stage->Open(1);stage->Walking=true;stage->Walk.Pos={-310,-40};stage->SetActorTickEnabled(false);
    const FString dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Review"));IFileManager::Get().MakeDirectory(*dir,true);
    auto* camera=stage->FindComponentByClass<UCameraComponent>();world->GetFirstPlayerController()->SetViewTarget(stage);
    // 在同一镜头内记录各自动物边走边停，不用重置目标去配合镜头。
    const double deadline=FPlatformTime::Seconds()+20.;
    AddCommand(new FFunctionLatentCommand([this,world,deadline](){
        for(TActorIterator<AActor> a(world);a;++a)
            if(a->ActorHasTag(TEXT("FlourMill")) && a->GetLevel()->bIsVisible && !a->IsHidden())return true;
        if(FPlatformTime::Seconds()<deadline)return false;
        AddError(TEXT("动物取景前磨坊岛未完成流入"));return true;
    }));
    AddCommand(new FWaitLatentCommand(.8f));
    auto fixedFocus=MakeShared<FVector>(FVector::ZeroVector);
    for(int frame=0;frame<192;++frame)
    {
        AddCommand(new FFunctionLatentCommand([stage,world,camera,dir,frame,fixedFocus](){
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            const int group=frame/48;
            TInlineComponentArray<USkeletalMeshComponent*> skins(stage);
            for(auto* skin:skins) if(skin!=stage->HeroSkin())skin->SetComponentTickEnabled(false);
            auto advance=[&](){
                stage->Tick(1.f/24);
                for(auto* skin:skins)if(skin!=stage->HeroSkin()){skin->TickAnimation(1.f/24,false);skin->RefreshBoneTransforms();}
            };
            if(frame%48==0)
            {
                // 取自然开始行走的时刻作为镜头起点，随后逐帧按照真实 24 帧步长采样。
                for(int warm=0;group!=0 && warm<240;++warm)
                {
                    const auto last=stage->Walk.Animals[group].Center;advance();
                    if(FVector2D::Distance(last,stage->Walk.Animals[group].Center)>.65)break;
                }
                const auto& start=stage->Walk.Animals[group];const double eyeHeight[]={60,27,24,16};
                const double lead[]={0,43,24,23};
                *fixedFocus=FVector(start.Center+start.Facing*lead[group],stage->Walk.FloorZ(start.Center)+eyeHeight[group]);
            }
            advance();
            const double distance[]={245,236,152,143};
            const FVector eye=*fixedFocus+FVector(-.65,-.75,.32)*distance[group];
            camera->SetWorldLocationAndRotation(eye,(*fixedFocus-eye).Rotation());camera->SetFieldOfView(54);
            world->GetFirstPlayerController()->PlayerCameraManager->UpdateCamera(1.f/24);
            FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("Roam%03d.png"),frame),false,false);return true;
        }));
    }
    AddCommand(new FFunctionLatentCommand([stage](){stage->SetActorTickEnabled(true);stage->Open(0);return true;}));
    return true;
}
#endif
