#pragma once
#include "BoardCanvas.h"
#include "BookLayout.h"
#include "BookState.h"
#include "PaperStage.h"
#include "StoryCutscene.h"
class SPaperboundBoard : public SLeafWidget
{
  public:
    SLATE_BEGIN_ARGS(SPaperboundBoard)
    {
    }
    SLATE_ARGUMENT(APaperStage *, Stage) SLATE_END_ARGS() void Construct(const FArguments &args);
    bool SupportsKeyboardFocus() const override
    {
        return true;
    }
    FVector2D ComputeDesiredSize(float) const override
    {
        return {1100, 618.75};
    }
    int32 OnPaint(const FPaintArgs &, const FGeometry &, const FSlateRect &, FSlateWindowElementList &, int32,
                  const FWidgetStyle &, bool) const override;
    FReply OnMouseButtonDown(const FGeometry &, const FPointerEvent &) override;
    FReply OnMouseButtonUp(const FGeometry &, const FPointerEvent &) override;
    FReply OnMouseMove(const FGeometry &, const FPointerEvent &) override;
    FReply OnMouseWheel(const FGeometry &, const FPointerEvent &) override;
    void OnMouseCaptureLost(const FCaptureLostEvent &) override;
    FReply OnKeyDown(const FGeometry &, const FKeyEvent &) override;
    FReply OnKeyUp(const FGeometry &, const FKeyEvent &) override;
    FCursorReply OnCursorQuery(const FGeometry &, const FPointerEvent &) const override;
    void OnMouseLeave(const FPointerEvent &event) override;
    void OnFocusLost(const FFocusEvent &) override;
    void Tick(const FGeometry &, double, float) override;
    void SaveBeforeExit();

  private:
    friend class FPaperboundJourneyTest;
    friend class FStoryPerformancesInGame;
    friend class FAheMotionReadability;
    friend class FIsleCameraTest;
    friend class FStoryCutsceneReview;
    friend class FStoryVoicePlayback;
    enum class Layer
    {
        Cover,
        Walk,
        Journal,
        Talk,
        Performance,
        Puzzle,
        InquiryChoice,
        Coda,
        Choice,
        Ending,
        Reset,
        Guide,
        Cutscene,
        Tale
    };
    enum class After
    {
        None,
        Introduction,
        Ready,
        ReadClue,
        PuzzleAfter,
        Written
    };
    TWeakObjectPtr<APaperStage> Stage;
    BookState State;
    PagePuzzle Puzzle;
    Layer Screen = Layer::Cover;
    After OnClose = After::None;
    FString Speaker, Toast;
    TArray<FString> Lines;
    int Line = 0, Pending = -1, SelectedSpot = -1;
    bool HasSave = false, Sound = true, Keys[4] = {}, Hints = true;
    bool Orbiting = false;
    bool PointerMode = false;
    bool GuideReturnToPointer = false;
    EExplorationIcon HoveredIcon = EExplorationIcon::None;
    bool MouseLook() const { return Screen==Layer::Walk && !PointerMode; }
    void SyncPointer();
    void ToggleGuide();
    void ToggleSound();
    double Clock = 0, ToastUntil = 0, Turned = -10;
    int JournalHover = INDEX_NONE;
    int JournalLeaf = 0;
    bool JournalReturnToPointer = false;
    double ClosingBook = -1.;
    static constexpr double FoldDuration = .42;
    void SelectJournal(int target);
    void PaintJournal(BoardCanvas &canvas) const;
    void Enter(Layer page);
    void Open(int scene);
    void Start();
    void Target(int id);
    void Use(int id);
    void Speak(const FString &name, TArray<FString> text, After after = After::None);
    void Advance();
    void Choose(int id);
    void Pick(int id);
    void BeginPerformance(EStoryGesture gesture,Layer next);
    void TickPerformance(double dt);
    void StartPerformanceClip();
    bool PerformanceAligning = false;
    void FinishPerformance();
    EStoryGesture PerformanceGesture=EStoryGesture::TurnPage;
    Layer PerformanceNext=Layer::Walk;
    double PerformanceElapsed=0.,PerformanceLength=0.;
    void Notify(const FString &msg);
    void Save();
    void Load();
    void RestoreBookmarkPose();
    int BookmarkScene=INDEX_NONE;
    FVector2D BookmarkPosition{};
    double BookmarkYaw=0.;
    void Note(float hz, float strength = .2f, float length = .32f);
    void BeginCutscene(ECutscene id, int exit, int arg = 0);
    void TickCutscene(double dt);
    void SyncCutsceneVoice();
    double CutsceneSpeechRate() const;
    int VoiceLine = INDEX_NONE;
    void ApplyCutsceneTime(double dt);
    void RunCutsceneAction(const FCutsceneAction &a);
    void FinishCutscene();
    FString ResolveCaption(const TCHAR *text) const;
    void UpdateMusic();
    void DrawCutscene(BoardCanvas &c) const;
    void DrawBars(BoardCanvas &c) const;
    ECutscene CutsceneId = ECutscene::Opening;
    int CutsceneExit = 0, CutsceneArg = 0, CutsceneAction = 0;
    static constexpr int ReplayToJournal=3;
    FVector2D ReplayReturnPos{};
    double ReplayReturnYaw=0.;
    double CutsceneTime = 0., CutsceneFade = 0., CutsceneFadeTarget = 0., CutsceneFadeRate = 1.;
    int InteractionSpot = INDEX_NONE, ConversationSpot = INDEX_NONE;
    bool ClosingLeafStarted = false;
    double CutsceneGateAt = -1., CutscenePageAt = -1., CutsceneFaceYaw = -1000.;
    double CutsceneRate = 1., CutsceneRateTarget = 1., CutsceneRateSpeed = 1.;
    double CutsceneBars = 0., CutsceneBarsTarget = 0.;
    uint32 CutsceneFadeColor = 0x1a1714;
    int CutsceneMusic = -1;
    bool PrologueSeen = false;
    bool ProloguePending = false;
    double Veil = 0., VeilRate = 1.;
    uint32 VeilColor = 0x1a1714;
    FVector2f ScreenPos(int spot, const FGeometry &box) const;
    void Click(FVector2f pt, const FGeometry &box);
    FString Goal() const;
    int GoalSpot() const;
    bool ActiveSpot(int id) const;
    int NearbySpot() const;
    const TCHAR* SpotName(int id) const;
    void InspectClue(int local);
    int AtticMementoMask() const;
    void ReadWindowKeepsakes();
    void BeginChapterCoda();
    void BeginTale();
    void PlayMarketPhrase();
    TWeakObjectPtr<UAudioComponent> MarketVoice;
    void AnswerTale(int option);
    void RestoreDen();
    FString TaleHint;
    void DrawChapterCoda(BoardCanvas&) const;
    void CodaInput(int input);
    int CodaBeat=0, CodaChoice=0;
    void Draw(BoardCanvas &c, const FGeometry &box) const;
};
