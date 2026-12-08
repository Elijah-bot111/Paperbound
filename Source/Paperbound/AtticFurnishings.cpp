#include "PaperStage.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
// 书案面高 56 厘米。书占据靠近孩子的一边，羽毛笔与书摞在两侧。
const FVector Desk(95.,4.,0.);
const FVector Spine(76.,4.,59.45);
const FVector LampFoot(147.,225.,0.);
}

// 家具和书均来自已导入的完整网格。行走用家具占地，镜头则查询木框、桌脚实际形状。
void APaperStage::PlaceAtticFurniture()
{
    auto place=[this](const TCHAR* folder,const TCHAR* name,FVector at,bool solid,FName tag=NAME_None)
    {
        const FString path=FString::Printf(TEXT("/Game/Mill/%s/%s.%s"),folder,name,name);
        auto* mesh=LoadObject<UStaticMesh>(nullptr,*path);
        if(!ensureMsgf(mesh,TEXT("阁楼缺少资产 %s"),*path))return static_cast<UStaticMeshComponent*>(nullptr);
        auto* part=NewObject<UStaticMeshComponent>(this);
        AddInstanceComponent(part);
        part->SetupAttachment(GetRootComponent());
        part->SetStaticMesh(mesh);
        part->SetMobility(EComponentMobility::Movable);
        part->SetRelativeLocation(at);
        part->SetCollisionEnabled(solid?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
        part->SetCollisionResponseToAllChannels(ECR_Ignore);
        if(solid)part->SetCollisionResponseToChannel(ECC_Camera,ECR_Block);
        if(!tag.IsNone())part->ComponentTags.Add(tag);
        part->RegisterComponent();Scenery.Add(part);
        return part;
    };
    auto furnishing=[&](const TCHAR* name,FVector at,FVector2D half,double clearance=19.)
    {
        if(place(TEXT("Attic"),name,at,true))
            Walk.Walls.Add({FVector2D(at),half,clearance});
    };
    // 矮柜正对书桌，两侧书柜之间保持露出灰泥墙的间距。
    furnishing(TEXT("SM_BookcaseLeft"),{351,-168,0},{26,61});
    furnishing(TEXT("SM_Bindery"),{352,0,0},{27,79});
    furnishing(TEXT("SM_BookcaseRight"),{351,172,0},{26,66});
    // 高书架外侧靠墙立着藤篮卷轴，占掉圆窗一角的空处。
    furnishing(TEXT("SM_ScrollBasket"),{351,262,0},{14,18});
    furnishing(TEXT("SM_WritingDesk"),Desk,{30,58},13.);
    if(auto* console=place(TEXT("Attic"),TEXT("SM_WindowConsole"),{182,-384,0},true))
    {
        console->SetRelativeRotation({0,90,0});
        Walk.Walls.Add({{182,-384},{36,17},19.});
    }
    furnishing(TEXT("SM_ReadingLamp"),LampFoot,{12,12});
    place(TEXT("Attic"),TEXT("SM_VolumeR"),{Spine.X,Spine.Y,56.},false);
    FoldingCover=place(TEXT("Attic"),TEXT("SM_VolumeL"),{Spine.X,Spine.Y,56.},false,TEXT("FoldingCover"));
    TurningLeaf=place(TEXT("Attic"),TEXT("SM_LooseLeaf"),Spine,false,TEXT("TurningLeaf"));
    PoseStoryPage(0.);

    // 窗边留出一轮巡视的通路，题记收藏放在真实的台面上。灯座自带有厚度的灯罩。
    Marks[0]={182,-382,61};Stops[0]={182,-346};
    Marks[1]={76,4,73};Stops[1]={50,4};
    Marks[2]=LampFoot+FVector(0,0,82);Stops[2]={105,225};
    auto* lamp=NewObject<UPointLightComponent>(this);
    AddInstanceComponent(lamp);lamp->SetupAttachment(GetRootComponent());
    lamp->SetMobility(EComponentMobility::Movable);
    lamp->SetRelativeLocation(LampFoot+FVector(0,0,78));
    lamp->bUseInverseSquaredFalloff=false;
    lamp->SetIntensity(.64f);lamp->SetAttenuationRadius(155.f);
    lamp->SetLightColor(FLinearColor(FColor(255,195,121)));
    lamp->SetCastShadows(false);lamp->RegisterComponent();Scenery.Add(lamp);
}

FVector APaperStage::StoryPageContact() const
{
    // 右手从书脊右侧捻住这一小段纸，左手仍压住对页。
    return GetActorTransform().TransformPosition(Spine+FVector(-5.5,6.5,2.1));
}

void APaperStage::PoseStoryPage(double elapsed,bool foldCover)
{
    if(Scene!=0 || !IsValid(TurningLeaf))return;
    // 伸手约半秒后抬起单页，越过书脊再落下。落纸时压平拱度，让纸面贴回页芯。
    const double turn=FMath::SmoothStep(.49,1.35,elapsed);
    if (IsValid(FoldingCover))
    {
        // 封皮和左半页芯绕书脊上沿一起合下，右半本平放在桌面。
        const FRotator rotation(0.,0.,foldCover ? 179.5*(1.-turn) : 0.);
        const FVector hinge(Spine.X,Spine.Y,59.15);
        FoldingCover->SetRelativeLocationAndRotation(hinge+rotation.RotateVector(FVector(0.,0.,-3.15)),rotation);
    }
    TurningLeaf->SetVisibility(!foldCover || turn>.001);
    const double curl=1.-.91*FMath::SmoothStep(.65,1.,turn);
    TurningLeaf->SetRelativeScale3D(FVector(1.,1.,curl));
    TurningLeaf->SetRelativeRotation(FRotator(0.,0.,-179.5*turn));
}

