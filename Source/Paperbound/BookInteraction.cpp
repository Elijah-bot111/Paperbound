#include "BookLayout.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "PaperboundBoard.h"
#include "StoryPages.h"
namespace
{
int Number(const FKey &k)
{
    if (k == EKeys::One)
        return 0;
    if (k == EKeys::Two)
        return 1;
    if (k == EKeys::Three)
        return 2;
    if (k == EKeys::Four)
        return 3;
    return -1;
}
int Direction(const FKey &k)
{
    if (k == EKeys::W || k == EKeys::Up)
        return 0;
    if (k == EKeys::S || k == EKeys::Down)
        return 1;
    if (k == EKeys::A || k == EKeys::Left)
        return 2;
    if (k == EKeys::D || k == EKeys::Right)
        return 3;
    return -1;
}
} // namespace
FVector2f SPaperboundBoard::ScreenPos(int spot, const FGeometry &box) const
{
    auto *pc = Stage->GetWorld()->GetFirstPlayerController();
    FVector2D pixel;
    int w, h;
    pc->GetViewportSize(w, h);
    if (!w || !h || !pc->ProjectWorldLocationToScreen(Stage->LocationOf(spot), pixel, false))
        return {-1000, -1000};
    const auto local = box.GetLocalSize() * FVector2D(pixel.X / w, pixel.Y / h);
    return FVector2f(BoardGeometry(box).AbsoluteToLocal(box.LocalToAbsolute(local)));
}
// 输入热区与三维目标从同一个视口换算，宽屏或带黑边的窗口也能点准。
void SPaperboundBoard::Click(FVector2f p, const FGeometry &box)
{
    if (!Stage.IsValid() || Screen == Layer::Cutscene)
        return;
    auto hit = [&](float x, float y, float w, float h) { return Inside(p, x, y, w, h); };
    if(Screen==Layer::Performance)
    {
        if(hit(960,559,123,54))FinishPerformance();
        return;
    }
    if(Screen==Layer::Tale)
    {
        if(hit(787,131,97,51)){Enter(Layer::Walk);SyncPointer();return;}
        if((State.journey==11 || State.journey==12) && hit(645,131,133,51)){PlayMarketPhrase();return;}
        for(int i=0;i<4;++i)
        {
            const auto r=TaleOption(i);
            if(hit(r.X,r.Y,r.W,r.H)){AnswerTale(i);break;}
        }
        return;
    }
    if (Screen == Layer::Coda)
    {
        if (!CodaChoice)
        {
            for(int i=0;i<2;i++)
            {
                const auto area=CodaOption(i);
                if(hit(area.X,area.Y,area.W,area.H)){CodaInput(i);break;}
            }
        }
        else if((p-CodaMark(CodaBeat)).Size()<49.f || Inside(p,CodaMark(CodaBeat).X-66.f,349.f,132.f,40.f)) CodaInput(2);
        return;
    }    if (Screen == Layer::Guide)
    {
        if (hit(GuideClose.X, GuideClose.Y, GuideClose.W, GuideClose.H) ||
            !hit(GuidePage.X, GuidePage.Y, GuidePage.W, GuidePage.H))
            ToggleGuide();
        return;
    }
    if (Screen == Layer::Cover)
    {
        if (hit(54, 460, 210, 58))
            Start();
        else if (HasSave && hit(55, 526, 154, 37))
            Enter(Layer::Reset);
        return;
    }
    if (Screen == Layer::Reset)
    {
        if (hit(323, 352, 205, 54))
        {
            Enter(Layer::Cover);
        }
        else if (hit(560, 352, 210, 54))
        {
            State = BookState{};
            Stage->Open(0);
            HasSave = false;
            PrologueSeen = false;
            ProloguePending = false;
            BookmarkScene = INDEX_NONE;
            GConfig->RemoveKey(TEXT("Paperbound.FirstEdition"), TEXT("Bookmark"), GGameUserSettingsIni);
            GConfig->RemoveKey(TEXT("Paperbound.FirstEdition"), TEXT("BookmarkFirstEdition"), GGameUserSettingsIni);
            GConfig->RemoveKey(TEXT("Paperbound.FirstEdition"), TEXT("PrologueSeen"), GGameUserSettingsIni);
            GConfig->RemoveKey(TEXT("Paperbound.FirstEdition"), TEXT("ProloguePending"), GGameUserSettingsIni);
            GConfig->Flush(false, GGameUserSettingsIni);
            Start();
        }
        return;
    }
    if (Screen == Layer::Talk)
    {
        Advance();
        return;
    }
    if (Screen == Layer::Journal)
    {
        SelectJournal(JournalTarget(p,PrologueSeen,JournalLeaf));
        return;
    }
    if (Screen == Layer::Puzzle)
    {
        if (hit(794, 166, 75, 39))
        {
            Enter(Layer::Walk);
            return;
        }
        for (int i = 0; i < PagePuzzle::Length(State.scene); i++)
        {
            FVector2f v = PuzzlePoint(State.scene, i);
            if ((p - v).Size() < 43)
            {
                Pick(i);
                return;
            }
        }
        return;
    }
    if (Screen == Layer::Choice || Screen==Layer::InquiryChoice || (Screen == Layer::Ending && !State.ending))
    {
        for (int i = 0; i < 2; i++)
            if (hit(245 + i * 316, 402, 297, 58))
            {
                Choose(i);
                return;
            }
        return;
    }
    if (Screen == Layer::Ending)
    {
        if (hit(409, 452, 282, 58))
            Enter(Layer::Journal);
        return;
    }
    switch (ExplorationIconAt(p))
    {
    case EExplorationIcon::Journal:
        Enter(Layer::Journal);
        return;
    case EExplorationIcon::Sound:
        ToggleSound();
        return;
    case EExplorationIcon::Guide:
        ToggleGuide();
        return;
    default: break;
    }
    if (Hints && p.Y>=18.f && p.Y<80.f)
    {
        const bool title=p.Y<51.f;
        const FString label=title?(State.scene==1?FString(TEXT("不来梅的音乐家")):FString(Page(0).name)):Goal();
        const float scale=BoardGeometry(box).GetAccumulatedLayoutTransform().GetScale();
        const auto font=BoardCanvas::Font(title?19:13);
        const float width=FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(label,font,scale).X/scale;
        if(hit(24,title?18.f:51.f,width+12.f,title?33.f:29.f))
        {
            if(const int goal=GoalSpot();goal!=INDEX_NONE)Target(goal);
            return;
        }
    }
    int best = -1;
    float distance = 1000;
    for (int i=0;i<=11;++i)
    {
        if(!ActiveSpot(i))continue;
        auto q = ScreenPos(i, box);
        if(q.X<10 || q.X>1090 || q.Y<80 || q.Y>565)continue;
        auto d = p - q;
        if (d.X > -48 && d.X < 48 && d.Y > -42 && d.Y < 83 && d.Size() < distance)
        {
            best = i;
            distance = d.Size();
        }
    }
    if (best >= 0)
    {
        Target(best);
        return;
    }
    auto *pc = Stage->GetWorld()->GetFirstPlayerController();
    int w, h;
    pc->GetViewportSize(w, h);
    const FVector2D local = box.AbsoluteToLocal(BoardGeometry(box).LocalToAbsolute(FVector2D(p)));
    const auto size = box.GetLocalSize();
    if (size.X < 1 || size.Y < 1)
        return;
    FVector start, dir;
    FVector2D ground;
    if (pc->DeprojectScreenPositionToWorld(local.X * w / size.X, local.Y * h / size.Y, start, dir) &&
        Stage->Walk.PickFloor(start,dir,ground))
    {
        if (Stage->Walk.Route(ground))
        {
            Pending = -1;
        }
        else
            Notify(TEXT("这里放着东西，可以沿旁边的空地绕过去。"));
    }
}
FReply SPaperboundBoard::OnMouseButtonDown(const FGeometry &box, const FPointerEvent &e)
{
    if (MouseLook() && Stage.IsValid())
    {
        if (e.GetEffectingButton()==EKeys::LeftMouseButton && HasKeyboardFocus())
        {
            const int spot=NearbySpot();
            if(spot>=0) Use(spot);
        }
        return FReply::Handled().SetUserFocus(AsShared());
    }
    if (e.GetEffectingButton() != EKeys::LeftMouseButton)
        return FReply::Unhandled();
    Click(FVector2f(BoardGeometry(box).AbsoluteToLocal(e.GetScreenSpacePosition())), box);
    return FReply::Handled().SetUserFocus(AsShared());
}
FReply SPaperboundBoard::OnMouseButtonUp(const FGeometry &, const FPointerEvent &e)
{
    return FReply::Unhandled();
}
void SPaperboundBoard::OnMouseCaptureLost(const FCaptureLostEvent &) { Orbiting=false; }
FReply SPaperboundBoard::OnMouseMove(const FGeometry &box, const FPointerEvent &e)
{
    if (Screen == Layer::Walk && PointerMode)
    {
        HoveredIcon = ExplorationIconAt(FVector2f(BoardGeometry(box).AbsoluteToLocal(e.GetScreenSpacePosition())));
        return FReply::Handled();
    }
    if(Screen==Layer::Journal)
    {
        JournalHover=JournalTarget(FVector2f(BoardGeometry(box).AbsoluteToLocal(e.GetScreenSpacePosition())),PrologueSeen,JournalLeaf);
        return FReply::Handled();
    }
    if (!Orbiting || !MouseLook() || !Stage.IsValid()) return FReply::Unhandled();
    const auto delta=e.GetCursorDelta();
    if (delta.IsNearlyZero()) return FReply::Handled();
    Stage->Aim(delta.X*.23,-delta.Y*.19);
    return FReply::Handled();
}
FReply SPaperboundBoard::OnMouseWheel(const FGeometry &, const FPointerEvent &e)
{
    if (Screen!=Layer::Walk || !Stage.IsValid()) return FReply::Unhandled();
    Stage->Zoom(e.GetWheelDelta());return FReply::Handled();
}
FReply SPaperboundBoard::OnKeyDown(const FGeometry &, const FKeyEvent &e)
{
    const auto k = e.GetKey();
    const int key = Direction(k), n = Number(k);
    if(Screen==Layer::Walk && (k==EKeys::LeftShift || k==EKeys::RightShift)) { Stage->Walk.Running=true; return FReply::Handled(); }
    if (Screen == Layer::Walk && key >= 0)
    {
        Keys[key] = true;
        Pending = -1;
        Stage->Walk.Path.Reset();
        return FReply::Handled();
    }
    if (Screen==Layer::Walk && (k==EKeys::Q || k==EKeys::R)) { Stage->Aim(k==EKeys::Q ? -15. : 15.);return FReply::Handled(); }
    if (e.IsRepeat())
        return FReply::Handled();
    if (Screen == Layer::Cutscene)
    {
        if (k == EKeys::Escape)
            FinishCutscene();
        else if (k == EKeys::M)
            ToggleSound();
        return FReply::Handled();
    }
    if (k == EKeys::M)
    {
        ToggleSound();
        return FReply::Handled();
    }
    const bool enter = k == EKeys::Enter || k == EKeys::SpaceBar || k == EKeys::E;
    if(Screen==Layer::Performance)
    {
        if(k==EKeys::Escape)FinishPerformance();
    }
    else if(Screen==Layer::Tale)
    {
        if(k==EKeys::Escape){Enter(Layer::Walk);SyncPointer();}
        else if(k==EKeys::R && (State.journey==11 || State.journey==12))PlayMarketPhrase();
        else if(n>=0)AnswerTale(n);
    }
    else if (Screen == Layer::Coda)
    {
        if(e.IsRepeat())return FReply::Handled();
        if(k==EKeys::Escape){Enter(Layer::Walk);SyncPointer();}
        else if(!CodaChoice && (n==0 || n==1))CodaInput(n);
        else if(CodaChoice && enter)CodaInput(2);
    }
    else if (Screen == Layer::Cover && enter)
        Start();
    else if (Screen == Layer::Talk && enter)
        Advance();
    else if (Screen == Layer::Walk)
    {
        if (k==EKeys::Escape) { PointerMode=!PointerMode; HoveredIcon=EExplorationIcon::None; SyncPointer(); }
        else if (k == EKeys::J || k == EKeys::Tab)
            Enter(Layer::Journal);
        else if (k == EKeys::H || k == EKeys::F1)
            ToggleGuide();
        else if (k == EKeys::G)
        {
            Hints = !Hints;
        }
        else if (k == EKeys::V)
            Stage->ToggleIslandView();
        else if (enter)
        {
            int spot = NearbySpot();
            if (spot >= 0)
                Use(spot);
            else
                Notify(TEXT("走近书签标出的地点，或直接点书签。"));
        }
    }
    else if (Screen == Layer::Guide)
    {
        if (k == EKeys::Escape || k == EKeys::H || k == EKeys::F1 || k == EKeys::Enter)
            ToggleGuide();
        else if (k == EKeys::J || k == EKeys::Tab)
            Enter(Layer::Journal);
    }
    else if (Screen == Layer::Journal)
    {
        const int targets=PrologueSeen?6:5;
        if(JournalLeaf && (enter || k==EKeys::Escape || k==EKeys::BackSpace)) SelectJournal(JournalLeaf);
        else if (n>=0) SelectJournal(n);
        else if(k==EKeys::R && PrologueSeen)SelectJournal(5);
        else if(k==EKeys::Escape || k==EKeys::J || k==EKeys::Tab) SelectJournal(4);
        else if(k==EKeys::Down || k==EKeys::Right) JournalHover=(JournalHover+1)%targets;
        else if(k==EKeys::Up || k==EKeys::Left) JournalHover=JournalHover<0?targets-1:(JournalHover+targets-1)%targets;
        else if(enter && JournalHover>=0) SelectJournal(JournalHover);
    }
    else if (Screen == Layer::Puzzle)
    {
        if (n >= 0)
            Pick(n);
        else if (k == EKeys::Escape)
            Enter(Layer::Walk);
    }
    else if ((Screen == Layer::Choice || Screen==Layer::InquiryChoice) && n >= 0)
        Choose(n);
    else if (Screen == Layer::Ending)
    {
        if (State.ending && enter)
            Enter(Layer::Journal);
        else if (n >= 0)
            Choose(n);
    }
    else if (Screen == Layer::Reset && k == EKeys::Escape)
        Enter(Layer::Cover);
    return FReply::Handled();
}
FReply SPaperboundBoard::OnKeyUp(const FGeometry &, const FKeyEvent &e)
{
    if(Stage.IsValid() && (e.GetKey()==EKeys::LeftShift || e.GetKey()==EKeys::RightShift)) { Stage->Walk.Running=false; return FReply::Handled(); }
    int d = Direction(e.GetKey());
    if (d >= 0)
    {
        Keys[d] = false;
        return FReply::Handled();
    }
    return FReply::Unhandled();
}
