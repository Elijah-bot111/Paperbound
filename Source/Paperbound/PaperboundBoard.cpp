#include "PaperboundBoard.h"
#include "Layout/WidgetPath.h"
#include "Widgets/SWindow.h"
#include "Components/AudioComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWaveProcedural.h"
#include "StoryPages.h"
#include "BremenTale.h"
#include "StoryInvestigations.h"

namespace
{
const TCHAR *Section = TEXT("Paperbound.FirstEdition");
}
void SPaperboundBoard::Construct(const FArguments &args)
{
    Stage = args._Stage;
    Load();
    Stage->SetMusicEnabled(Sound);
    if (Stage->GetWorld()->GetMapName().EndsWith(TEXT("BremenMill")))
    {
        State.Visit(1);
        Stage->Open(1);
        RestoreDen();
        Stage->Reflect(State.stage[0], State.inscription[0]);
        RestoreBookmarkPose();
        Enter(Layer::Walk);
        if(State.NeedsBranch())Enter(Layer::InquiryChoice);
    }
    else
    {
        // 舞台已在 BeginPlay 搭好阁楼。继续外景存档时才需要切换。
        if (Stage->Scene != State.scene)
            Stage->Open(State.scene);
        RestoreDen();
        Enter(Layer::Cover);
    }
}
// 章节阶段、题记及结局写进同一条书签，避免半条更新造成进度错位。
void SPaperboundBoard::Save()
{
    // 把可站立的坐标和章节写在同一条书签里，换页和存档迁移不会混用另一幕的落点。
    if(Stage.IsValid() && Stage->Scene==State.scene && Screen!=Layer::Cutscene && Screen!=Layer::Cover &&
       Stage->Walk.ClearScenery(Stage->Walk.Pos))
    {
        BookmarkScene=State.scene;
        BookmarkPosition=Stage->Walk.Pos;
        BookmarkYaw=Stage->Walk.Yaw;
    }
    FString value = FString::Printf(TEXT("4,%d,%d"), State.scene, State.ending);
    for (int i = 0; i < 3; ++i)
        value += FString::Printf(TEXT(",%d,%d"), State.stage[i], State.inscription[i]);
    for(int i=0;i<3;++i)
        value+=FString::Printf(TEXT(",%d,%d,%d"),State.visited[i],State.branch[i],State.coda[i]);
    value+=FString::Printf(TEXT(",%d"),State.journey);
    value+=FString::Printf(TEXT(",%d,%d,%d,%d"),BookmarkScene,
        FMath::RoundToInt(BookmarkPosition.X*10.),FMath::RoundToInt(BookmarkPosition.Y*10.),
        FMath::RoundToInt(FRotator::NormalizeAxis(BookmarkYaw)*10.));
    GConfig->SetString(Section, TEXT("Bookmark"), *value, GGameUserSettingsIni);
    GConfig->SetBool(Section, TEXT("PrologueSeen"), PrologueSeen, GGameUserSettingsIni);
    GConfig->SetBool(Section, TEXT("ProloguePending"), ProloguePending, GGameUserSettingsIni);
    GConfig->Flush(false, GGameUserSettingsIni);
    HasSave = true;
}
void SPaperboundBoard::Load()
{
    FString s;
    GConfig->GetBool(Section, TEXT("Sound"), Sound, GGameUserSettingsIni);
    PrologueSeen=false;
    const bool hasPrologueMarker=GConfig->GetBool(Section,TEXT("PrologueSeen"),PrologueSeen,GGameUserSettingsIni);
    if (!GConfig->GetString(Section, TEXT("Bookmark"), s, GGameUserSettingsIni))
        return;
    TArray<FString> entries;
    s.ParseIntoArray(entries, TEXT(","), false);
    const bool legacy=entries.Num()==9 && entries[0]==TEXT("1");
    const bool current=entries.Num()==18 && entries[0]==TEXT("2");
    const bool extended=entries.Num()==19 && entries[0]==TEXT("3");
    const bool placed=entries.Num()==23 && entries[0]==TEXT("4");
    if(!legacy && !current && !extended && !placed)
        return;
    TArray<int> values;
    for(const auto& token:entries)
    {
        int value=0;
        if(!LexTryParseString(value,*token) || token!=FString::FromInt(value))return;
        values.Add(value);
    }
    BookState restored;
    restored.scene=values[1];restored.ending=values[2];
    for (int i = 0; i < 3; ++i)
    {
        restored.stage[i]=values[3+i*2];restored.inscription[i]=values[4+i*2];
        if(current || extended || placed)
        {
            restored.visited[i]=values[9+i*3];restored.branch[i]=values[10+i*3];
            restored.coda[i]=values[11+i*3];
        }
        else if(restored.stage[i]>=2)restored.coda[i]=3;
    }
    if(extended || placed)restored.journey=values[18];
    else if(restored.coda[0] || restored.stage[0]==3)restored.journey=BookState::FinaleReady;
    restored.Validate();State=restored;
    // 第一版没有前传字段。已经登岛的玩家可在目录主动重读，无须中断当前任务。
    if(!hasPrologueMarker)PrologueSeen=State.scene==1 || State.stage[0]>0;
    BookmarkScene=INDEX_NONE;
    if(placed && values[19]==State.scene && FMath::Abs(double(values[22]))<=1800.)
    {
        BookmarkScene=values[19];
        BookmarkPosition=FVector2D(values[20]*.1,values[21]*.1);
        BookmarkYaw=values[22]*.1;
    }
    ProloguePending=false;
    if(!PrologueSeen)GConfig->GetBool(Section,TEXT("ProloguePending"),ProloguePending,GGameUserSettingsIni);
    if(legacy)
    {
        GConfig->SetString(Section,TEXT("BookmarkFirstEdition"),*s,GGameUserSettingsIni);
        Save();
    }
    HasSave = true;
}
void SPaperboundBoard::RestoreBookmarkPose()
{
    if(BookmarkScene!=State.scene || !Stage.IsValid() || Stage->Scene!=State.scene ||
       !Stage->Walk.ClearScenery(BookmarkPosition))return;
    if(Stage->Walk.Clear(BookmarkPosition))
    {
        Stage->RestoreHeroPose(BookmarkPosition,BookmarkYaw);
        return;
    }
    // 游荡动物可能正好占住旧落点，在附近同一块可通行的地面恢复。
    for(double radius:{20.,40.,60.})
        for(int angle=0;angle<360;angle+=45)
        {
            const FVector2D offset=FVector2D(radius,0.).GetRotated(angle);
            if(!Stage->Walk.Clear(BookmarkPosition+offset) ||
               !Stage->Walk.ClearScenery(BookmarkPosition+offset*.5))continue;
            Stage->RestoreHeroPose(BookmarkPosition+offset,BookmarkYaw);
            return;
        }
}
void SPaperboundBoard::SaveBeforeExit()
{
    // 封面没有接管玩家的位置；过场中则保留进入演出前的书签。
    if(HasSave && Stage.IsValid() && Screen!=Layer::Cover && Screen!=Layer::Reset && Screen!=Layer::Cutscene)
        Save();
}
void SPaperboundBoard::Enter(Layer page)
{
    if(Screen==Layer::Cutscene && Stage.IsValid()) Stage->StopStoryVoice();
    if(Screen==Layer::Tale && page!=Layer::Tale && MarketVoice.IsValid())MarketVoice->FadeOut(.09f,0.f);
    if(Screen==Layer::Performance && page!=Layer::Performance && Stage.IsValid())
    {
        Stage->StopStoryGesture();
        Stage->ClearStoryHandProps();
        Stage->EndStoryCamera();
    }
    // 中途被别的界面接管时立即交还镜头；正常播完的过场会先进入退回过渡，不走这条路。
    if(Screen==Layer::Cutscene && page!=Layer::Cutscene && Stage.IsValid() && Stage->IsCutsceneCameraActive())
        Stage->EndCutsceneCamera(true);
    if (Orbiting)
    {
        Orbiting=false;
        if(HasMouseCapture()) FSlateApplication::Get().ReleaseAllPointerCapture();
    }
    if (page == Layer::Journal && Screen != Layer::Cutscene)
        JournalReturnToPointer = Screen == Layer::Walk ? PointerMode : (Screen == Layer::Guide && GuideReturnToPointer);
    JournalLeaf = 0;
    Screen = page;
    PointerMode=false;
    HoveredIcon = EExplorationIcon::None;
    JournalHover=INDEX_NONE;
    ClosingBook=-1.;
    Pending = -1;
    for (bool &key : Keys)
        key = false;
    if (Stage.IsValid())
    {
        Stage->Walking = page == Layer::Walk;
        Stage->Axis = FVector2D::ZeroVector;
        Stage->Walk.Running=false;
        Stage->Walk.Stop();
    }
}
// 从探索打开说明时暂停寻路。收起时恢复玩家原本的指针或环视方式。
void SPaperboundBoard::ToggleGuide()
{
    if (Screen == Layer::Walk)
    {
        GuideReturnToPointer = PointerMode;
        Enter(Layer::Guide);
    }
    else if (Screen == Layer::Guide)
    {
        Enter(Layer::Walk);
        PointerMode = GuideReturnToPointer;
    }
    SyncPointer();
}
void SPaperboundBoard::ToggleSound()
{
    Sound = !Sound;
    GConfig->SetBool(Section, TEXT("Sound"), Sound, GGameUserSettingsIni);
    GConfig->Flush(false, GGameUserSettingsIni);
    if (Stage.IsValid())
        Stage->SetMusicEnabled(Sound);
    if(Screen==Layer::Cutscene && Stage.IsValid())
    {
        VoiceLine = INDEX_NONE;
        SyncCutsceneVoice();
    }
}
void SPaperboundBoard::Notify(const FString &s)
{
    Toast = s;
    ToastUntil = Clock + 3.6;
}
void SPaperboundBoard::Start()
{
    if (HasSave)
    {
        RestoreBookmarkPose();
        if(ProloguePending)
        {
            BeginCutscene(ECutscene::Prologue,0,1);
            return;
        }
        Enter(Layer::Walk);
        if(State.NeedsBranch())Enter(Layer::InquiryChoice);
        Notify(TEXT("书签夹在上次离开的那一页。"));
        return;
    }
    BeginCutscene(ECutscene::Opening, 0, 0);
}
void SPaperboundBoard::Open(int scene)
{
    if (!State.Visit(scene))
        return;
    Enter(Layer::Walk);
    Stage->Open(scene);
    RestoreDen();
    Stage->LandOnPage();
    Save();
    Turned = Clock;
    Notify(Page(scene).introduction);
    if(State.NeedsBranch())Enter(Layer::InquiryChoice);
    Note(392, .14f, .5f);
}
void SPaperboundBoard::Speak(const FString &name, TArray<FString> text, After after)
{
    Enter(Layer::Talk);
    ConversationSpot=InteractionSpot;
    Speaker = name;
    Lines.Reset();
    for(const auto& phrase:text)
    {
        TArray<FString> parts;
        phrase.ParseIntoArray(parts,TEXT("|"),true);
        Lines.Append(MoveTemp(parts));
    }
    Line = 0;
    OnClose = after;
    Note(440, .06f, .14f);
}
// 只有对白真正读完才提交本次状态；退出后再次进入可安全重读。
void SPaperboundBoard::Advance()
{
    if (++Line < Lines.Num())
    {
        Note(493.9f, .045f, .12f);
        return;
    }
    const auto done=OnClose;
    OnClose=After::None;
    if (done == After::Ready)
        State.FinishStep(0);
    if(done==After::ReadClue)State.ReadClue(SelectedSpot-3);
    Enter(Layer::Walk);
    Save();
    if (done == After::Written)
    {
        Enter(Layer::Journal);
        Notify(TEXT("这一页的题记已经收好。"));
    }
    else if(done==After::ReadClue && State.NeedsBranch())Enter(Layer::InquiryChoice);
    else if(done==After::PuzzleAfter)BeginChapterCoda();
}
FString SPaperboundBoard::Goal() const
{
    if (!State.scene)
        return State.CompleteCount() >= 1 ? (State.ending ? TEXT("翻开故事书，重读你们留下的题记。")
                                                          : TEXT("回到桌边，把这一页故事装订成自己的书。"))
                                          : Page(0).goals[0];
    if(State.OnJourney())return State.journey==BookState::HomeConcert?TEXT("回到篱边谱架，亲手为家里的四位乐师起拍。"):BremenBeat(State.journey).Goal;
    if(State.Stage()==1 && State.visited[State.scene-1]!=7)
    {
        const auto& chapter=Investigation(State.scene);
        const int seen=State.visited[State.scene-1];
        if((seen&3)==3)return chapter.ThirdGoal;
        if(seen==0)return chapter.PairGoal;
        return FString(TEXT("去看看"))+chapter.SpotNames[(seen&1)?1:0]+TEXT("。");
    }
    if(State.Stage()==2 && !State.coda[State.scene-1])return FString(TEXT("去"))+Page(State.scene).spots[2]+TEXT("，完成最后的约定。");
    if(State.Stage()==3 && GoalSpot()==11)return TEXT("题记已收好。可到林中屋窗边重读乐师之旅，或按 J 回阁楼。");
    if(State.Stage()==3 && GoalSpot()>=3)return FString(TEXT("题记已收好。还可以去看看"))+SpotName(GoalSpot())+TEXT("。");
    return State.Stage() == 3 ? TEXT("这页已有题记。按 J 翻开故事书，回到阁楼。")
                              : Page(State.scene).goals[State.Stage()];
}
void SPaperboundBoard::Target(int id)
{
    if (!Stage.IsValid() || !ActiveSpot(id))
        return;
    const FVector2D goal = Stage->Approach(id);
    if ((Stage->Walk.Pos - goal).Size() < 10)
    {
        Use(id);
        return;
    }
    if (Stage->Walk.Route(goal))
        Pending = id;
    else
        Notify(TEXT("这里隔着家具，换个方向靠近试试。"));
}
void SPaperboundBoard::Use(int id)
{
    if(Screen!=Layer::Walk || !ActiveSpot(id))return;
    TGuardValue<int> interact(InteractionSpot,id);
    SelectedSpot = id;
    if(id==11 && State.Stage()==3 && !State.OnJourney())
    {
        if(!Stage->Walk.Pos.Equals(Stage->Approach(id),2.))
        {
            if(Stage->Walk.Route(Stage->Approach(id)))Pending=id;
            return;
        }
        State.journey=0;
        Stage->SetDenStoryState(0);
        Save();
        BeginTale();
        return;
    }
    if(State.OnJourney() && id==GoalSpot())
    {
        const FVector2D at=Stage->Approach(id);
        if(!Stage->Walk.Pos.Equals(at,2.))
        {
            if(Stage->Walk.Route(at))Pending=id;
            else Notify(TEXT("沿小路走到标记前再试试。"));
            return;
        }
        if(State.journey==BookState::HomeConcert)BeginPerformance(EStoryGesture::PlayTune,Layer::Coda);
        else BeginTale();
        return;
    }
    if(State.OnJourney() && id==2)
    {
        Notify(Goal());
        return;
    }
    if(id==7)
    {
        const FVector2D dock=Stage->DenDoorDock();
        if(FVector2D::Distance(dock,Stage->Walk.Pos)>2.)
        {
            if(Stage->Walk.Route(dock))Pending=id;
            else Notify(TEXT("门前还挤着，等它让一让。"));
            return;
        }
        Stage->OpenDenDoor();
        return;
    }
    const auto &page = Page(State.scene);
    if(id==6)
    {
        const FVector2D dock=Stage->GardenGateApproach();
        if(!Stage->Walk.Pos.Equals(dock,.1))
        {
            if(Stage->Walk.Route(dock))Pending=id;
            else Notify(TEXT("门前还挤着，等它让一让。"));
            return;
        }
        BeginPerformance(EStoryGesture::OpenGate,Layer::Walk);
        return;
    }
    if(id>=3){InspectClue(id-3);return;}
    Stage->Greet(id);
    if(!State.scene && id==0 && AtticMementoMask()){ReadWindowKeepsakes();return;}
    // 远处点书桌或从侧面按 E 时，先自然走到可触碰道具的位置再开始操作。
    if(id==1 && (!State.scene || (State.Stage()==1 && State.visited[State.scene-1]==7)))
    {
        const FVector2D dock=Stage->Approach(1);
        if(FVector2D::Distance(dock,Stage->Walk.Pos)>2.)
        {
            if(Stage->Walk.Route(dock))Pending=id;
            else Notify(TEXT("换一侧靠近，就能伸手够到了。"));
            return;
        }
    }
    if (!State.scene && id == 1)
    {
        BeginPerformance(EStoryGesture::TurnPage,State.CompleteCount()>=1?Layer::Ending:Layer::Journal);
        return;
    }
    if (!State.scene || State.Stage() != id)
    {
        TArray<FString> lines={page.quiet[id]};
        if(State.scene && id==2 && State.Stage()==3)
        {
            lines.Add(page.memories[State.inscription[State.scene-1]-1]);
            if(const int branch=State.branch[State.scene-1];branch && State.visited[State.scene-1]==7)
                lines.Add(Investigation(State.scene).Echoes[branch-1]);
        }
        Speak(TEXT("阿禾"),MoveTemp(lines));
        return;
    }
    if (id == 0)
        Speak(page.speaker, {page.first[0], page.first[1], page.first[2]}, After::Ready);
    else if (id == 1)
    {
        if(State.visited[State.scene-1]!=7){Notify(Goal());return;}
        Puzzle.progress = 0;
        Toast.Empty();
        Enter(Layer::Puzzle);
    }
    else if(!State.coda[State.scene-1])BeginChapterCoda();
    else
        Enter(Layer::Choice);
}
void SPaperboundBoard::Pick(int id)
{
    if (Screen != Layer::Puzzle)
        return;
    static constexpr float notes[] = {261.63f, 523.25f, 392.f, 349.23f};
    if (id < 0 || id > 3)
        return;
    Note(notes[id], .2f, .46f);
    if (!Puzzle.Try(State.scene, id))
    {
        Notify(State.scene == 1 ? TEXT("听听老驴的起拍。已经接好的音会留着。")
                                : TEXT("看一眼金色记号，再试下一处。"));
        return;
    }
    Toast.Empty();
    if (Puzzle.progress == PagePuzzle::Length(State.scene))
    {
        const EStoryGesture tasks[]={EStoryGesture::PlayTune,EStoryGesture::FitShoe,EStoryGesture::TendLamp};
        const auto gesture=tasks[State.scene-1];
        BeginPerformance(gesture,Layer::Talk);
    }
}
void SPaperboundBoard::Choose(int id)
{
    if (id < 0 || id > 1)
        return;
    if (Screen == Layer::InquiryChoice)
    {
        if(!State.TakeBranch(id+1))return;
        Save();Enter(Layer::Walk);
        Notify(Investigation(State.scene).ThirdGoal);
    }
    else if (Screen == Layer::Choice)
    {
        if (!State.FinishStep(2, id + 1))
            return;
        Save();
        const auto &p = Page(State.scene);
        Speak(p.speaker, {p.replies[id]}, After::Written);
    }
    else if (Screen == Layer::Ending && !State.ending)
    {
        if (State.Bind(id + 1))
        {
            Save();
            BeginCutscene(ECutscene::Ending, 2, id + 1);
        }
    }
}
// 轻柔的拨弦音通过短 PCM 波形合成，关闭声音后也可以靠符号完成全部互动。
void SPaperboundBoard::Note(float hz, float strength, float length)
{
    if (!Sound || !Stage.IsValid() || !Stage->GetWorld()->AllowAudioPlayback())
        return;
    auto *wave = NewObject<USoundWaveProcedural>();
    constexpr int sr = 22050;
    int count = FMath::RoundToInt(length * sr);
    wave->SetSampleRate(sr);
    wave->NumChannels = 1;
    wave->Duration = length;
    wave->bLooping = false;
    TArray<int16> pcm;
    pcm.SetNumUninitialized(count);
    for (int i = 0; i < count; ++i)
    {
        float t = float(i) / sr;
        float edge = FMath::Min(1.f, t / .012f) * FMath::Min(1.f, (length - t) / .055f);
        double a = t * 2 * PI * hz;
        pcm[i] = int16(13500 * edge * FMath::Exp(-3.6f * t / length) *
                       (FMath::Sin(a) + .27 * FMath::Sin(2 * a) + .1 * FMath::Sin(3 * a)));
    }
    wave->QueueAudio(reinterpret_cast<uint8 *>(pcm.GetData()), count * 2);
    if (auto *voice = UGameplayStatics::SpawnSound2D(Stage.Get(), wave, strength))
        voice->StopDelayed(length + .04f);
}
void SPaperboundBoard::Tick(const FGeometry &, double, float dt)
{
    Clock += FMath::Min(dt, .12f);
    if (!Stage.IsValid())
        return;
    SyncPointer();
    UpdateMusic();
    Veil = FMath::Max(0., Veil - double(FMath::Min(dt, .12f)) * VeilRate);
    // 遮幅在过场结束后继续收回，切层时画面不会跳。
    CutsceneBars = FMath::FInterpConstantTo(CutsceneBars, CutsceneBarsTarget, double(FMath::Min(dt, .12f)), 1. / .9);
    if(Screen==Layer::Talk && ConversationSpot!=INDEX_NONE) Stage->FaceInteraction(Stage->FacingOf(ConversationSpot),FMath::Min<double>(dt,.12));
    if(Screen==Layer::Performance){TickPerformance(FMath::Min<double>(dt,.12));return;}
    if(Screen==Layer::Cutscene){TickCutscene(FMath::Min<double>(dt,.12f));return;}
    if(ClosingBook>=0. && Clock-ClosingBook>=FoldDuration)
    {
        Enter(Layer::Walk);
        PointerMode=JournalReturnToPointer;
        SyncPointer();
    }
    if (State.scene == 1)
        Stage->Reflect(State.Stage(), State.inscription[State.scene - 1]);
    else if (!State.scene) Stage->LayOutMementos(AtticMementoMask());
    Stage->Axis = {double(Keys[0]) - Keys[1], double(Keys[3]) - Keys[2]};
    if(Stage->IsDenPushing())Stage->Axis=FVector2D::ZeroVector;
    if (Screen == Layer::Walk && Pending >= 0 && Stage->Walk.Path.IsEmpty())
    {
        int spot = Pending;
        Pending = -1;
        if ((Stage->Walk.Pos - Stage->Approach(spot)).Size() < 9)
            Use(spot);
    }
}
// 菜单交给系统指针。探索只在本游戏窗口获得焦点时接收相对位移。
void SPaperboundBoard::SyncPointer()
{
    if (!Stage.IsValid()) return;
    auto& app=FSlateApplication::Get();
    const auto window=app.FindWidgetWindow(AsShared());
    const bool look=MouseLook() && HasKeyboardFocus() && app.IsActive() && window.IsValid() && window->IsActive();
    if(auto* pc=Stage->GetWorld()->GetFirstPlayerController()) pc->bShowMouseCursor=!look;
    if(!look)
    {
        if(HasMouseCapture()) app.ReleaseAllPointerCapture();
        Orbiting=false;
        return;
    }
    if(!HasMouseCapture())
    {
        FWidgetPath path;
        if(app.GeneratePathToWidgetUnchecked(AsShared(),path))
            app.ProcessReply(path,FReply::Handled().UseHighPrecisionMouseMovement(AsShared()),nullptr,nullptr);
    }
    Orbiting=HasMouseCapture();
}
void SPaperboundBoard::OnFocusLost(const FFocusEvent &)
{
    Orbiting=false;
    for (bool &key : Keys)
        key = false;
    Pending = -1;
    if (Stage.IsValid())
    {
        Stage->Axis = {0, 0};
        Stage->Walk.Running=false;
        Stage->Walk.Stop();
    }
}
// 音乐跟着书签所在的书页走：封面与重开确认停在标题曲，结局只在最后一页，阁楼与磨坊各一条循环轨。
void SPaperboundBoard::UpdateMusic()
{
    if (!Stage.IsValid())
        return;
    int track = 1;
    if (Screen == Layer::Cutscene && CutsceneMusic >= 0)
        track = CutsceneMusic;
    else if (Screen == Layer::Cover || Screen == Layer::Reset)
        track = 0;
    else if (State.ending && (Screen == Layer::Ending || Screen == Layer::Cutscene))
        track = 3;
    else if (State.scene >= 1)
        track = 2;
    Stage->PlayMusic(track);
}
