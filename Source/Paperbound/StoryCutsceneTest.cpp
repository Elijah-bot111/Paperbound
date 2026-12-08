#if WITH_DEV_AUTOMATION_TESTS
#include "PaperboundBoard.h"
#include "Components/StaticMeshComponent.h"
#include "PaperboundMode.h"
#include "StoryCutscene.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/AutomationTest.h"
#include "Sound/SoundWave.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace
{
// 整段测试共用临时存档，最后一个延迟命令完成后才恢复玩家自己的书签。
struct FCutsceneSaveScope
{
    FString Previous = GGameUserSettingsIni;
    FString File;
    FCutsceneSaveScope()
    {
        File = FConfigCacheIni::NormalizeConfigIniPath(FPaths::ConvertRelativePathToFull(
            FPaths::CreateTempFilename(*FPaths::ProjectSavedDir(), TEXT("CutsceneReview"), TEXT(".ini"))));
        FConfigFile empty;
        GConfig->SetFile(File, &empty);
        GGameUserSettingsIni = File;
    }
    ~FCutsceneSaveScope()
    {
        GGameUserSettingsIni = Previous;
        GConfig->UnloadFile(File);
        IFileManager::Get().Delete(*File);
    }
};
// 老驴是固定占地的静态角色：打印它的世界包围盒、最高的骨骼与候选机位处的地面，
// 镜头数据据此推算后写入 StoryCutscene.cpp。
FString DonkeyProbe(APaperStage *stage)
{
    FBox box(ForceInit);
    USkeletalMeshComponent *skin = nullptr;
    for (UActorComponent *comp : stage->GetComponents())
    {
        auto *mesh = Cast<USkeletalMeshComponent>(comp);
        if (mesh && mesh->GetAttachParent() && mesh->GetAttachParent()->ComponentHasTag(TEXT("OldDonkey")))
        {
            skin = mesh;
            box += mesh->Bounds.GetBox();
        }
    }
    if (!skin)
        return TEXT("donkey probe: 未找到老驴骨骼");
    FString text = FString::Printf(TEXT("donkey box min=(%.0f,%.0f,%.0f) max=(%.0f,%.0f,%.0f)"),
                                   box.Min.X, box.Min.Y, box.Min.Z, box.Max.X, box.Max.Y, box.Max.Z);
    TArray<FName> names;
    skin->GetBoneNames(names);
    TArray<FVector> at;
    TArray<int> order;
    for (const FName &name : names)
    {
        at.Add(skin->GetBoneLocation(name));
        order.Add(order.Num());
    }
    order.Sort([&](int a, int b) { return at[a].Z > at[b].Z; });
    for (int n = 0; n < order.Num() && n < 14; ++n)
        text += FString::Printf(TEXT(" | %s(%.0f,%.0f,%.0f)"), *names[order[n]].ToString(),
                                at[order[n]].X, at[order[n]].Y, at[order[n]].Z);
    for (int n = order.Num() - 1; n >= 0 && n >= order.Num() - 4; --n)
        text += FString::Printf(TEXT(" | low %s(%.0f,%.0f,%.0f)"), *names[order[n]].ToString(),
                                at[order[n]].X, at[order[n]].Y, at[order[n]].Z);
    if (stage->Walk.Animals.IsEmpty())
        return text;
    const FVector2D home = stage->Walk.Animals[0].Center;
    for (double radius : {150., 240., 330.})
        for (int n = 0; n < 8; ++n)
        {
            const double angle = n * 45.;
            const FVector2D p = home + FVector2D(1, 0).GetRotated(angle) * radius;
            text += FString::Printf(TEXT(" | r%.0f a%.0f z=%.0f clear=%d"), radius, angle,
                                    stage->Walk.FloorZ(p), stage->Walk.ClearScenery(p) ? 1 : 0);
        }
    return text;
}
} // namespace

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FStoryCutsceneReview, "Paperbound.Story.Cutscenes",
                                 EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

// 用真实界面与真实相机走完四段过场，逐段核对镜头接管、字幕条取样和收束界面。
bool FStoryCutsceneReview::RunTest(const FString &)
{
    UWorld *world = AutomationCommon::GetAnyGameWorld();
    auto *mode = world ? Cast<APaperboundMode>(world->GetAuthGameMode()) : nullptr;
    if (!mode || !mode->Presentation())
        return false;
    auto board = StaticCastSharedPtr<SPaperboundBoard>(mode->Presentation());
    auto *stage = board->Stage.Get();
    auto *pc = world->GetFirstPlayerController();
    if (!stage || !pc || !pc->PlayerCameraManager)
        return false;
    using L = SPaperboundBoard::Layer;
    // 每段取三个时刻：镜头建立、字幕中段、收束前的最后一次推近。
    struct FCutsceneReview
    {
        ECutscene Id;
        const TCHAR *Name;
        L Exit;
        double Times[3];
    };
    const FCutsceneReview reviews[] = {
        {ECutscene::Opening, TEXT("Opening"), L::Walk, {2.0, 6.5, 11.5}},
        {ECutscene::Landing, TEXT("Landing"), L::Walk, {1.5, 4.5, 8.0}},
        {ECutscene::ChapterEnd, TEXT("ChapterEnd"), L::Coda, {1.5, 5.5, 10.0}},
        {ECutscene::Ending, TEXT("Ending"), L::Ending, {2.0, 3.65, 6.0}},
    };
    const FString folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Saved/Review/Cutscene"));
    IFileManager::Get().MakeDirectory(*folder, true);
    const auto previousState = board->State;
    const auto previousLayer = board->Screen;
    const bool previousSound = board->Sound, previousSave = board->HasSave;
    board->Sound = false;
    auto *camera = stage->FindComponentByClass<UCameraComponent>();
    if (!camera)
        return false;

    for (const auto &review : reviews)
    {
        // 在开场实际播放中量两脚相对位置，避免只有根节点移动也被当作走路通过。
        struct FOpeningStride
        {
            FVector2D Start = FVector2D::ZeroVector;
            double Least = MAX_dbl, Greatest = -MAX_dbl, Travel = 0.;
            int Samples = 0;
            FBox HandPath = FBox(ForceInit);
            double DockError = 0.;
        };
        auto stride = MakeShared<FOpeningStride>();
        auto taken = MakeShared<int>(0);
        auto armed = MakeShared<bool>(false);
        auto deadline = MakeShared<double>(0.);
        AddCommand(new FFunctionLatentCommand([=, this]() {
            if (FScreenshotRequest::IsScreenshotRequested())
                return false;
            const FString name(review.Name);
            if (!*armed)
            {
                *armed = true;
                *deadline = FPlatformTime::Seconds() + 45.;
                board->State = {};
                board->HasSave = false;
                switch (review.Id)
                {
                case ECutscene::Opening:
                    stage->Open(0);
                    board->Enter(L::Cover);
                    stride->Start = stage->Walk.Pos;
                    board->Start();
                    break;
                case ECutscene::Landing:
                    // 第一次翻开这一页会先播前传；这里直接测翻页入岛。
                    board->PrologueSeen = true;
                    stage->Open(0);
                    board->Enter(L::Journal);
                    board->SelectJournal(0);
                    break;
                case ECutscene::ChapterEnd:
                    board->State.Visit(1);
                    board->State.stage[0] = 2;
                    board->State.journey=BookState::FinaleReady;
                    board->State.branch[0] = 1;
                    board->State.visited[0] = 7;
                    stage->Open(1);
                    stage->Reflect(2, 0);
                    board->Enter(L::Walk);
                    stage->Walk.Pos = stage->Approach(1);
                    board->BeginCutscene(ECutscene::ChapterEnd, 1);
                    AddInfo(DonkeyProbe(stage));
                    break;
                case ECutscene::Ending:
                    board->State.stage[0] = 3;
                    board->State.inscription[0] = 1;
                    board->State.coda[0] = 3;
                    stage->Open(0);
                    board->Enter(L::Ending);
                    // 从阁楼入口返回，结局也必须走到书桌才能收页。
                    board->Choose(0);
                    break;
                default:
                    break;
                }
                if (!TestTrue(name + TEXT(" 进入过场"), board->Screen == L::Cutscene))
                    return true;
                if (!TestTrue(name + TEXT(" 相机由过场接管"), stage->IsCutsceneCameraActive()))
                    return true;
                return false;
            }
            if (board->Screen == L::Cutscene)
            {
                if (review.Id==ECutscene::Ending && stage->IsStoryGesturePlaying())
                {
                    stride->HandPath+=stage->StoryGestureHand(false);
                    stride->DockError=FMath::Max(stride->DockError,FVector2D::Distance(stage->Walk.Pos,stage->Approach(1)));
                }
                if (review.Id == ECutscene::Opening && stage->HeroSkin())
                {
                    stride->Travel = FMath::Max(stride->Travel, FVector2D::Distance(stage->Walk.Pos, stride->Start));
                    if (stage->Walk.Blend > .5)
                    {
                        auto* skin = stage->HeroSkin();
                        const auto left = skin->GetSocketTransform(TEXT("foot_L"), RTS_Component).GetLocation();
                        const auto right = skin->GetSocketTransform(TEXT("foot_R"), RTS_Component).GetLocation();
                        const double separation = (left-right).X;
                        stride->Least = FMath::Min(stride->Least,separation);
                        stride->Greatest = FMath::Max(stride->Greatest,separation);
                        ++stride->Samples;
                    }
                }
                if (FPlatformTime::Seconds() > *deadline)
                {
                    AddError(name + TEXT(" 过场未在时限内播完"));
                    board->FinishCutscene();
                    return true;
                }
                if (*taken < 3 && board->CutsceneTime >= review.Times[*taken])
                {
                    const FVector at = camera->GetComponentLocation();
                    const FRotator turn = camera->GetComponentRotation();
                    AddInfo(FString::Printf(
                        TEXT("%s t=%.2f eye=(%.0f,%.0f,%.0f) pitch=%.1f yaw=%.1f fov=%.1f donkey=(%.0f,%.0f)"),
                        review.Name, board->CutsceneTime, at.X, at.Y, at.Z, turn.Pitch, turn.Yaw, camera->FieldOfView,
                        stage->Walk.Animals.IsEmpty() ? 0. : stage->Walk.Animals[0].Center.X,
                        stage->Walk.Animals.IsEmpty() ? 0. : stage->Walk.Animals[0].Center.Y));
                    FScreenshotRequest::RequestScreenshot(
                        folder / FString::Printf(TEXT("%s_%d.png"), review.Name, *taken), true, false);
                    ++*taken;
                }
                return false;
            }
            if (review.Id == ECutscene::Opening)
            {
                AddInfo(FString::Printf(TEXT("Opening: walked %.1f cm, foot separation range %.1f cm in %d moving frames"),
                    stride->Travel,stride->Greatest-stride->Least,stride->Samples));
                TestTrue(TEXT("阿禾主动走近书桌且双脚交替迈步"), stride->Travel>100. && stride->Samples>5 && stride->Greatest-stride->Least>5.);
            }
            if (review.Id==ECutscene::Ending)
            {
                const auto covers=stage->GetComponentsByTag(UStaticMeshComponent::StaticClass(),TEXT("FoldingCover"));
                auto* cover=covers.IsEmpty()?nullptr:Cast<UStaticMeshComponent>(covers[0]);
                TestTrue(TEXT("退出结尾镜头时前封皮盖住页芯"),cover && cover->GetUpVector().Z<-.99);
                TestTrue(TEXT("阿禾到桌边才亲手把书页收回"),stride->HandPath.IsValid &&
                    stride->HandPath.GetSize().Size()>10. && stride->DockError<2.);
            }
            TestEqual(name + TEXT(" 采满三个时刻"), *taken, 3);
            TestTrue(name + TEXT(" 收束到预期界面"), board->Screen == review.Exit);
            TestFalse(name + TEXT(" 过场结束后交还镜头"), stage->IsCutsceneCameraActive());
            return true;
        }));
    }
    // 前传单独取样：黑场片头、字幕卡、旧车与老驴、五个故事镜头与收束镜头，另核对轨道终点。
    auto prologueTimes = MakeShared<TArray<double>>(
        TArray<double>{1.2, 5.0, 9., 18., 32., 41., 53.5, 60., 74., 82., 94., 101., 106., 112., 116.});
    auto prologueTaken = MakeShared<int>(0);
    auto prologueArmed = MakeShared<bool>(false);
    auto prologueDeadline = MakeShared<double>(0.);
    AddCommand(new FFunctionLatentCommand([=, this]() {
        if (FScreenshotRequest::IsScreenshotRequested())
            return false;
        if (!*prologueArmed)
        {
            *prologueArmed = true;
            *prologueDeadline = FPlatformTime::Seconds() + 180.;
            board->State = {};
            board->HasSave = false;
            board->PrologueSeen = false;
            stage->Open(0);
            board->Enter(L::Journal);
            board->SelectJournal(0);
            if (!TestTrue(TEXT("前传 进入过场"),
                          board->Screen == L::Cutscene && board->CutsceneId == ECutscene::Prologue))
                return true;
            return false;
        }
        if (board->Screen == L::Cutscene)
        {
            if (FPlatformTime::Seconds() > *prologueDeadline)
            {
                AddError(TEXT("前传 未在时限内播完"));
                board->FinishCutscene();
                return true;
            }
            if (*prologueTaken < prologueTimes->Num() && board->CutsceneTime >= (*prologueTimes)[*prologueTaken])
            {
                const FVector at = camera->GetComponentLocation();
                const FRotator turn = camera->GetComponentRotation();
                AddInfo(FString::Printf(TEXT("Prologue t=%.2f eye=(%.0f,%.0f,%.0f) pitch=%.1f yaw=%.1f fov=%.1f"),
                                        board->CutsceneTime, at.X, at.Y, at.Z, turn.Pitch, turn.Yaw,
                                        camera->FieldOfView));
                FScreenshotRequest::RequestScreenshot(
                    folder / FString::Printf(TEXT("Prologue_%02d.png"), *prologueTaken), true, false);
                ++*prologueTaken;
            }
            return false;
        }
        TestEqual(TEXT("前传 采满全部时刻"), *prologueTaken, prologueTimes->Num());
        TestTrue(TEXT("前传 收束到探索"), board->Screen == L::Walk);
        TestFalse(TEXT("前传 结束后交还镜头"), stage->IsCutsceneCameraActive());
        // 四只动物都要回到各自的固定位置，第一幕的交互点才成立。
        const FVector2D homes[4] = {{87, 124}, {57, -187}, {83, -229}, {-100, 275}};
        for (int i = 0; i < 4 && i < stage->Walk.Animals.Num(); ++i)
            TestTrue(FString::Printf(TEXT("前传 动物 %d 回到原位"), i),
                     FVector2D::Distance(stage->Walk.Animals[i].Center, homes[i]) < 1.);
        return true;
    }));
    auto save = MakeShared<FCutsceneSaveScope>();
    AddCommand(new FFunctionLatentCommand([=, this]() {
        board->State = previousState;
        stage->Open(previousState.scene);
        board->Enter(previousLayer);
        board->Sound = previousSound;
        board->HasSave = previousSave;
        for (const TCHAR *name : {TEXT("M_Title"), TEXT("M_Attic"), TEXT("M_Mill"), TEXT("M_Ending")})
        {
            USoundWave *wave = LoadObject<USoundWave>(
                nullptr, *FString::Printf(TEXT("/Game/Audio/Music/%s.%s"), name, name));
            TestNotNull(FString::Printf(TEXT("音乐轨 %s 已导入"), name), wave);
            if (wave)
                TestTrue(FString::Printf(TEXT("音乐轨 %s 设为循环"), name), wave->bLooping);
        }
        (void)save;
        return true;
    }));
    return true;
}
#endif
