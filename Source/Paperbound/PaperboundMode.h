#pragma once
#include "GameFramework/GameModeBase.h"
#include "PaperboundMode.generated.h"
UCLASS()
class APaperboundMode : public AGameModeBase
{
    GENERATED_BODY()
  public:
    APaperboundMode();
    void StartPlay() override;
#if WITH_DEV_AUTOMATION_TESTS
    TSharedPtr<SWidget> Presentation() const
    {
        return GameScreen;
    }
#endif
    void EndPlay(const EEndPlayReason::Type reason) override;

  private:
    TSharedPtr<SWidget> GameScreen;
};
