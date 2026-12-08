#if WITH_DEV_AUTOMATION_TESTS
#include "PaperStage.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FStoryActionCameraTest,"Paperbound.Story.GestureCamera",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FStoryActionCameraTest::RunTest(const FString&)
{
    auto* world=AutomationCommon::GetAnyGameWorld();
    if(!world)return false;
    TActorIterator<APaperStage> stages(world);
    if(!stages)return false;
    auto* stage=*stages;
    auto* camera=stage->FindComponentByClass<UCameraComponent>();
    if(!camera)return false;
    const int scene=stage->Scene;
    stage->Open(0);
    stage->Walk.Pos={35,4};stage->Walk.Yaw=0;
    auto frames=[&](int n){for(int i=0;i<n;++i)stage->Tick(1.f/60.f);};
    frames(150);
    const FTransform before=camera->GetComponentTransform();
    const float beforeLens=camera->FieldOfView;
    const FVector book(94,4,67);
    stage->PlayStoryGesture(EStoryGesture::TurnPage);
    stage->StartStoryCamera(EStoryGesture::TurnPage,book,1.70);
    frames(33);
    const double wide=FVector::Distance(book,camera->GetComponentLocation());
    frames(68);
    TestTrue(TEXT("翻书从中景推进至手边"),FVector::Distance(book,camera->GetComponentLocation())+40.<wide);
    stage->Aim(95,10);stage->Zoom(2);stage->EndStoryCamera();stage->StopStoryGesture();frames(43);
    TestTrue(TEXT("跳过后保留玩家触发前的自由视角和焦距"),
        before.Equals(camera->GetComponentTransform(),.1) && FMath::IsNearlyEqual(beforeLens,camera->FieldOfView));
    stage->StartStoryCamera(EStoryGesture::OpenGate,book,1.77);
    frames(35);
    const double nearGate=FVector::Distance(book,camera->GetComponentLocation());
    frames(57);
    TestTrue(TEXT("推门后机位拉远交代前路"),FVector::Distance(book,camera->GetComponentLocation())>nearGate+55.);
    // 书只剩阁楼与磨坊岛两页；翻到磨坊岛后镜头立刻改用该页的默认视角，不再停在手势机位。
    stage->Open(1);
    frames(4);
    TestTrue(TEXT("翻到另一章节立即使用新章节视角"),FMath::IsNearlyEqual(camera->FieldOfView,67.f));
    stage->Open(scene);
    return true;
}
#endif
