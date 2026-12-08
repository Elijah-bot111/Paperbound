#if WITH_DEV_AUTOMATION_TESTS
#include "PaperboundBoard.h"
#include "PaperboundMode.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace
{
// 整段测试共享临时存档，最后一个延迟命令完成后恢复原配置文件。
struct FPerformanceSaveScope
{
    FString Previous=GGameUserSettingsIni;
    FString File;
    FPerformanceSaveScope()
    {
        File=FConfigCacheIni::NormalizeConfigIniPath(FPaths::ConvertRelativePathToFull(
            FPaths::CreateTempFilename(*FPaths::ProjectSavedDir(),TEXT("PerformanceReview"),TEXT(".ini"))));
        FConfigFile empty;
        GConfig->SetFile(File,&empty);
        GGameUserSettingsIni=File;
    }
    ~FPerformanceSaveScope()
    {
        GGameUserSettingsIni=Previous;
        GConfig->UnloadFile(File);
        IFileManager::Get().Delete(*File);
    }
};

struct FActionReview
{
    const TCHAR* Name;
    int Scene;
    EStoryGesture Gesture;
    FName Moving,Support;
    double Times[3];
};
const FActionReview Actions[]={
    {TEXT("TurnPage"),0,EStoryGesture::TurnPage,TEXT("SM_LooseLeaf"),TEXT("SM_VolumeR"),{.26,.86,1.43}},
    {TEXT("PlayTune"),1,EStoryGesture::PlayTune,TEXT("SM_MusicMallet"),TEXT("SM_Soundboard"),{.27,.77,1.65}},
    {TEXT("OpenGate"),1,EStoryGesture::OpenGate,NAME_None,NAME_None,{.30,.72,1.51}},
    // 鞋匠铺与星空两页已从流程删除，恢复时把下面两行加回来：
    // {TEXT("FitShoe"),2,EStoryGesture::FitShoe,TEXT("SM_StitchAwl"),TEXT("SM_ShoeClamp"),{.29,1.18,1.66}},
    // {TEXT("TendLamp"),3,EStoryGesture::TendLamp,TEXT("SM_StarLantern"),TEXT("SM_LanternStand"),{.28,1.24,1.69}}
};
const TCHAR* const Phases[]={TEXT("Wide"),TEXT("Contact"),TEXT("Release")};

UStaticMeshComponent* PartWithMesh(APaperStage* stage,FName name)
{
    for(UActorComponent* component:stage->GetComponents())
        if(auto* piece=Cast<UStaticMeshComponent>(component);piece && piece->IsRegistered() &&
            piece->IsVisible() && piece->GetStaticMesh() && piece->GetStaticMesh()->GetFName()==name)
            return piece;
    return nullptr;
}

UStaticMeshComponent* VisibleActorPiece(UWorld* world,FName tag)
{
    for(TActorIterator<AActor> it(world);it;++it)
    {
        if(it->IsHidden() || !it->ActorHasTag(tag))continue;
        for(UActorComponent* component:it->GetComponents())
            if(auto* part=Cast<UStaticMeshComponent>(component);part && part->IsVisible() && part->GetStaticMesh())
                return part;
    }
    return nullptr;
}

// 一处材质丢失也会使导入物品变成棋盘格，回归要核对实际挂载的组件。
bool CheckFinish(UStaticMeshComponent* part)
{
    if(!part || !part->GetStaticMesh() || part->GetNumMaterials()==0)return false;
    for(int slot=0;slot<part->GetNumMaterials();++slot)
    {
        const auto* material=part->GetMaterial(slot);
        if(!material || material->GetPathName().StartsWith(TEXT("/Engine/EngineMaterials/DefaultMaterial")))return false;
    }
    return true;
}

struct FFrameEvidence
{
    int Next=0;
    double Deadline=0;
    bool Playing=false;
    FTransform FirstProp;
    double FirstDistance=0;
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FStoryPerformancesInGame,"Paperbound.Story.PerformancesInGame",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)

bool FStoryPerformancesInGame::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();
    auto* mode=world ? Cast<APaperboundMode>(world->GetAuthGameMode()) : nullptr;
    if(!mode || !mode->Presentation())return false;
    auto board=StaticCastSharedPtr<SPaperboundBoard>(mode->Presentation());
    auto* stage=board->Stage.Get();
    auto* pc=world->GetFirstPlayerController();
    auto* camera=stage ? stage->FindComponentByClass<UCameraComponent>() : nullptr;
    if(!pc || !pc->PlayerCameraManager || !camera || !stage->HeroSkin())return false;

    using Layer=SPaperboundBoard::Layer;
    auto save=MakeShared<FPerformanceSaveScope>();
    const auto previousState=board->State;
    const auto previousLayer=board->Screen;
    const bool previousSound=board->Sound,previousSaved=board->HasSave;
    const FString folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Saved/Review/Performances"));
    IFileManager::Get().MakeDirectory(*folder,true);
    auto files=MakeShared<TArray<FString>>();
    auto record=MakeShared<TArray<FString>>();
    record->Add(TEXT("frame\tscene\tstage\telapsed\tprop\tmaterial\tprop_pose\tcamera\tleft_hand\tright_hand\tleft_screen\tright_screen\tprop_screen\tcamera_distance\thud_elements"));
    const FDateTime started=FDateTime::UtcNow()-FTimespan::FromSeconds(1);
    auto capture=[folder,files](const FString& name,bool includeUI)
    {
        const FString file=folder/(name+TEXT(".png"));
        files->Add(file);
        FScreenshotRequest::RequestScreenshot(file,includeUI,false);
    };
    board->Sound=false;
    board->State={};
    board->Open(0);
    stage->SetActorTickEnabled(false);
    auto inspectRoom=[this,stage]()
    {
        for(FName name:{FName("SM_GrandmotherAttic"),FName("SM_AtticNeedlework"),FName("SM_WindowHills"),
            FName("SM_BookcaseLeft"),FName("SM_BookcaseRight"),FName("SM_Bindery"),FName("SM_WritingDesk"),
            FName("SM_VolumeL"),FName("SM_VolumeR"),FName("SM_WindowConsole"),FName("SM_ReadingLamp")})
        {
            auto* mesh=PartWithMesh(stage,name);
            TestTrue(name.ToString()+TEXT(" 实物已注册并有完整材质"),CheckFinish(mesh));
        }
        const FVector2D start=stage->Walk.Pos;
        for(int spot=0;spot<3;++spot)
        {
            TestTrue(FString::Printf(TEXT("阁楼互动点 %d 前有实路可走"),spot),stage->Walk.Route(stage->Approach(spot)));
            stage->Walk.Stop();stage->Walk.Pos=start;
        }
        for(FName name:{FName("SM_WritingDesk"),FName("SM_Bindery"),FName("SM_WindowConsole"),FName("SM_ReadingLamp")})
            if(const auto* piece=PartWithMesh(stage,name))
            {
                TestFalse(name.ToString()+TEXT(" 占地不能走穿"),stage->Walk.Clear(FVector2D(piece->GetRelativeLocation())));
                TestTrue(name.ToString()+TEXT(" 镜头查询使用实体几何"),piece->GetCollisionResponseToChannel(ECC_Camera)==ECR_Block);
            }
        return true;
    };
    AddCommand(new FFunctionLatentCommand(inspectRoom));

    struct FRoomAngle {const TCHAR* Name;FVector Eye,Look;float Lens;};
    const FRoomAngle roomAngles[]={
        {TEXT("AtticDoorway"),{-515,107,134},{125,-42,111},68},
        {TEXT("AtticBookcases"),{-86,-245,121},{284,85,115},63},
        {TEXT("AtticWindow"),{-158,87,131},{188,-358,125},67},
        {TEXT("AtticReverse"),{290,-105,148},{-440,48,130},71}
    };
    for(const auto angle:roomAngles)
    {
        AddCommand(new FFunctionLatentCommand([=](){
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            const FVector eye=stage->GetActorTransform().TransformPosition(angle.Eye);
            const FVector look=stage->GetActorTransform().TransformPosition(angle.Look);
            camera->SetWorldLocationAndRotation(eye,(look-eye).Rotation());
            camera->SetFieldOfView(angle.Lens);
            pc->PlayerCameraManager->UpdateCamera(0);
            return true;
        }));
        // 换机位后给曝光、阴影和流送纹理留出稳定时间。
        AddCommand(new FWaitLatentCommand(.65f));
        AddCommand(new FFunctionLatentCommand([=](){capture(angle.Name,false);return true;}));
    }

    for(const auto action:Actions)
    {
        const auto take=MakeShared<FFrameEvidence>();
        AddCommand(new FFunctionLatentCommand([=](){
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            stage->SetActorTickEnabled(true);
            board->State={};
            if(action.Scene)
            {
                const int page=action.Scene-1;
                board->State.stage[page]=action.Gesture==EStoryGesture::OpenGate?2:1;
                board->State.branch[page]=1;
                board->State.visited[page]=7;
            }
            board->Open(action.Scene);
            if(action.Scene)stage->Reflect(board->State.Stage(),0);
            stage->Walk.Stop();
            stage->Walk.Pos=stage->Approach(action.Gesture==EStoryGesture::OpenGate?6:1);
            stage->Aim(.25);
            stage->Tick(0);
            take->Deadline=FPlatformTime::Seconds()+35.;
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.6f));
        AddCommand(new FFunctionLatentCommand([=,this](){
            if(action.Gesture==EStoryGesture::OpenGate && !stage->CanPushGardenGate() &&
                FPlatformTime::Seconds()<take->Deadline)return false;
            if(action.Gesture==EStoryGesture::OpenGate)board->Use(6);
            else
            {
                board->Use(1);
                if(action.Scene)
                {
                    if(!TestTrue(FString(action.Name)+TEXT(" 现场工作点进入小游戏"),board->Screen==Layer::Puzzle))return true;
                    for(int beat=0;beat<PagePuzzle::Length(action.Scene);++beat)
                        board->Pick(PagePuzzle::Expected(action.Scene,beat));
                }
            }
            take->Playing=TestTrue(FString(action.Name)+TEXT(" 从正常游戏交互进入演出"),board->Screen==Layer::Performance);
            take->Deadline=FPlatformTime::Seconds()+15.;
            return true;
        }));
        // 观察界面和骨骼自己的时钟；每个阈值只截一次，逐帧等到自然衔接下一个界面。
        AddCommand(new FFunctionLatentCommand([=,this](){
            if(!take->Playing)return true;
            const FString name(action.Name);
            if(FPlatformTime::Seconds()>take->Deadline)
            {
                AddError(name+TEXT(" 演出未在时限内完成"));
                if(board->Screen==Layer::Performance)board->FinishPerformance();
                return true;
            }
            if(board->Screen!=Layer::Performance)
            {
                TestEqual(name+TEXT(" 完整表演采集三个关键帧"),take->Next,3);
                const Layer next=action.Gesture==EStoryGesture::OpenGate?Layer::Walk:
                    action.Gesture==EStoryGesture::TurnPage?Layer::Journal:Layer::Walk;
                TestTrue(name+TEXT(" 自然收束至对应游戏界面"),board->Screen==next);
                return true;
            }
            const double t=board->PerformanceElapsed;
            const int phase=take->Next;
            if(phase>=3 || t<action.Times[phase] || FScreenshotRequest::IsScreenshotRequested())return false;
            const FString frame=name+TEXT("_")+Phases[phase];
            const bool gate=action.Gesture==EStoryGesture::OpenGate;
            auto* prop=gate?VisibleActorPiece(world,TEXT("GateLeaf")):PartWithMesh(stage,action.Moving);
            auto* support=gate?VisibleActorPiece(world,TEXT("GardenLatchHandle")):PartWithMesh(stage,action.Support);
            TestTrue(frame+TEXT(" 工作物与承托件都可见且有材质"),CheckFinish(prop) && CheckFinish(support));
            auto* skin=stage->HeroSkin();
            TestTrue(frame+TEXT(" 真实蒙皮和两只手腕骨骼正在演出"),skin->IsVisible() && stage->IsStoryGesturePlaying() &&
                skin->GetBoneIndex(TEXT("hand_L"))!=INDEX_NONE && skin->GetBoneIndex(TEXT("hand_R"))!=INDEX_NONE);
            const FVector left=stage->StoryGestureHand(true),right=stage->StoryGestureHand(false);
            if(action.Gesture==EStoryGesture::TurnPage && phase==1 && prop)
            {
                // 量腕骨至当前弯曲纸面的距离。径向取样，允许手腕与真实指尖之间的长度。
                const auto transform=prop->GetComponentTransform();
                const double x=FMath::Clamp(transform.InverseTransformPosition(right).X,-12.,12.);
                double nearest=1000.;
                for(int j=0;j<=32;++j)
                {
                    const double u=j/32.;
                    const FVector paper=transform.TransformPosition({x,16.2*u,.30+1.90*FMath::Sin(PI*u)});
                    nearest=FMath::Min(nearest,FVector::Dist(paper,right));
                }
                AddInfo(FString::Printf(TEXT("翻页接触帧：右腕至实物弯曲纸面 %.2f 厘米"),nearest));
                TestTrue(TEXT("阿禾右手触及真实纸页"),nearest<9.);
            }
            const FVector contact=gate?stage->GardenLatchContact():(prop?prop->Bounds.Origin:right);
            const FTransform pose=prop?prop->GetComponentTransform():FTransform::Identity;
            const double distance=FVector::Distance(camera->GetComponentLocation(),contact);
            if(phase==0){take->FirstProp=pose;take->FirstDistance=distance;}
            if(phase==1 && prop)
            {
                const double traveled=FVector::Dist(pose.GetLocation(),take->FirstProp.GetLocation());
                const double turned=FMath::RadiansToDegrees(pose.GetRotation().AngularDistance(take->FirstProp.GetRotation()));
                TestTrue(frame+TEXT(" 实物随角色动作发生位移或转动"),traveled>.15 || turned>.1);
            }
            if(phase==2 && action.Gesture==EStoryGesture::TurnPage)
                TestTrue(frame+TEXT(" 翻书镜头由远至近"),distance+24.<take->FirstDistance);
            if(phase==2 && gate)TestTrue(frame+TEXT(" 院门机位退开交代前路"),distance>take->FirstDistance+28.);
            int w=0,h=0;pc->GetViewportSize(w,h);
            pc->PlayerCameraManager->UpdateCamera(0);
            FVector2D projected[3]{};
            const FVector points[]={left,right,contact};
            bool visible=w>0 && h>0;
            for(int i=0;i<3;++i)
                visible &= pc->ProjectWorldLocationToScreen(points[i],projected[i]) &&
                    projected[i].X>w*.015 && projected[i].X<w*.985 && projected[i].Y>h*.015 && projected[i].Y<h*.985;
            if(phase==1)TestTrue(frame+TEXT(" 两只手与操作物同时进入画面"),visible);
            const auto geo=FGeometry::MakeRoot(FVector2f(FMath::Max(w,1),FMath::Max(h,1)),FSlateLayoutTransform());
            FSlateWindowElementList ink(FSlateApplication::Get().FindWidgetWindow(board.ToSharedRef()));
            BoardCanvas canvas{BoardGeometry(geo),ink,0};
            board->Draw(canvas,geo);
            const auto& text=ink.GetUncachedDrawElements().Get<(uint8)EElementType::ET_Text>();
            bool clear=canvas.Layer==text.Num();
            for(const auto& label:text)
            {
                const FVector2f origin(label.GetPosition());
                const FVector2f extent=FVector2f(label.GetLocalSize())*label.GetScale();
                for(const auto& p:projected)
                    if(p.X>=origin.X-4 && p.X<=origin.X+extent.X+4 && p.Y>=origin.Y-4 && p.Y<=origin.Y+extent.Y+4)
                        clear=false;
            }
            TestTrue(frame+TEXT(" 演出界面只绘制短提示且避开手与道具"),clear);
            const FString material=prop && prop->GetMaterial(0)?prop->GetMaterial(0)->GetName():TEXT("missing");
            record->Add(FString::Printf(TEXT("%s\t%d\t%d\t%.3f\t%s\t%s\t%s / %s\t%s\t%s\t%s\t%s\t%s\t%s\t%.1f\t%d"),
                *frame,action.Scene,board->State.Stage(),t,*GetNameSafe(prop?prop->GetStaticMesh():nullptr),*material,
                *pose.GetLocation().ToCompactString(),*pose.Rotator().ToCompactString(),*camera->GetComponentLocation().ToCompactString(),
                *left.ToCompactString(),*right.ToCompactString(),*projected[0].ToString(),*projected[1].ToString(),*projected[2].ToString(),distance,canvas.Layer));
            AddInfo(record->Last());
            capture(frame,true);
            ++take->Next;
            return false;
        }));
    }
    AddCommand(new FFunctionLatentCommand([=,this](){
        if(FScreenshotRequest::IsScreenshotRequested())return false;
        TestEqual(TEXT("四个阁楼镜位和九个演出镜位"),files->Num(),13);
        for(const auto& file:*files)
            TestTrue(FPaths::GetCleanFilename(file)+TEXT(" 本轮实机已写入"),IFileManager::Get().FileSize(*file)>15000 &&
                IFileManager::Get().GetTimeStamp(*file)>=started);
        TestTrue(TEXT("保留实测手位、机位、材质和 HUD 绘制记录"),FFileHelper::SaveStringArrayToFile(*record,*(folder/TEXT("Frames.tsv")),FFileHelper::EEncodingOptions::ForceUTF8));
        stage->SetActorTickEnabled(true);
        board->State=previousState;stage->Open(previousState.scene);board->Enter(previousLayer);
        board->Sound=previousSound;board->HasSave=previousSaved;
        (void)save;
        return true;
    }));
    return true;
}
#endif
