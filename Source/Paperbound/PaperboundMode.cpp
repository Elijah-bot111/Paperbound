#include "PaperboundMode.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "PaperStage.h"
#include "PaperboundBoard.h"

APaperboundMode::APaperboundMode()
{
    DefaultPawnClass = nullptr;
    HUDClass = nullptr;
}
// 镜头来自拍摄三维舞台的相机，视口叠加只负责书页与交互提示。
void APaperboundMode::StartPlay()
{
    Super::StartPlay();
    auto *w = GetWorld();
    auto *p = w->GetFirstPlayerController();
    auto *viewport = w->GetGameViewport();
    if (!viewport || !p)
        return;
    auto *stage = w->SpawnActor<APaperStage>();
    if (!stage)
        return;
    p->bAutoManageActiveCameraTarget = false;
    p->SetViewTarget(stage);
    GameScreen = SNew(SPaperboundBoard).Stage(stage);
    viewport->AddViewportWidgetContent(GameScreen.ToSharedRef(), 5);
    p->bShowMouseCursor = true;
    FInputModeUIOnly input;
    input.SetWidgetToFocus(GameScreen);
    input.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
    p->SetInputMode(input);
}
void APaperboundMode::EndPlay(const EEndPlayReason::Type reason)
{
    if(GameScreen)
        StaticCastSharedPtr<SPaperboundBoard>(GameScreen)->SaveBeforeExit();
    if (GameScreen && GetWorld() && GetWorld()->GetGameViewport())
        GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(GameScreen.ToSharedRef());
    GameScreen.Reset();
    Super::EndPlay(reason);
}
