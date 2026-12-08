#include "BookLayout.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
#include "Internationalization/BreakIterator.h"
#include "PaperboundBoard.h"
#include "StoryPages.h"
#include "BremenTale.h"
#include "StoryInvestigations.h"

namespace
{
constexpr uint32 Ink = 0x403a35, Soft = 0x786957, Dark = 0x3c3936, Sheet = 0xf7eddb, Edge = 0xd5bd94,
                 Tea = 0x82613d, Gold = 0xf1cb83, Cream = 0xfff0ce, Green = 0x566c59;
void Wash(BoardCanvas &c, float x, float y, float w, float h, uint32 rgb, float alpha)
{
    FLinearColor t = c.Color(rgb);
    t.A = alpha;
    FSlateDrawElement::MakeBox(c.Out, ++c.Layer,
                               c.G.ToPaintGeometry(FVector2f(w, h), FSlateLayoutTransform(FVector2f(x, y))),
                               c.White, ESlateDrawEffect::None, t);
}
// 同一幅祖母手记里取一块素纸。小花的墨线与暖色花瓣呼应书里的压花。
void Sprig(BoardCanvas& c,UTexture2D* book,float x,float y,float scale)
{
    if(!book) return;
    // 取获准原画标题旁的小红花，连同原来的水彩晕边印在任务纸页上。
    FSlateBrush b;b.SetResourceObject(book);
    b.SetUVRegion(FBox2f({.086f,.141f},{.154f,.204f}));
    FSlateDrawElement::MakeBox(c.Out,++c.Layer,c.G.ToPaintGeometry(FVector2f(37.f,20.f)*scale,
        FSlateLayoutTransform(FVector2f(x,y-17.f*scale))),&b,ESlateDrawEffect::None,FLinearColor::White);
}
void Paper(BoardCanvas &c, UTexture2D* illustration,float x,float y,float w,float h)
{
    const float cut=FMath::Min(7.f,h*.12f);
    c.Poly({{x+3,y+4},{x+w-2,y+3},{x+w+1,y+h-cut},{x+w-cut,y+h+2},{x+2,y+h+1}},0xb99a76);
    c.Poly({{x,y+1},{x+w-5,y},{x+w,y+4},{x+w-1,y+h-cut},{x+w-cut,y+h},{x,y+h-1}},Sheet);
    if(illustration)
    {
        FSlateBrush b;b.SetResourceObject(illustration);b.SetUVRegion(FBox2f({.630f,.886f},{.646f,.920f}));
        FSlateDrawElement::MakeBox(c.Out,++c.Layer,c.G.ToPaintGeometry(FVector2f(w-5,h-6),FSlateLayoutTransform(FVector2f(x+2,y+2))),&b,ESlateDrawEffect::None,FLinearColor(1,1,1,.72f));
    }
    c.Line({x+8,y+h-4},{x+w-13,y+h-5},0xd3b18c,.8f);
}
// 纸页边的织带向下垂，两条缝线给小尺寸书签留出清楚的轮廓。
void Ribbon(BoardCanvas &c,float x,float y,float h,uint32 color)
{
    c.Box(x,y,14,h-7,color);
    c.Poly({{x,y+h-7},{x+7,y+h-7},{x,y+h}},color);
    c.Poly({{x+7,y+h-7},{x+14,y+h-7},{x+14,y+h}},color);
    c.Line({x+3,y+2},{x+3,y+h-10},0xc19d76);
}
struct FPrintedParagraph
{
    FString Source;
    float Width=0, Height=0, Scale=0, Leading=0, LineHeight=0;
    int Requested=0, Size=0;
    TArray<FString> Lines;
};

// 以纸面的实际可用宽度取行，用中文断行规则保留闭引号、句号与前字的关系。
void ComposeParagraph(BoardCanvas& c, FPrintedParagraph& p)
{
    TArray<FString> sections;
    p.Source.ParseIntoArrayLines(sections,false);
    const auto breaks=FBreakIterator::CreateLineBreakIterator();
    for(p.Size=p.Requested;p.Size>0;--p.Size)
    {
        p.Lines.Reset();
        const auto font=BoardCanvas::Font(p.Size);
        p.LineHeight=c.Measure(TEXT("国Ag"),font).Y;
        for(const FString& section:sections)
        {
            if(section.IsEmpty()) {p.Lines.Add(FString());continue;}
            const FStringView full(section);
            breaks->SetStringRef(full);
            int start=0,lastFit=0,pause=0;
            for(int end=breaks->MoveToNext();end!=INDEX_NONE;end=breaks->MoveToNext())
            {
                while(c.Measure(full.Mid(start,end-start),font).X > p.Width-2.f)
                {
                    // 当前词比整行长时才拆到字素边界，避免切断组合字符。
                    int cut=pause>start ? pause : lastFit;
                    if(cut<=start)
                    {
                        const auto glyphs=FBreakIterator::CreateCharacterBoundaryIterator();
                        glyphs->SetStringRef(full.Mid(start,end-start));
                        for(int n=glyphs->MoveToNext();n!=INDEX_NONE;n=glyphs->MoveToNext())
                        {
                            if(cut>start && c.Measure(full.Mid(start,n),font).X>p.Width-2.f)break;
                            cut=start+n;
                        }
                    }
                    if(cut<=start)break;
                    p.Lines.Add(FString(full.Mid(start,cut-start)));
                    start=cut;
                    while(start<end && FChar::IsWhitespace(full[start])) ++start;
                    pause=0;
                    if(start==end)break;
                }
                if(end>start && FCString::Strchr(TEXT("。，！？；"),full[end-1]) &&
                    c.Measure(full.Mid(start,end-start),font).X>p.Width*.56f)pause=end;
                lastFit=end;
            }
            if(start<full.Len())p.Lines.Add(FString(full.RightChop(start)));
        }
        if(p.Lines.Num()*p.LineHeight+FMath::Max(0,p.Lines.Num()-1)*p.Leading<=p.Height || p.Size==1)break;
    }
}

void Paragraph(BoardCanvas& c,float x,float y,float width,float height,const FString& words,int size,uint32 ink,
               float leading=4.f,bool centered=false,float opacity=1.f,int outline=0)
{
    if(words.IsEmpty())return;
    // 面板每帧重画，只有换句、换窗或改变版心时才重新测量、断行。
    static TArray<FPrintedParagraph> recent;
    const float scale=c.G.GetAccumulatedLayoutTransform().GetScale();
    auto* p=recent.FindByPredicate([&](const FPrintedParagraph& q){
        return q.Source==words && q.Width==width && q.Height==height && q.Scale==scale && q.Requested==size && q.Leading==leading;
    });
    if(!p)
    {
        if(recent.Num()>=12)recent.RemoveAt(0);
        p=&recent.AddDefaulted_GetRef();
        p->Source=words;p->Width=width;p->Height=height;p->Scale=scale;p->Requested=size;p->Leading=leading;
        ComposeParagraph(c,*p);
    }
    const float step=p->LineHeight+leading;
    const float block=p->Lines.Num()*step-leading;
    const float first=y+p->LineHeight*.5f+(centered?(height-block)*.5f:0.f);
    for(int i=0;i<p->Lines.Num();++i)c.Text(centered?x+width*.5f:x,first+i*step,p->Lines[i],p->Size,ink,centered,false,opacity,outline);
}

void Button(BoardCanvas &c, float x, float y, float w, float h, const FString &word, bool dark = true)
{
    const auto ink=dark?Cream:Ink;
    if(dark) c.Poly({{x+7,y+5},{x+w-5,y+4},{x+w-10,y+h*.5f},{x+w-2,y+h-5},{x+2,y+h-4},{x+7,y+h*.5f}},0x55684f);
    else c.Line({x+w*.2f,y+h-8},{x+w*.8f,y+h-9},0xa37a55,1.f);
    Paragraph(c,x+15,y+5,w-30,h-10,word,14,ink,2.f,true);
}
void Stamp(BoardCanvas &c, float x, float y, uint32 col)
{
    c.Poly({{x - 6, y - 7}, {x + 6, y - 7}, {x + 6, y + 9}, {x, y + 5}, {x - 6, y + 9}}, col);
}
// 任务字直接印在场景上；仅字形有深墨细边，天空与树影都能透出来。
void TaskText(BoardCanvas& c, float x, float y, const FString& text, int size, uint32 ink)
{
    c.Text(x + .8f, y + 1.3f, text, size, 0x251f1a, false, false, .76f);
    c.Text(x, y, text, size, ink, false, false, 1.f, 1);
}

void FieldIcon(BoardCanvas& c, EExplorationIcon icon, bool highlighted, bool sound)
{
    const FVector2f center = ExplorationIconCenter(icon);
    const float x = center.X, y = center.Y;
    constexpr uint32 Brass = 0xd8b778, Ivory = 0xffefd0, Lacquer = 0x32463e, Rust = 0xc87958;
    c.Disc(x, y + 1.2f, 17.8f, 0x3d352b);
    c.Disc(x, y, 17.8f, highlighted ? 0xffe1a1 : Brass);
    c.Disc(x, y, 16.6f, highlighted ? 0x4c6555 : Lacquer);
    auto stroke = [&](float ax, float ay, float bx, float by, uint32 color, float width)
    {
        c.Line({x+ax,y+ay}, {x+bx,y+by}, color, width);
    };
    if (icon == EExplorationIcon::Sound)
    {
        c.Box(x-10,y-3,5,6,Ivory);
        c.Poly({{x-6,y-3},{x+.5f,y-8},{x+.5f,y+8},{x-6,y+3}}, Ivory);
        if (sound)
        {
            for (const float radius : {6.f, 10.f})
            {
                FVector2f previous=FVector2f::ZeroVector;
                for (int i = 0; i <= 6; ++i)
                {
                    const float angle = FMath::DegreesToRadians(-49.f + i*98.f/6.f);
                    const FVector2f next(x+.7f + radius*FMath::Cos(angle), y + radius*FMath::Sin(angle));
                    if (i) c.Line(previous,next,Ivory,1.5f);
                    previous=next;
                }
            }
        }
        else
        {
            stroke(4,-3,10,3,Brass,1.8f);
            stroke(10,-3,4,3,Brass,1.8f);
        }
    }
    else if (icon == EExplorationIcon::Journal)
    {
        // 摊开的书以中缝、两侧页缘和垂下的朱色书签识别。
        c.Poly({{x-11,y-7},{x-6,y-7.5f},{x-.9f,y-5},{x-.9f,y+8},{x-6,y+5.8f},{x-11,y+5.5f}}, Ivory);
        c.Poly({{x+.9f,y-5},{x+6,y-7.5f},{x+11,y-7},{x+11,y+5.5f},{x+6,y+5.8f},{x+.9f,y+8}}, Ivory);
        stroke(-7,-3,-3,-1.4f,0xac936f,1.f);
        stroke(3,-1.4f,7,-3,0xac936f,1.f);
        c.Poly({{x+6,y+1},{x+9,y+.4f},{x+9,y+8.5f},{x+6,y+6.6f}},Rust);
    }
    else
    {
        // 手柄的方向十字与两颗按键在小尺寸下仍可读。
        c.Poly({{x-8,y-6},{x+8,y-6},{x+10,y-4},{x+10,y+3},{x-10,y+3},{x-10,y-4}}, Ivory);
        c.Poly({{x-10,y-4},{x-4,y+3},{x-8,y+7},{x-11,y+7},{x-13,y+4}}, Ivory);
        c.Poly({{x+10,y-4},{x+13,y+4},{x+11,y+7},{x+8,y+7},{x+4,y+3}}, Ivory);
        stroke(-8,-1,-2,-1,Lacquer,2.f);
        stroke(-5,-4,-5,2,Lacquer,2.f);
        c.Disc(x+5,y+.7f,1.35f,Rust);
        c.Disc(x+8,y-2.2f,1.35f,Lacquer);
    }
}

void ControlsPage(BoardCanvas& c, UTexture2D* art, bool island)
{
    Wash(c,0,0,1100,619,0x29261e,.43f);
    Paper(c,art,GuidePage.X,GuidePage.Y,GuidePage.W,GuidePage.H);
    Ribbon(c,320,GuidePage.Y+1,28,0x87916e);
    c.Text(349,182,TEXT("操作简介"),23,Ink);
    c.Line({748,202},{325,202},Edge,.9f);
    c.Line({771,171},{782,182},Tea,1.8f);
    c.Line({782,171},{771,182},Tea,1.8f);
    auto control = [&](float x, float y, const TCHAR* key, const TCHAR* action)
    {
        c.Text(x,y,key,12,Green);
        c.Text(x+78,y,action,13,Ink);
    };
    control(331,232,TEXT("W A S D"),TEXT("走动"));
    control(331,263,TEXT("Shift"),TEXT("按住奔跑"));
    control(331,294,TEXT("鼠标移动"),TEXT("环视"));
    control(331,325,TEXT("滚轮"),TEXT("拉近或拉远"));
    control(331,356,TEXT("E"),TEXT("与身边事物互动"));
    control(560,232,TEXT("J"),TEXT("翻开故事书"));
    control(560,263,TEXT("M"),TEXT("开关声音"));
    control(560,294,TEXT("G"),TEXT("显隐任务提示"));
    control(560,325,TEXT("H / F1"),TEXT("开合操作简介"));
    if (island) control(560,356,TEXT("V"),TEXT("切换全岛视角"));
    c.Line({325,388},{774,388},Edge,.9f);
    c.Text(331,409,TEXT("Esc 切换指针，点地面走过去，点任务文字去找目标。"),12,Soft);
    c.Text(331,441,TEXT("按 Esc 或点右上角收起"),11,Tea);
}
} // namespace
// 在童话发生的地方完成最后一个动作。选择以后，三个落点依次在纸上留下痕迹。
void SPaperboundBoard::DrawChapterCoda(BoardCanvas& c) const
{
    const int scene=State.scene;
    if(scene<1 || scene>3)return;
    const auto& tale=Investigation(scene);
    const TCHAR* titles[]={TEXT("再来一遍吧"),TEXT("窗沿上的一双鞋"),TEXT("留给下一位夜行人")};
    const TCHAR* actions[3][2][3]={
        {{TEXT("举起木勺"),TEXT("轻敲碗沿"),TEXT("让蹄声接上")},{TEXT("抬起手"),TEXT("空出一拍"),TEXT("接住猫爪声")}},
        {{TEXT("扶住窗框"),TEXT("轻轻踮脚"),TEXT("听鞋底落下")},{TEXT("撑开鞋口"),TEXT("试着脱下"),TEXT("再穿回去")}},
        {{TEXT("找准石沿"),TEXT("旋向灯光"),TEXT("压稳白石")},{TEXT("隔岸叩两声"),TEXT("听对岸应声"),TEXT("答最后一声")}}
    };
    Wash(c,0,0,1100,619,0x252620,.27f);
    Paper(c,Stage->Art(4),191,123,718,366);
    Sprig(c,Stage->Art(4),215,163,.85f);
    c.Text(255,163,titles[scene-1],24,Ink);
    c.Line({220,189},{880,189},Edge,1.1f);
    if (!CodaChoice)
    {
        Paragraph(c,228,222,645,125,tale.CodaQuestion,16,Ink,7.f);
        for(int i=0;i<2;i++)
        {
            const auto hit=CodaOption(i);
            Button(c,hit.X,hit.Y,hit.W,hit.H,FString::Printf(TEXT("%d　%s"),i+1,tale.CodaAnswers[i]),i==0);
        }
        return;
    }
    Paragraph(c,229,209,644,54,tale.CodaAnswers[CodaChoice-1],17,Tea);
    const uint32 inks[]={0xa86a48,0x597768,0x596d83};
    const auto ink=inks[scene-1];
    // 返场留声部、鞋样留针孔、夜路留星灯。落点形状也可用于辨认进度。
    if(scene==1)
        for(int j=0;j<5;j++)c.Line({269,291.f+j*6},{833,291.f+j*6},Edge,1.f);
    else if(scene==2)
    {
        c.Line({266,328},{350,315},Edge,2);c.Line({350,315},{539,321},Edge,2);
        c.Line({539,321},{741,309},Edge,2);c.Line({741,309},{833,281},Edge,2);
    }
    else
    {
        for(int j=0;j<3;j++)
            for(int x=264;x<826;x+=14)
                c.Line({float(x),332.f+j*5+2.f*FMath::Sin(float(x)*.035f+j)},
                       {float(x+14),332.f+j*5+2.f*FMath::Sin(float(x+14)*.035f+j)},Edge,.9f);
    }
    for(int i=0;i<3;i++)
    {
        const auto at=CodaMark(i);
        const bool current=i==CodaBeat;
        const auto color=i<=CodaBeat?ink:Edge;
        if(current)
        {
            const float pulse=1.5f+1.5f*FMath::Sin(Clock*3.f);
            c.Disc(at.X,at.Y,19.f+pulse,0xe0c998);c.Disc(at.X,at.Y,16.f,Sheet);
        }
        if(scene==1)
        {
            c.Disc(at.X,at.Y,6.f,color);
            c.Line(at+FVector2f(5,1),at+FVector2f(5,-20),color,2.3f);
            c.Line(at+FVector2f(5,-20),at+FVector2f(12,-14),color,2.f);
        }
        else if(scene==2)
        {
            c.Disc(at.X,at.Y,5.8f,color);c.Disc(at.X,at.Y,2.4f,Sheet);
            if(i<CodaBeat)c.Line(at-FVector2f(17,-7),at+FVector2f(9,-6),0x9f5141,3);
        }
        else
        {
            c.Poly({at+FVector2f(0,-12),at+FVector2f(6,0),at+FVector2f(0,12),at-FVector2f(6,0)},color);
            if(i<CodaBeat)c.Disc(at.X,at.Y,2.5f,Cream);
        }
        c.Text(at.X,369,actions[scene-1][CodaChoice-1][i],current?16:13,color,true);
    }
    c.Text(550,440,TEXT("轻点亮起的记号，或按空格"),13,Soft,true);
}


int32 SPaperboundBoard::OnPaint(const FPaintArgs &, const FGeometry &g, const FSlateRect &,
                                FSlateWindowElementList &out, int32 l, const FWidgetStyle &, bool) const
{
    BoardCanvas c{BoardGeometry(g), out, l};
    Draw(c, g);
    return c.Layer;
}
// 只有需要玩家做决定时展开书页面板，探索时把主要空间留给世界和人物。
void SPaperboundBoard::Draw(BoardCanvas &c, const FGeometry &box) const
{
    if (!Stage.IsValid())
        return;
    if (Screen == Layer::Cutscene)
    {
        DrawCutscene(c);
        return;
    }
    const auto &p = Page(State.scene);
    if(Screen==Layer::Tale)
    {
        const auto& beat=BremenBeat(State.journey);
        Wash(c,0,0,1100,619,0x252620,.22f);
        const bool square=State.journey==11 || State.journey==12;
        const float textLeft=square ? 413.f : 231.f;
        if(square)
        {
            Paper(c,Stage->Art(4),136,107,828,393);
            if(auto* painting=Stage->Art(5))
            {
                FSlateBrush print;
                print.SetResourceObject(painting);
                c.Box(157,123,228,228,Edge);
                FSlateDrawElement::MakeBox(c.Out,++c.Layer,c.G.ToPaintGeometry(FVector2f(224,224),
                    FSlateLayoutTransform(FVector2f(159,125))),&print,ESlateDrawEffect::None,FLinearColor::White);
            }
        }
        else Paper(c,Stage->Art(4),195,121,710,379);
        Sprig(c,Stage->Art(4),textLeft-14,159,.8f);
        FString title=beat.Label;
        if(square)title.RemoveFromStart(TEXT("旅行页 · "));
        c.Text(textLeft+18,160,title,21,Ink);
        if(square)c.Text(712,155,TEXT("R 再听一遍"),12,Tea,true);
        c.Text(836,155,TEXT("收起"),12,Tea,true);
        c.Line({textLeft-6,188},{square?934.f:876.f,188},Edge,1.f);
        Paragraph(c,textLeft,205,square?514.f:640.f,square?91.f:78.f,beat.Prompt,16,Ink,4.f);
        if(State.journey>=10 && State.journey<=13)
        {
            // 折页上的行程记号随出发、进城和返乡改变位置。
            for(int i=0;i<3;++i)
            {
                const float step=square?175.f:220.f;
                const float x=(square?470.f:320.f)+step*i;
                if(i<2)c.Line({x+12,307},{x+step-12,307},Edge,1.5f);
                const int place=State.journey==10?0:(State.journey==13?1:2);
                c.Disc(x,307,place==i?6.f:3.f,place==i?Green:Tea);
                const TCHAR* labels[]={TEXT("林中小屋"),TEXT("西山"),TEXT("不来梅")};
                c.Text(x,327,labels[i],12,Soft,true);
            }
        }
        else if(State.journey<4)
        {
            const TCHAR* parts[]={TEXT("驴蹄"),TEXT("狗爪"),TEXT("猫须"),TEXT("鸡冠")};
            for(int i=0;i<4;++i)c.Text(303+158*i,303,i<State.journey?parts[i]:TEXT("·"),15,i<State.journey?Green:Edge,true);
        }
        for(int i=0;i<4 && beat.Options[i];++i)
        {
            const auto r=TaleOption(i);
            Button(c,r.X,r.Y,r.W,r.H,FString::Printf(TEXT("%d　%s"),i+1,beat.Options[i]),i%2==0);
        }
        if(!TaleHint.IsEmpty())Paragraph(c,228,466,647,24,TaleHint,12,Tea,1.f,true);
        return;
    }
    if(Screen==Layer::Performance)
    {
        TaskText(c,975,590,TEXT("Esc 跳过"),13,Cream);
        return;
    }
    if (Screen == Layer::Cover)
    {
        Wash(c, 0, 0, 1100, 619, 0x2c2930, .15);
        for (int i = 0; i < 64; i++)
            Wash(c, i * 9, 0, 9, 619, 0x2e2928, .79f * (1 - i / 64.f));
        Ribbon(c,58,222,33,0x9c624c);
        c.Text(58, 270, TEXT("阿禾的童话手记"), 14, Gold);
        c.Line({58, 295}, {223, 295}, Gold);
        c.Text(54, 344, TEXT("书页那头"), 45, Cream);
        c.Text(58, 410, TEXT("祖母的书里，还有人等着把话说完。"), 15, Cream);
        Button(c, 55, 461, 205, 53, HasSave ? TEXT("从书签继续") : TEXT("翻开故事书"));
        if (HasSave)
            c.Text(62, 546, TEXT("重新开始"), 13, Cream);
        return;
    }
    if (Screen == Layer::Walk)
    {
        const int current=GoalSpot();
        TaskText(c,28,37,State.scene==1?TEXT("不来梅的音乐家"):p.name,19,0xffedc9);
        if (Hints) TaskText(c,29,64,Goal(),13,0xfff8e6);
        const int near=NearbySpot();
        for (int i=0;i<=11;++i)
        {
            if(!ActiveSpot(i))continue;
            auto at = ScreenPos(i, box);
            if (at.X < 10 || at.X > 1090 || at.Y < 80 || at.Y > 565)
                continue;
            const bool unreadPair=i>=3 && i<=4 && State.Stage()==1 && !(State.visited[State.scene-1]&(1<<(i-3)));
            bool goal=current==i || unreadPair;
            if (goal)
            {
                const float bob = 2.5f * FMath::Sin(Clock * 2.2);
                Stamp(c, at.X, at.Y + bob, Gold);
            }
            else if (Hints || near == i)
            {
                c.Disc(at.X, at.Y, 4, Tea);
                c.Disc(at.X, at.Y, 2, Cream);
            }
            if ((goal && Hints) || near == i)
            {
                FString t=near==i ? FString(TEXT("E　"))+SpotName(i) : FString(SpotName(i));
                float w = t.Len() * 15.f + 23;
                Wash(c, at.X - w / 2, at.Y - 39, w, 25, Dark, .82);
                c.Text(at.X, at.Y - 27, t, 11, Cream, true);
            }
        }
        if (!Stage->Walk.Path.IsEmpty())
        {
            auto dest = Stage->Walk.Path.Last();
            auto *pc = Stage->GetWorld()->GetFirstPlayerController();
            FVector2D pt;
            int w, h;
            pc->GetViewportSize(w, h);
            if (w && h && pc->ProjectWorldLocationToScreen({dest.X, dest.Y, Stage->Walk.FloorZ(dest)+1.5}, pt, false))
            {
                auto sz = box.GetLocalSize();
                auto xy =
                    FVector2f(c.G.AbsoluteToLocal(box.LocalToAbsolute({pt.X * sz.X / w, pt.Y * sz.Y / h})));
                c.Disc(xy.X, xy.Y, 4, Gold);
            }
        }
        for (const auto icon : {EExplorationIcon::Sound, EExplorationIcon::Journal, EExplorationIcon::Guide})
            FieldIcon(c,icon,PointerMode && icon==HoveredIcon,Sound);
        if (PointerMode && HoveredIcon != EExplorationIcon::None)
        {
            if (HoveredIcon == EExplorationIcon::Guide) TaskText(c,70,577,TEXT("操作简介 · H"),12,Cream);
            else if (HoveredIcon == EExplorationIcon::Sound)
                TaskText(c,958,72,Sound ? TEXT("关闭声音 · M") : TEXT("开启声音 · M"),12,Cream);
            else TaskText(c,974,72,TEXT("翻开故事书 · J"),12,Cream);
        }
    }
    else if (Screen == Layer::Coda)
        DrawChapterCoda(c);
    else if (Screen == Layer::Guide)
        ControlsPage(c,Stage->Art(4),State.scene>=1);
    else if (Screen == Layer::Talk)
    {
        Paper(c, Stage->Art(4), 89, 456, 922, 132);
        Sprig(c,Stage->Art(4),91,489,.78f);
        FString voice=Speaker, words=Lines.IsValidIndex(Line)?Lines[Line]:FString();
        int split=INDEX_NONE;
        if(words.FindChar(TEXT('：'),split) && split>0 && split<=4)
        {
            const FString speaker=words.Left(split);
            if(speaker==TEXT("鞋匠") || speaker==TEXT("女孩") || speaker==TEXT("阿禾") || speaker==p.speaker)
            {voice=speaker;words.RightChopInline(split+1);}
        }
        c.Text(123, 484, voice, 17, Tea);
        c.Line({113, 504}, {980, 504}, Edge);
        if (Lines.IsValidIndex(Line))
            Paragraph(c,113,510,866,51,words,16,Ink,3.f);
        c.Text(943,574,FString::Printf(TEXT("%d / %d"),Line+1,Lines.Num()),12,Tea,true);
    }
    else if (Screen == Layer::Journal)
        PaintJournal(c);
    else if (Screen == Layer::Puzzle)
    {
        Wash(c, 0, 0, 1100, 619, 0x28232a, .35);
        Paper(c, Stage->Art(4), 222, 151, 656, 322);
        const TCHAR *titles[] = {TEXT(""), TEXT("给乐队起拍"), TEXT("替小鞋缝一圈边"), TEXT("给回家的人照路")};
        Sprig(c,Stage->Art(4),225,196,.64f);
        c.Text(252, 192, titles[State.scene], 24, Ink);
        c.Text(830, 187, TEXT("收起"), 12, Tea, true);
        const TCHAR *help[] = {TEXT(""), TEXT(""),
                               TEXT("从铜色标记处进针，顺着虚线穿到对面。"),
                               TEXT("先照脚边，再照树根，最后照向远岸。")};
        if(State.scene==1)
        {
            static const TCHAR* cues[]={
                TEXT("那袋麦子晚些时候得分两趟驮。让背上还带着麦香的伙伴先起拍。"),
                TEXT("猎狗临走还用鼻子蹭了蹭主人的旧靴。现在用它熟悉的爪子打鼓。"),
                TEXT("趁没人看见，猫轻轻翻出了后窗。听，它细细的夜曲接上来了。"),
                TEXT("公鸡逃过了礼拜天的汤锅，嗓子还好好的。请它领唱最后一声。")
            };
            c.Text(253,241,cues[FMath::Clamp(Puzzle.progress,0,3)],15,Soft);
        }
        else c.Text(253,241,help[State.scene],15,Soft);
        c.Line({252, 268}, {848, 268}, Edge);
        int len = PagePuzzle::Length(State.scene);
        if (State.scene != 1)
            for (int j = 0; j < len - 1; j++)
            {
                auto a = PuzzlePoint(State.scene, PagePuzzle::Expected(State.scene, j)),
                     b = PuzzlePoint(State.scene, PagePuzzle::Expected(State.scene, j + 1));
                for (int k = 0; k < 10; k++)
                    c.Line(a + (b - a) * (k / 10.f), a + (b - a) * ((k + .52f) / 10.f),
                           j < Puzzle.progress - 1 ? Green : Edge, j < Puzzle.progress - 1 ? 3 : 1);
            }
        const TCHAR *symbols[3][4] = {{TEXT("驴蹄"), TEXT("鸡鸣"), TEXT("狗鼓"), TEXT("猫夜曲")},
                                      {TEXT("针孔"), TEXT("针孔"), TEXT("针孔"), TEXT("收针")},
                                      {TEXT("树根"), TEXT("远岸"), TEXT("脚边"), TEXT("")}};
        for (int i = 0; i < len; ++i)
        {
            auto v = PuzzlePoint(State.scene, i);
            bool done = false;
            for (int j = 0; j < Puzzle.progress; j++)
                done |= PagePuzzle::Expected(State.scene, j) == i;
            bool guide = State.scene == 2 && i == PagePuzzle::Expected(2, Puzzle.progress);
            c.Disc(v.X, v.Y, 32, guide ? Tea : Edge);
            c.Disc(v.X, v.Y, 29, done ? Green : 0xfff5de);
            c.Text(v.X, v.Y, symbols[State.scene - 1][i], 13, done ? Cream : Ink, true);
            c.Text(v.X, v.Y + 45, FString::FromInt(i + 1), 10, Soft, true);
        }
        c.Text(779, 449, FString::Printf(TEXT("%d / %d"), Puzzle.progress, len), 12, Tea);
    }
    else if (Screen==Layer::InquiryChoice || Screen == Layer::Choice || Screen == Layer::Ending)
    {
        bool end = Screen == Layer::Ending, read = end && State.ending;
        const bool inquiry=Screen==Layer::InquiryChoice;
        Wash(c, 0, 0, 1100, 619, 0x342933, .4);
        Paper(c, Stage->Art(4), 209, 133, 682, 381);
        Sprig(c,Stage->Art(4),215,185,.70f);
        c.Text(244, 177, end ? TEXT("阁楼 · 最后一页") : p.name, 15, Tea);
        c.Text(244, 224,
               end ? (read ? TEXT("书页那头，有人应了。") : TEXT("把旅途手记装订成书")) : inquiry?TEXT("轮到阿禾了"):TEXT("写在页边"), 26,
               Ink);
        if (end)
        {
            for (int i = 0; i < 3; i++)
                if (State.inscription[i])
                    Paragraph(c,248,255+i*34,608,32,Page(i+1).memories[State.inscription[i]-1],15,Soft,2.f);
            if (read)
            {
                Paragraph(c,246,374,612,67,
                     State.ending == 1 ? TEXT("你把书放回窗边。入夜，有人轻轻敲门，问能不能读一页。")
                                       : TEXT("你将书装进包里。明天出门时，你也会为别人的故事停一停。"),
                     16,Ink,4.f);
                Button(c, 410, 453, 280, 44, TEXT("再翻翻故事书"));
            }
        }
        else
            Paragraph(c,244,273,612,110,inquiry?Investigation(State.scene).ChoiceQuestion:p.question,18,Soft,7.f);
        if (!read)
        {
            Button(c,245,402,297,55,end?TEXT("把书留在窗边"):inquiry?Investigation(State.scene).Choices[0]:p.choices[0]);
            Button(c,561,402,297,55,end?TEXT("带着书去旅行"):inquiry?Investigation(State.scene).Choices[1]:p.choices[1],false);
        }
    }
    else if (Screen == Layer::Reset)
    {
        Wash(c, 0, 0, 1100, 619, Dark, .45);
        Paper(c, Stage->Art(4), 283, 204, 534, 225);
        c.Text(324, 255, TEXT("从第一页重新读？"), 23, Ink);
        c.Text(324, 305, TEXT("重新开始会替换这本书里的进度和题记。"), 14, Soft);
        Button(c, 323, 352, 205, 54, TEXT("保留书签"));
        Button(c, 560, 352, 210, 54, TEXT("重新开始"), false);
    }
    if ((Screen == Layer::Walk || Screen == Layer::Puzzle) && Clock < ToastUntil && !Toast.IsEmpty())
    {
        float w = FMath::Clamp(Toast.Len() * 15.f + 40, 220.f, 740.f);
        Wash(c, (1100 - w) / 2, 525, w, 36, Dark, .91);
        c.Text(550, 543, Toast, 12, Cream, true);
    }
    if (Screen == Layer::Walk && Clock - Turned < .4)
    {
        float alpha = .48f * (1 - (Clock - Turned) / .4);
        Wash(c, 0, 0, 1100, 619, Sheet, alpha);
    }
    // 过场收尾时留下的遮罩在回到探索后继续淡出，切层不会黑场硬跳。
    if (Veil > 0.001)
        Wash(c, 0, 0, 1100, 619, VeilColor, float(Veil));
    DrawBars(c);
}

// 2.39 遮幅：上下两条黑边随过场滑入，结束后收回。
void SPaperboundBoard::DrawBars(BoardCanvas &c) const
{
    const float h = float(CutsceneBars) * 79.25f;
    if (h < .5f)
        return;
    c.Box(0, 0, 1100, h, 0x000000);
    c.Box(0, 618.75f - h, 1100, h, 0x000000);
}

// 字幕条与镜头共用过场主时钟；每句在自己的时间段里淡入淡出。遮幅片头把字幕压进下方黑边。
void SPaperboundBoard::DrawCutscene(BoardCanvas &c) const
{
    const FCutscene &cut = Cutscene(CutsceneId);
    const bool bars = CutsceneBars > .5;
    auto caption = [&](const FCutsceneCaption &line, bool inBars)
    {
        if (CutsceneTime < line.Start || CutsceneTime > line.End)
            return;
        const double fade = FMath::Clamp(FMath::Min((CutsceneTime - line.Start) / .28,
                                                     (line.End - CutsceneTime) / .28), 0., 1.);
        if (inBars)
        {
            c.Text(550, 556, FString(line.Speaker), 12, Gold, true, false, float(fade));
            Paragraph(c, 170, 568, 760, 30, ResolveCaption(line.Text), 17, Cream, 3.f, true, float(fade));
        }
        else
        {
            const bool narrated = FCString::Strcmp(line.Speaker, TEXT("旁白")) == 0;
            if (!narrated)
                Wash(c, 150, 508, 800, 78, 0x241f1c, .76f * float(fade));
            const int outline = narrated ? 1 : 0;
            c.Text(550, 531, FString(line.Speaker), 15, Gold, true, false, float(fade), outline);
            Paragraph(c, 170, 545, 760, 34, ResolveCaption(line.Text), 17, Cream, 3.f, true, float(fade), outline);
        }
    };
    if (!bars)
        for (const auto &line : cut.Captions)
            caption(line, false);
    if (CutsceneFade > 0.001)
        Wash(c, 0, 0, 1100, 619, CutsceneFadeColor, float(CutsceneFade));
    DrawBars(c);
    // 遮幅片头把字幕压进下方黑边，黑边必须先画；字幕卡压在黑场之上，片头黑场期间也看得见。
    if (bars)
        for (const auto &line : cut.Captions)
            caption(line, true);
    for (const auto &title : cut.Titles)
    {
        if (CutsceneTime < title.Start || CutsceneTime > title.End)
            continue;
        const double fade = FMath::Clamp(FMath::Min((CutsceneTime - title.Start) / .9,
                                                     (title.End - CutsceneTime) / .9), 0., 1.);
        c.Text(550, 284, FString(title.Line), 46, Cream, true, false, float(fade));
        Wash(c, 430, 326, 240, 1.5f, Gold, float(fade) * .8f);
        c.Text(550, 352, FString(title.Sub), 16, Gold, true, false, float(fade));
    }
    // 过场只留跳过：暂停按钮与快捷键已按要求取消。
    TaskText(c, 525, bars ? 22.f : 604.f, TEXT("Esc 跳过"), 13, Cream);
}
