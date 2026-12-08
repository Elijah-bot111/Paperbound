#include "PaperboundBoard.h"
#include "StoryInvestigations.h"
#include "StoryPages.h"
#include "BremenTale.h"

const TCHAR* SPaperboundBoard::SpotName(int id) const
{
    if(State.OnJourney() && id==GoalSpot())return State.journey==BookState::HomeConcert?TEXT("家人的音乐会"):BremenBeat(State.journey).Label;
    if(id==11 && State.Stage()==3 && !State.OnJourney())return TEXT("重读乐师之旅");
    if(id==7)return TEXT("推开门");
    if(id==6)return TEXT("推开院门");
    if(State.scene==0 && id==0 && AtticMementoMask()) return TEXT("窗边收藏");
    return id>=3 ? Investigation(State.scene).SpotNames[id-3] : Page(State.scene).spots[id];
}

bool SPaperboundBoard::ActiveSpot(int id) const
{
    if(State.OnJourney() && id==GoalSpot())return true;
    if(id==11 && State.scene==1 && State.Stage()==3 && !State.OnJourney())return true;
    if(id>=8)return false;
    if(id==7)return State.scene==1 && State.journey>=BookState::Fled && Stage.IsValid() && !Stage->IsDenDoorOpen();
    if(id==6)return State.scene==1 && Stage.IsValid() && Stage->CanPushGardenGate();
    // 鞋铺窗台和星岸灯架既是调查物又是题记位置。同一阶段只显示当前用途的书签。
    if(State.scene==1 && State.CanReadClue(2))
    {
        if(id==2 && State.Stage()!=2 && !(State.visited[State.scene-1]&4))return false;
        if(id==5 && (State.visited[State.scene-1]&4) && State.Stage()>=2)return false;
    }
    if(id>=0 && id<3)return true;
    return id>=3 && id<6 && State.scene==1 && State.CanReadClue(id-3);
}

int SPaperboundBoard::GoalSpot() const
{
    if(!State.scene)return 1;
    if(State.OnJourney())return State.journey==BookState::HomeConcert?1:BremenBeat(State.journey).Spot;
    if(State.Stage()==3)
    {
        for(int clue=0;clue<3;++clue)
            if(State.CanReadClue(clue) && !(State.visited[State.scene-1]&(1<<clue)))return clue+3;
        return 11;
    }
    if(State.Stage()!=1)return State.Stage();
    for(int clue=0;clue<3;++clue)
        if((State.visited[State.scene-1]&(1<<clue))==0)return clue+3;
    return 1;
}

// 同时定义键盘、指针和头顶书签的可交互范围，当前位置优先于屏幕上投影的远物。
int SPaperboundBoard::NearbySpot() const
{
    int best=INDEX_NONE;
    double distance=MAX_dbl;
    for(int id=0;id<=11;++id)
    {
        if(!ActiveSpot(id))continue;
        const double mark=FVector2D::Distance(Stage->Walk.Pos,FVector2D(Stage->LocationOf(id)));
        const double stop=FVector2D::Distance(Stage->Walk.Pos,Stage->Approach(id));
        if(mark>=94. && stop>=36.)continue;
        const double reach=FMath::Min(mark,stop)-(id==GoalSpot()?6.:0.);
        if(reach<distance){distance=reach;best=id;}
    }
    return best;
}

void SPaperboundBoard::InspectClue(int local)
{
    if(!State.CanReadClue(local))return;
    const auto& story=Investigation(State.scene);
    const int choice=State.branch[State.scene-1];
    if(local==2 && (State.visited[State.scene-1]&4))
    {
        Speak(story.Speakers[2],{story.Echoes[choice-1]});
        return;
    }
    const auto* lines=local==2?story.ThirdLines[choice-1]:story.ClueLines[local];
    Speak(story.Speakers[local],{lines[0],lines[1]},After::ReadClue);
}

