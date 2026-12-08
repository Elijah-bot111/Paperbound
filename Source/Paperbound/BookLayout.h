#pragma once
#include "CoreMinimal.h"
// 三种互动各有自己的布局；展示与输入共用中心点。
inline FVector2f PuzzlePoint(int page, int i)
{
    if (page == 2)
    {
        const FVector2f points[] = {{386, 332}, {613, 332}, {466, 393}, {699, 393}};
        return points[i];
    }
    if (page == 3)
    {
        const FVector2f points[] = {{543, 349}, {697, 317}, {389, 396}};
        return points[i];
    }
    return {337.f + 142 * i, 356.f};
}
struct FStoryPageHit { float X,Y,W,H; };
inline FStoryPageHit TaleOption(int index)
{
    return {231.f+(index%2)*330.f,357.f+(index/2)*56.f,311.f,48.f};
}
enum class EExplorationIcon { None, Sound, Journal, Guide };

// 图形、提示及鼠标热区共用设计坐标，适配带留边的窗口。
inline FVector2f ExplorationIconCenter(EExplorationIcon icon)
{
    switch (icon)
    {
    case EExplorationIcon::Sound: return {1009, 39};
    case EExplorationIcon::Journal: return {1057, 39};
    case EExplorationIcon::Guide: return {43, 577};
    default: return {-1000, -1000};
    }
}
inline EExplorationIcon ExplorationIconAt(FVector2f point)
{
    for (const auto icon : {EExplorationIcon::Sound, EExplorationIcon::Journal, EExplorationIcon::Guide})
    {
        const FVector2f offset = point - ExplorationIconCenter(icon);
        if (FMath::Abs(offset.X) < 22.f && FMath::Abs(offset.Y) < 22.f) return icon;
    }
    return EExplorationIcon::None;
}
inline constexpr FStoryPageHit GuidePage{294, 143, 512, 331};
inline constexpr FStoryPageHit GuideClose{755, 153, 43, 43};
inline FStoryPageHit JournalCard(int page)
{
    const FStoryPageHit bounds[]={{56,85,532,448},{601,35,366,231},{601,267,366,216}};
    return bounds[FMath::Clamp(page,0,2)];
}

// 热区沿原画覆盖插画与题签。阁楼入口在左下，与磨坊插画的下沿有局部重叠，优先响应。
inline constexpr FStoryPageHit PrologueTab{415,505,145,40};
inline int JournalTarget(FVector2f p,bool canReplay=false,int leaf=0)
{
    auto within=[p](float x,float y,float w,float h){return p.X>=x && p.Y>=y && p.X<x+w && p.Y<y+h;};
    if(canReplay && within(PrologueTab.X,PrologueTab.Y,PrologueTab.W,PrologueTab.H))return 5;
    if(within(38,493,218,78)) return 3;
    if(within(972,246,128,233)) return 4;
    if(leaf && within(592,31,379,525)) return leaf;
    for(int i=0;i<3;++i)
    {
        const auto rect=JournalCard(i);
        if(within(rect.X,rect.Y,rect.W,rect.H)) return i;
    }
    return INDEX_NONE;
}

inline FStoryPageHit CodaOption(int index)
{
    return {222.f+index*331.f,368.f,325.f,55.f};
}
inline FVector2f CodaMark(int step)
{
    return {342.f+step*207.f,305.f};
}
