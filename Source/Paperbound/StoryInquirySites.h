#pragma once

#include "CoreMinimal.h"
#include "DenLayout.h"

class APaperStage;
class USceneComponent;

// 标记投在可见物件上方。停点在物件旁留出人物转身和走近的空间。
struct FStoryInquirySite
{
    FVector Mark;
    FVector2D Stop;
};

inline const FStoryInquirySite& InquirySite(int Scene, int LocalIndex)
{
    static const FStoryInquirySite Sites[3][3]={
        {{{-1182,1924,259.5},{-1145,1866}},{{2128,1231,350.9},{2063,1269}},{{689,-777,131.4},{610,-779}}},
        {{{-68,-230,50},{-110,-180}},{{138,-22,72},{94,-70}},{{222,238,91},{157,238}}},
        {{{-25,-220,48},{-86,-190}},{{74,132,82},{18,132}},{{220,163,97},{150,153}}}
    };
    check(Scene>=1 && Scene<=3 && LocalIndex>=0 && LocalIndex<3);
    return Sites[Scene-1][LocalIndex];
}

// 厨房与屋外任务的标记按强盗屋自身坐标布置，和模型共用房屋锚点。
inline FStoryInquirySite DenTaleSite(int id)
{
    static const FStoryInquirySite local[]={
        {{0,-112,142},{119,-67}}, {{-39,185,110},{104,160}}, {{351,2,175},{347,3}},
        {{-166,0,167},{-220,87}}
    };
    const auto& site=local[id-8];
    return {Den::ToWorld(site.Mark),Den::ToWorld(site.Stop)};
}
void PlaceStoryInquiryProps(APaperStage& Stage,int Scene,TArray<TObjectPtr<USceneComponent>>& Parts);

