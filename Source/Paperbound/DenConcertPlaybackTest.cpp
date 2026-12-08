#if WITH_DEV_AUTOMATION_TESTS
#include "PaperStage.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Engine/SkyLight.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "SkeletalRenderPublic.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace
{
struct FConcertCapture
{
    int Frame = -45;
    bool Finished = false;
    bool SawReaction[3]{}, Crossed[3]{};
    bool RouteClear = true;
    bool Record = false;
    FString Folder;
    FDelegateHandle Tick;
};

// 在实际变形的靴底和动物背脊间取样，坐标统一到房屋局部空间。
TArray<FVector> ConcertVertices(USkeletalMeshComponent* Body)
{
    TArray<FFinalSkinVertex> Skin;
    Body->GetCPUSkinnedVertices(Skin, 0);
    TArray<FVector> Result;
    Result.Reserve(Skin.Num());
    for (const auto& Vertex : Skin)
        Result.Add(Den::ToLocal(Body->GetComponentTransform().TransformPosition(FVector(Vertex.Position))));
    return Result;
}

void CheckStack(FAutomationTestBase& Test, APaperStage* Stage)
{
    TInlineComponentArray<USkeletalMeshComponent*> Skins(Stage);
    TArray<FVector> Bodies[4];
    TArray<uint32> Triangles[4];
    FTransform Transforms[4];
    const TCHAR* Names[] = {TEXT("OldDonkey"), TEXT("LaneHound"), TEXT("Cat"), TEXT("LaneRooster")};
    for (auto* Skin : Skins)
    {
        if (!Skin->ComponentHasTag(TEXT("BremenMusician")) || !Skin->GetSkeletalMeshAsset()) continue;
        for(int Index=0;Index<4;++Index)
            if(Skin->GetSkeletalMeshAsset()->GetName().Contains(Names[Index]))
            {
                Bodies[Index]=ConcertVertices(Skin);
                Transforms[Index]=Skin->GetComponentTransform();
                const auto* Render=Skin->GetSkeletalMeshAsset()->GetResourceForRendering();
                if(Render && !Render->LODRenderData.IsEmpty())
                {
                    const auto& Indices=Render->LODRenderData[0].MultiSizeIndexContainer;
                    if (Indices.GetIndexBuffer() && Indices.GetIndexBuffer()->GetNeedsCPUAccess())
                        Indices.GetIndexBuffer(Triangles[Index]);
                }
            }
    }
    for(int Index=0;Index<4;++Index)
        if (!Test.TestTrue(FString::Printf(TEXT("%s production skin evaluated"),Names[Index]),!Bodies[Index].IsEmpty())) return;
    // 只在姿势校准时导出已变形的三角面，逐爪求解背坡与落点。
    if(FParse::Param(FCommandLine::Get(),TEXT("ConcertContactData")))
    {
        const FString Dir=FPaths::ProjectSavedDir()/TEXT("Review/ConcertSurfaces");
        IFileManager::Get().MakeDirectory(*Dir,true);
        for(int Index=0;Index<4;++Index)
        {
            const FString File=Dir/(FString(Names[Index])+TEXT(".bin"));
            TUniquePtr<FArchive> Data(IFileManager::Get().CreateFileWriter(*File));
            if(!Data)continue;
            int32 Points=Bodies[Index].Num(),Indices=Triangles[Index].Num();
            *Data<<Points<<Indices;
            for(const FVector& P:Bodies[Index])
            {
                FVector3f V(P);
                *Data<<V.X<<V.Y<<V.Z;
            }
            if(Indices)Data->Serialize(Triangles[Index].GetData(),Indices*sizeof(uint32));
        }
    }
    const double SillTop=Stage->Walk.FloorZ(Den::ToWorld(FVector2D(-224.,0.)))+40.-Den::AnchorZ;
    double Hoof=MAX_dbl;
    for (const FVector& P:Bodies[0])
        if(P.X>=-198. && P.X<=-132. && FMath::Abs(P.Y)<37.5) Hoof=FMath::Min(Hoof,P.Z);
    Test.AddInfo(FString::Printf(TEXT("Front hoof to sill %.2f cm"),Hoof-SillTop));
    Test.TestTrue(TEXT("Donkey forehoof touches the sill"),FMath::Abs(Hoof-SillTop)<5.);
    for(int Index=1;Index<4;++Index)
    {
        // 在每只动物自己的坐标里分左右前后爪，俯仰后仍能量到较高的前爪。
        TArray<FVector> Local;
        FBox BodyBox(ForceInit),PadBox(ForceInit);
        for(const auto& P:Bodies[Index])
        {
            const FVector V=Transforms[Index].InverseTransformPosition(Den::ToWorld(P));
            Local.Add(V);
            BodyBox+=V;
        }
        for(const FVector& V:Local)
            if(V.Z<BodyBox.Min.Z+6.)PadBox+=V;
        const FVector Middle=PadBox.GetCenter();
        auto Pad=[Index,Middle](FVector P){return (P.Y>Middle.Y?1:0)+(Index!=3 && P.X>Middle.X?2:0);};
        double Soles[4]={MAX_dbl,MAX_dbl,MAX_dbl,MAX_dbl};
        for(const FVector& P:Local) Soles[Pad(P)]=FMath::Min(Soles[Pad(P)],P.Z);
        TArray<double> ByPad[4];
        for(int N=0;N<Bodies[Index].Num();++N)
        {
            const int FootIndex=Pad(Local[N]);
            if(Local[N].Z>Soles[FootIndex]+1.3)continue;
            const FVector Foot=Bodies[Index][N];
            double Back=-MAX_dbl;
            const auto& Surface=Bodies[Index-1];
            const auto& Faces=Triangles[Index-1];
            for(int Tri=0;Tri+2<Faces.Num();Tri+=3)
            {
                const FVector A=Surface[Faces[Tri]], AB=Surface[Faces[Tri+1]]-A, AC=Surface[Faces[Tri+2]]-A, AP=Foot-A;
                const double Det=AB.X*AC.Y-AB.Y*AC.X;
                if(FMath::Abs(Det)<1.e-6)continue;
                const double U=(AP.X*AC.Y-AP.Y*AC.X)/Det, V=(AB.X*AP.Y-AB.Y*AP.X)/Det;
                if(U>=0. && V>=0. && U+V<=1.)Back=FMath::Max(Back,A.Z+U*AB.Z+V*AC.Z);
            }
            if(Faces.IsEmpty())
                for(const auto& P:Surface)
                    if(FVector::DistSquared2D(Foot,P)<36.) Back=FMath::Max(Back,P.Z);
            if(Back==-MAX_dbl)continue;
            if(Index==3)
            {
                // 公鸡的支撑面限在猫肩后至臀前，两只爪都必须落到背脊上。
                const FVector CatPoint=Transforms[2].InverseTransformPosition(Den::ToWorld(FVector(Foot.X,Foot.Y,Back)));
                if(CatPoint.X>4.5 || CatPoint.X< -12.)continue;
            }
            ByPad[FootIndex].Add(Foot.Z-Back);
        }
        for(int Foot=0;Foot<(Index==3?2:4);++Foot)
        {
            auto& Gaps=ByPad[Foot];
            if(!Test.TestTrue(FString::Printf(TEXT("%s pad %d is above the lower musician"),Names[Index],Foot),!Gaps.IsEmpty()))continue;
            Gaps.Sort();
            const double Contact=Gaps[Gaps.Num()/10], Median=Gaps[Gaps.Num()/2];
            Test.AddInfo(FString::Printf(TEXT("%s pad %d contact %.2f cm, median %.2f cm, range %.2f..%.2f"),Names[Index],Foot,Contact,Median,Gaps[0],Gaps.Last()));
            Test.TestTrue(FString::Printf(TEXT("%s pad %d bears weight"),Names[Index],Foot),FMath::Abs(Contact)<2.3 && FMath::Abs(Median)<4.);
        }
    }
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDenConcertPlayback, "Paperbound.Den.ConcertPlayback",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FDenConcertPlayback::RunTest(const FString&)
{
    UWorld* World=AutomationCommon::GetAnyGameWorld();
    if(!TestNotNull(TEXT("Game world"),World))return false;
    TActorIterator<APaperStage> Stages(World);
    if(!Stages){AddError(TEXT("Missing story stage"));return false;}
    auto* Stage=*Stages;
    auto* PC=World->GetFirstPlayerController();
    if(!TestNotNull(TEXT("Player controller"),PC))return false;
    const int PreviousScene=Stage->Scene;
    const bool WasFixed=FApp::UseFixedTimeStep();
    const double PreviousDelta=FApp::GetFixedDeltaTime();
    const auto Capture=MakeShared<FConcertCapture>();
    Capture->Record=FParse::Param(FCommandLine::Get(),TEXT("ConcertFrames"));
    Capture->Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Review/DenConcertFrames"));
    if(Capture->Record) IFileManager::Get().MakeDirectory(*Capture->Folder,true);
    auto* Angle=World->SpawnActor<ACameraActor>();
    Stage->Open(1);
    Stage->Walking=true;
    Stage->Walk.Pos=Stage->Approach(11);
    const FVector ToWindow=Stage->LocationOf(11)-FVector(Stage->Walk.Pos,0.);
    Stage->Walk.Yaw=ToWindow.Rotation().Yaw;
    PC->SetViewTarget(Stage);
    FApp::SetFixedDeltaTime(1./30.);
    FApp::SetUseFixedTimeStep(true);
    Capture->Tick=FWorldDelegates::OnWorldPostActorTick.AddLambda(
        [this,World,Stage,PC,Angle,Capture](UWorld* TickWorld,ELevelTick,float)
        {
            if(TickWorld!=World || Capture->Finished)return;
            const int Frame=++Capture->Frame;
            // 等关卡与视口预热，再从剧情摄影机已经更新的首帧开始取像。
            if(Frame==-2) Stage->SetDenStoryState(1);
            if(Frame<0)return;
            if(Frame==105 && FApp::CanEverRender())
            {
                CheckStack(*this,Stage);
                // 后窗的剧情互动点位于屋外，白天应保留岛上的天光。
                TActorIterator<ASkyLight> Sky(World);
                TestTrue(TEXT("Rear window audience retains outdoor daylight"),
                         Sky && Sky->GetLightComponent()->Intensity>1.2f);
            }
            for(int i=0;i<Stage->Pirates.Num() && i<3;++i)
            {
                const auto& Pirate=Stage->Pirates[i];
                if(!Pirate.Skin.IsValid())continue;
                Capture->SawReaction[i]|=Pirate.State==1;
                const FVector Pos=Pirate.Skin->GetRelativeLocation();
                if(Pos.X>Den::RoomX1 && Pos.X<Den::DeckX0 && Pirate.State==2)
                    Capture->RouteClear &= FMath::Abs(Pos.Y-Den::DoorY)<43.;
                Capture->Crossed[i]|=Pos.X>Den::StepX0 && Pirate.State>=2;
            }
            // 正式剧情镜头全部走游戏自身的摄影机；结束后才切到院外旁观位。
            auto View=[PC,Angle](FVector Eye,FVector Look,double Fov)
            {
                Angle->SetActorLocationAndRotation(Den::ToWorld(Eye),(Look-Eye).Rotation());
                Angle->GetCameraComponent()->SetFieldOfView(Fov);
                PC->SetViewTarget(Angle);
            };
            if(Frame==286)View({730.,-30.,175.},{405.,0.,103.},62.);
            if(Capture->Record && Frame<361)
                FScreenshotRequest::RequestScreenshot(Capture->Folder/FString::Printf(TEXT("Concert_%04d.png"),Frame),false,false);
            if(Frame>=600 || (Frame>=361 && Capture->Crossed[0] && Capture->Crossed[1] && Capture->Crossed[2]))
            {
                for(int i=0;i<3;++i)
                    TestTrue(FString::Printf(TEXT("Pirate %d reacted and passed through the door"),i),Capture->SawReaction[i] && Capture->Crossed[i]);
                TestTrue(TEXT("Escape paths remain inside doorposts"),Capture->RouteClear);
                Capture->Finished=true;
            }
        });
    AddCommand(new FFunctionLatentCommand([Capture](){return Capture->Finished;}));
    AddCommand(new FFunctionLatentCommand([World,Stage,PC,Angle,Capture,PreviousScene,WasFixed,PreviousDelta](){
        FWorldDelegates::OnWorldPostActorTick.Remove(Capture->Tick);
        FApp::SetUseFixedTimeStep(WasFixed);
        FApp::SetFixedDeltaTime(PreviousDelta);
        PC->SetViewTarget(Stage);
        Angle->Destroy();
        Stage->Open(PreviousScene);
        return true;
    }));
    return true;
}
#endif
