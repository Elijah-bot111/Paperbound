#include "PaperboundBoard.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "StoryPages.h"

// 各手势使用阿禾蒙皮的播放进度作为时钟，取放工具、发声和触碰门闩与关键帧共用同一刻度。
void SPaperboundBoard::BeginPerformance(EStoryGesture gesture,Layer next)
{
    if(!Stage.IsValid() || Screen==Layer::Performance)return;
    Enter(Layer::Performance);
    PerformanceGesture=gesture;
    PerformanceNext=next;
    PerformanceElapsed=0.;
    PerformanceAligning=true;
    const double seconds[]={51/30.,63/30.,60/30.,63/30.,53/30.};
    PerformanceLength=seconds[static_cast<int>(gesture)];
    if(Stage->FaceInteraction(gesture==EStoryGesture::OpenGate?90.:0.,0.))StartPerformanceClip();
}

void SPaperboundBoard::StartPerformanceClip()
{
    PerformanceAligning=false;
    const auto gesture=PerformanceGesture;
    FVector contact;
    if(gesture==EStoryGesture::TurnPage)contact=Stage->StoryPageContact();
    else if(gesture==EStoryGesture::OpenGate)contact=Stage->GardenLatchContact();
    else contact=Stage->PrepareStoryHandProps(gesture);
    if(!Stage->PlayStoryGesture(gesture)){FinishPerformance();return;}
    if(gesture==EStoryGesture::TurnPage)Stage->PoseStoryPage(0.);
    else if(gesture==EStoryGesture::OpenGate)Stage->PoseGardenGate(0.);
    else Stage->PoseStoryHandProps(gesture,0.);
    Stage->StartStoryCamera(gesture,contact,PerformanceLength);
}

void SPaperboundBoard::TickPerformance(double dt)
{
    if(!Stage.IsValid())return;
    if(PerformanceAligning)
    {
        if(Stage->FaceInteraction(PerformanceGesture==EStoryGesture::OpenGate?90.:0.,dt))StartPerformanceClip();
        return;
    }
    auto* skin=Stage->HeroSkin();
    auto* playback=skin?skin->GetSingleNodeInstance():nullptr;
    if(!Stage->IsStoryGesturePlaying() || !playback){FinishPerformance();return;}
    const double time=FMath::Clamp(double(playback->GetCurrentTime()),PerformanceElapsed,PerformanceLength);
    const double previous=PerformanceElapsed;PerformanceElapsed=time;
    if(PerformanceGesture==EStoryGesture::TurnPage)Stage->PoseStoryPage(time);
    else if(PerformanceGesture==EStoryGesture::OpenGate)Stage->PoseGardenGate(time);
    else Stage->PoseStoryHandProps(PerformanceGesture,time);
    if(PerformanceGesture==EStoryGesture::PlayTune)
    {
        static constexpr double hits[]={23/30.,36/30.,50/30.};
        static constexpr float notes[]={329.63f,392.f,523.25f};
        for(int i=0;i<3;++i)if(previous<hits[i] && time>=hits[i])Note(notes[i],.23f,.29f);
    }
    if(time>=PerformanceLength-.001)FinishPerformance();
}

void SPaperboundBoard::FinishPerformance()
{
    if(Screen!=Layer::Performance || !Stage.IsValid())return;
    PerformanceElapsed=PerformanceLength;
    if(PerformanceGesture==EStoryGesture::OpenGate)Stage->PoseGardenGate(PerformanceLength);
    else if(PerformanceGesture==EStoryGesture::TurnPage)Stage->PoseStoryPage(PerformanceLength);
    if(PerformanceNext==Layer::Coda && State.OnJourney() && State.journey==BookState::HomeConcert)
    {
        State.journey=BookState::FinaleReady;
        Save();
        if(State.Stage()==3)
            Speak(TEXT("阿禾"),{TEXT("曲子收了，猫还靠在灶边打着拍子。原来再走一遍，也能带回一支新歌。"),Page(1).memories[State.inscription[0]-1]});
        else BeginCutscene(ECutscene::ChapterEnd,1);
        return;
    }
    if(PerformanceNext==Layer::Talk)
    {
        // 正常结束和主动跳过在这里统一提交，随后才显示结果对白，重复输入不会多推进一步。
        if(!State.FinishStep(1)){Enter(Layer::Walk);return;}
        Save();
        if(PerformanceGesture==EStoryGesture::PlayTune && State.scene==1)
        {
            // 排练结束后跟着线索找窗户；机关和写题记都要等真正的家人音乐会完成。
            Stage->Reflect(State.Stage(), State.inscription[State.scene-1]);
            Enter(Layer::Walk);
            Notify(TEXT("四个声音齐了。去林中那扇亮着灯的窗，看看里面住着谁。"));
            return;
        }
        const auto& page=Page(State.scene);
        Speak(TEXT("阿禾"),{page.after[0],page.after[1]},After::PuzzleAfter);
    }
    else Enter(PerformanceNext);
}

