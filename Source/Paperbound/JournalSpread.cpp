#include "BookLayout.h"
#include "PaperboundBoard.h"
#include "StoryPages.h"
#include "StoryInvestigations.h"
#include "Engine/Texture2D.h"

namespace
{
constexpr float PageWidth=1100.f, PageHeight=618.75f;

// 把同一原画的一部分印在纸页上。动态题记数字也从旁边未印字的纸纹取底色。
void Print(BoardCanvas& c,UTexture2D* art,FVector2f pos,FVector2f size,FVector2f uv0,FVector2f uv1,float opacity=1.f)
{
    FSlateBrush brush;
    brush.SetResourceObject(art);
    brush.DrawAs=ESlateBrushDrawType::Image;
    brush.SetUVRegion(FBox2f(uv0,uv1));
    FSlateDrawElement::MakeBox(c.Out,++c.Layer,c.G.ToPaintGeometry(size,FSlateLayoutTransform(pos)),
        &brush,ESlateDrawEffect::None,FLinearColor(1,1,1,opacity));
}

// 纸面、插画、题字与热区共用展开时的坐标。两页各沿书脊折起。
FGeometry LeafGeometry(const FGeometry& base,float fold,bool right)
{
    const float spine=PageWidth*.53f;
    const float angle=FMath::SmoothStep(0.f,1.f,fold)*1.56f;
    const float scale=FMath::Cos(angle);
    const float slope=(right?-1.f:1.f)*FMath::Sin(angle)*23.f/(right?PageWidth-spine:spine);
    return base.MakeChild(FVector2f(PageWidth,PageHeight),FSlateLayoutTransform(),
        FSlateRenderTransform(FMatrix2x2(scale,slope,0.f,1.f),FVector2f(spine*(1.f-scale),-spine*slope)),
        FVector2f::ZeroVector);
}
}

void SPaperboundBoard::PaintJournal(BoardCanvas& c) const
{
    auto* art=Stage->Art(4);
    auto* chronicle=Stage->Art(6);
    if(!art || !chronicle) return;
    const float fold=ClosingBook<0.?0.f:FMath::Clamp(float((Clock-ClosingBook)/FoldDuration),0.f,1.f);
    const float spine=PageWidth*.53f;
    const FGeometry leftGeometry=LeafGeometry(c.G,fold,false);
    const FGeometry rightGeometry=LeafGeometry(c.G,fold,true);
    BoardCanvas left{leftGeometry,c.Out,c.Layer};
    Print(left,art,{0,0},{spine,PageHeight},{0,0},{.53f,1});
    if(PrologueSeen)
        left.Text(PrologueTab.X+PrologueTab.W*.5f,PrologueTab.Y+PrologueTab.H*.5f,TEXT("R　重读前传"),15,0x694a37,true);
    BoardCanvas right{rightGeometry,c.Out,left.Layer};
    Print(right,art,{spine,0},{PageWidth-spine,PageHeight},{.53f,0},{1,1});

    constexpr uint32 ink=0x563820,green=0x485941;
    if(JournalLeaf==0)
    {
        Print(right,chronicle,{592,31},{379,525},{0,0},{1,1});
        right.Text(782,247,TEXT("窗下的四重唱"),20,ink,true);
        right.Text(782,471,TEXT("去不来梅听一支曲"),20,ink,true);
        right.Text(779,532,State.inscription[0]?TEXT("已收好一则题记"):TEXT("题记尚待落笔"),15,green,true);
    }
    else
    {
        const bool forest=JournalLeaf==1;
        const bool visited=State.journey>=(forest?BookState::Fled:BookState::HomeConcert) || State.inscription[0]!=0;
        // 用插画同一张纸底承接页边小记；回看这页不会推进或重置当前任务。
        Print(right,chronicle,{592,31},{379,525},{.28f,.92f},{.78f,.998f});
        Print(right,chronicle,{596,47},{371,218},forest?FVector2f(0,0):FVector2f(0,.45f),
            forest?FVector2f(1,.376f):FVector2f(1,.798f));
        right.Text(782,303,forest?TEXT("窗下的四重唱"):TEXT("去不来梅听一支曲"),22,ink,true);
        const TCHAR* first=forest ? (visited?TEXT("那天，老驴先把前蹄搭上了窗台。"):TEXT("林子深处有一扇亮着灯的窗。")) :
            (visited?TEXT("猫守着炉火，三个朋友进了城。"):TEXT("公鸡一直想看看城里的乐队。"));
        const TCHAR* second=forest ? (visited?TEXT("窗里的人至今也没弄清是谁唱的。"):TEXT("公鸡说，从高一点的地方就能看见。")) :
            (visited?TEXT("广场上的铜号，和它想的不大一样。"):TEXT("这一页，还等着它的第一枚脚印。"));
        right.Text(782,370,first,15,ink,true);
        right.Text(782,411,second,15,ink,true);
        right.Text(782,516,TEXT("翻回目录"),16,green,true);
    }
    if(ClosingBook<0. && JournalHover>=0 && JournalHover<6)
    {
        if(JournalHover==0 || JournalHover==3 || JournalHover==5)
        {
            const float x=JournalHover==0?309.f:JournalHover==3?180.f:443.f;
            const float y=JournalHover==0?520.f:JournalHover==3?551.f:540.f;
            left.Layer=right.Layer;
            left.Line({x,y},{x+67.f,y-1},0x9e654c,1.3f);
            right.Layer=left.Layer;
        }
        else if (JournalHover==4) right.Line({983,318},{1019,317},0x9e654c,1.3f);
        else
        {
            const float y=JournalLeaf?530.f:JournalHover==1?261.f:486.f;
            right.Line({744,y},{820,y-1},0x9e654c,1.3f);
        }
    }
    c.Layer=right.Layer;
}

void SPaperboundBoard::SelectJournal(int target)
{
    if(Screen!=Layer::Journal || ClosingBook>=0. || target==INDEX_NONE) return;
    if(target==5 && PrologueSeen)
    {
        ReplayReturnPos=Stage->Walk.Pos;
        ReplayReturnYaw=Stage->Walk.Yaw;
        BeginCutscene(ECutscene::Prologue,ReplayToJournal,1);
    }
    else if(target==4)
    {
        ClosingBook=Clock;
        Note(330.f,.08f,.16f);
    }
    else if(target==3)
    {
        Open(0);
        if(State.CompleteCount()>=1) Enter(Layer::Ending);
    }
    else if(target==1 || target==2)
    {
        JournalLeaf=JournalLeaf?0:target;
        JournalHover=INDEX_NONE;
        Note(330.f,.06f,.12f);
    }
    else if(target==0)
    {
        // 第一次翻开这一页先播前传：黑场、遮幅与字幕卡讲四位乐师怎样走到一起，之后才是翻页入岛。
        if(PrologueSeen)
        {
            BeginCutscene(ECutscene::Landing, 0, 1);
            return;
        }
        ProloguePending = true;
        Save();
        BeginCutscene(ECutscene::Prologue, 0, 1);
    }
}

FCursorReply SPaperboundBoard::OnCursorQuery(const FGeometry& g,const FPointerEvent& e) const
{
    if(MouseLook() && HasKeyboardFocus()) return FCursorReply::Cursor(EMouseCursor::None);
    const FVector2f point(BoardGeometry(g).AbsoluteToLocal(e.GetScreenSpacePosition()));
    if ((Screen == Layer::Walk && PointerMode && ExplorationIconAt(point) != EExplorationIcon::None) ||
        (Screen == Layer::Guide && Inside(point, GuideClose.X, GuideClose.Y, GuideClose.W, GuideClose.H)))
        return FCursorReply::Cursor(EMouseCursor::Hand);
    if(Screen==Layer::Journal && ClosingBook<0. && JournalTarget(point,PrologueSeen,JournalLeaf)!=INDEX_NONE)
        return FCursorReply::Cursor(EMouseCursor::Hand);
    return SLeafWidget::OnCursorQuery(g,e);
}

void SPaperboundBoard::OnMouseLeave(const FPointerEvent& e)
{
    HoveredIcon = EExplorationIcon::None;
    JournalHover=INDEX_NONE;
    SLeafWidget::OnMouseLeave(e);
}
