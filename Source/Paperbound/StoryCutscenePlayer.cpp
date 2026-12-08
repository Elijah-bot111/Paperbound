#include "PaperboundBoard.h"
#include "StoryCutscene.h"
#include "StoryInvestigations.h"
#include "StoryPages.h"

// 过场由自己的主时钟推进；镜头、道具、字幕和音乐都在同一条时间轴上对齐。
void SPaperboundBoard::BeginCutscene(ECutscene id, int exit, int arg)
{
    if (!Stage.IsValid())
        return;
    const FCutscene &c = Cutscene(id);
    Enter(Layer::Cutscene);
    CutsceneId = id;
    CutsceneExit = exit;
    CutsceneArg = arg;
    VoiceLine = INDEX_NONE;
    Stage->PrepareStoryVoices(id, State.ending);
    CutsceneTime = 0.;
    CutsceneAction = 0;
    CutsceneFade = c.FadeStart;
    CutsceneFadeTarget = c.FadeStart;
    CutsceneFadeRate = 1.;
    CutsceneFadeColor = c.FadeColor;
    CutsceneRate = CutsceneRateTarget = 1.;
    CutsceneRateSpeed = 1.;
    CutsceneBarsTarget = c.Letterbox ? 1. : 0.;
    CutsceneMusic = -1;
    CutsceneGateAt = -1.;
    CutscenePageAt = -1.;
    ClosingLeafStarted = false;
    CutsceneFaceYaw = -1000.;
    if (id==ECutscene::Ending) Stage->PoseStoryPage(1.70);
    Stage->StartCutsceneCamera(&c);
    ApplyCutsceneTime(0.);
}

void SPaperboundBoard::RunCutsceneAction(const FCutsceneAction &a)
{
    switch (a.Kind)
    {
    case ECutsceneAction::WalkTo: Stage->Walk.Route(Stage->Approach(a.Arg)); break;
    case ECutsceneAction::Face: CutsceneFaceYaw = Stage->FacingOf(a.Arg); break;
    case ECutsceneAction::Note: Note(float(a.A), float(a.B), float(a.C)); break;
    case ECutsceneAction::Gate: CutsceneGateAt = a.Time; break;
    case ECutsceneAction::PageClose: CutscenePageAt = a.Time; break;
    case ECutsceneAction::Scene:
        if(CutsceneId!=ECutscene::Prologue)
        {
            State.Visit(a.Arg);
            Save();
        }
        Stage->Open(a.Arg);
        if(CutsceneId!=ECutscene::Prologue)RestoreDen();
        Stage->LandOnPage();
        break;
    case ECutsceneAction::Fade:
        CutsceneFadeTarget = a.A;
        CutsceneFadeRate = a.B > 0 ? 1. / a.B : 100.;
        if (a.C > 0.)
            CutsceneFadeColor = uint32(a.C);
        break;
    case ECutsceneAction::Rate:
        CutsceneRateTarget = a.A;
        CutsceneRateSpeed = a.B > 0 ? 1. / a.B : 100.;
        break;
    case ECutsceneAction::Music: CutsceneMusic = a.Arg; break;
    case ECutsceneAction::Hero: Stage->SetHeroHidden(a.Arg != 0); break;
    case ECutsceneAction::Props:
        if (a.Arg)
            Stage->BuildPrologueProps();
        break;
    }
}

void SPaperboundBoard::ApplyCutsceneTime(double dt)
{
    const FCutscene &c = Cutscene(CutsceneId);
    while (CutsceneAction < c.Actions.Num() && c.Actions[CutsceneAction].Time <= CutsceneTime)
        RunCutsceneAction(c.Actions[CutsceneAction++]);
    if (CutsceneFade != CutsceneFadeTarget)
        CutsceneFade = FMath::FInterpConstantTo(CutsceneFade, CutsceneFadeTarget, dt, CutsceneFadeRate);
    CutsceneRate = FMath::FInterpConstantTo(CutsceneRate, CutsceneRateTarget, dt, CutsceneRateSpeed);
    if (CutsceneGateAt >= 0.)
        Stage->PoseGardenGate(FMath::Clamp(CutsceneTime - CutsceneGateAt, 0., GardenGate::ClipEnd));
    if (CutscenePageAt >= 0. && !ClosingLeafStarted && CutsceneTime<c.Length && Stage->Walk.Path.IsEmpty()
        && Stage->Walk.Pos.Equals(Stage->Approach(1),2.) && Stage->FaceInteraction(0.,dt))
        ClosingLeafStarted=Stage->PlayStoryGesture(EStoryGesture::TurnPage,true);
    if (CutsceneFaceYaw > -900. && Stage->Walk.Path.IsEmpty())
        Stage->FaceInteraction(CutsceneFaceYaw,dt);
    if (!c.Tracks.IsEmpty())
        Stage->PoseAnimalsForCutscene(&c, CutsceneTime, CutsceneRate * CutsceneSpeechRate());
    Stage->SetCutsceneTime(CutsceneTime);
}

void SPaperboundBoard::TickCutscene(double dt)
{
    if (!Stage.IsValid())
        return;
    CutsceneTime += dt * CutsceneRate * CutsceneSpeechRate();
    ApplyCutsceneTime(dt);
    SyncCutsceneVoice();
    if (CutsceneTime >= Cutscene(CutsceneId).Length)
        FinishCutscene();
}

// 保留表演的关键帧和停顿，让长台词有读完的时间，四肢和机位共用同一速度。
double SPaperboundBoard::CutsceneSpeechRate() const
{
    const auto &lines = Cutscene(CutsceneId).Captions;
    if (!lines.IsValidIndex(VoiceLine)) return 1.;
    const auto &line = lines[VoiceLine];
    const double duration = Stage->StoryVoiceDuration(VoiceLine);
    return duration > 0. ? FMath::Min(1., (line.End - line.Start) / (duration + .12)) : 1.;
}

// 每句只触发一次。恢复声音时从这一句的当前字句附近接着读。
void SPaperboundBoard::SyncCutsceneVoice()
{
    const auto &lines = Cutscene(CutsceneId).Captions;
    const int next = lines.IndexOfByPredicate([&](const FCutsceneCaption &line)
    {
        return CutsceneTime >= line.Start && CutsceneTime < line.End;
    });
    if (next == VoiceLine) return;
    VoiceLine = next;
    Stage->StopStoryVoice();
    if (Sound && next != INDEX_NONE)
        Stage->PlayStoryVoice(next, (CutsceneTime - lines[next].Start) / CutsceneSpeechRate());
}

// 跳过与正常播完走同一条收尾路径，状态与道具都落到终点，不会留下半截演出。
void SPaperboundBoard::FinishCutscene()
{
    if (Screen != Layer::Cutscene || !Stage.IsValid())
        return;
    const FCutscene &c = Cutscene(CutsceneId);
    CutsceneTime = c.Length;
    VoiceLine = INDEX_NONE;
    Stage->StopStoryVoice();
    while (CutsceneAction < c.Actions.Num())
        RunCutsceneAction(c.Actions[CutsceneAction++]);
    CutsceneFade = CutsceneFadeTarget;
    CutsceneRate = CutsceneRateTarget = 1.;
    CutsceneBarsTarget = 0.;
    ApplyCutsceneTime(0.);
    Veil = CutsceneFade;
    VeilColor = CutsceneFadeColor;
    VeilRate = 1. / .6;
    CutsceneFade = 0.;
    CutsceneFadeTarget = 0.;
    CutsceneMusic = -1;
    if (CutscenePageAt >= 0.)
    {
        Stage->StopStoryGesture();
        Stage->PoseStoryPage(0.,true);
    }
    Stage->EndAnimalTracks();
    Stage->SetHeroHidden(false);
    Stage->EndCutsceneCamera(false);
    const int exit = CutsceneExit;
    if(exit==ReplayToJournal)
    {
        // 重读只借用舞台。玩家的书签一直留在原地，关掉游戏也能从原任务继续。
        Stage->EndCutsceneCamera(true);
        Stage->Open(State.scene);
        RestoreDen();
        if(State.scene) Stage->Reflect(State.Stage(),State.inscription[State.scene-1]);
        else Stage->LayOutMementos(AtticMementoMask());
        Stage->RestoreHeroPose(ReplayReturnPos,ReplayReturnYaw);
        Enter(Layer::Journal);
        return;
    }
    if (exit == 1)
    {
        BeginChapterCoda();
        return;
    }
    if(CutsceneId==ECutscene::Prologue && exit==0)
    {
        // 初读播放中关闭游戏，继续时重播前传；看完或主动跳过才交付登岛后的书签。
        PrologueSeen=true;
        ProloguePending=false;
        State.Visit(1);
        RestoreDen();
    }
    Enter(exit == 2 ? Layer::Ending : Layer::Walk);
    if (exit != 0)
        return;
    Save();
    Turned = Clock;
    if (State.NeedsBranch())
    {
        Enter(Layer::InquiryChoice);
        return;
    }
    if (State.scene && State.Stage() == 3)
    {
        const int page = State.scene - 1;
        TArray<FString> writing = {Page(State.scene).memories[State.inscription[page] - 1]};
        if (State.visited[page] == 7 && State.branch[page])
            writing.Add(Investigation(State.scene).Echoes[State.branch[page] - 1]);
        Speak(TEXT("页边题记"), MoveTemp(writing));
    }
}

FString SPaperboundBoard::ResolveCaption(const TCHAR *text) const
{
    FString s(text);
    if (s.Contains(TEXT("{ending}")))
        s.ReplaceInline(TEXT("{ending}"),
                        State.ending == 1 ? TEXT("你把书放回窗边。入夜，有人轻轻敲门，问能不能读一页。")
                                           : TEXT("你将书装进包里。明天出门时，你也会为别人的故事停一停。"));
    return s;
}
