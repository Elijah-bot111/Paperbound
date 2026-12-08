#include "PaperboundBoard.h"
#include "StoryInvestigations.h"
#include "BremenTale.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWaveProcedural.h"

void SPaperboundBoard::BeginChapterCoda()
{
    if (State.scene<1 || State.scene>3 || State.Stage()!=2 || State.coda[State.scene-1] || State.OnJourney()) return;
    CodaChoice=0;
    CodaBeat=0;
    Enter(Layer::Coda);
    SyncPointer();
}

// 0、1 选择演出或回礼的做法，2 代表亲手完成画面中当前一步。
void SPaperboundBoard::CodaInput(int input)
{
    if (Screen!=Layer::Coda || State.Stage()!=2 || State.coda[State.scene-1]) return;
    if (!CodaChoice)
    {
        if (input==0 || input==1)
        {
            CodaChoice=input+1;
            Note(349.f,.12f,.27f);
        }
        return;
    }
    if (input!=2) return;
    static constexpr float tones[][3]={{293.66f,392.f,493.88f},{329.63f,293.66f,392.f},{261.63f,392.f,523.25f}};
    Note(tones[State.scene-1][CodaBeat],.21f,.46f);
    if (++CodaBeat<3) return;
    const auto& tale=Investigation(State.scene);
    State.coda[State.scene-1]=CodaChoice;
    Save();
    Speak(TEXT("阿禾"),{tale.CodaReactions[CodaChoice-1]});
}


// 每章真正完成尾声后，带回的实物会出现在阁楼。历史书签不会凭空获得物件。
int SPaperboundBoard::AtticMementoMask() const
{
    int mask=0;
    for(int i=0;i<3;i++)
        if(State.coda[i]==1 || State.coda[i]==2)mask|=1<<i;
    return mask;
}
void SPaperboundBoard::ReadWindowKeepsakes()
{
    TArray<FString> lines;
    const TCHAR* receipts[3][2]={
        {TEXT("曲谱背面有颗干面团。抠掉它，碗沿那一声“叮”好像又响起来了。"),TEXT("谱子中间空了一拍。猫爪按过的地方，有一小圈擦不净的灰。")},
        {TEXT("小鞋样的后跟沾着窗灰，前掌却干干净净。它真的在窗沿踮起过脚。"),TEXT("纸样上压出五个很浅的指头印。我把手放上去，比它大了整整一圈。")},
        {TEXT("灯纸上的白石纹一侧深、一侧浅。我把纸对着窗，那个弯道一下就认出来了。"),TEXT("篮沿碰出的三个圆印落在灯纸上。我在窗台叩了两下，把第三下留给路上的人。")}
    };
    for(int i=0;i<3;i++)
        if(State.coda[i]==1 || State.coda[i]==2)lines.Add(receipts[i][State.coda[i]-1]);
    if(AtticMementoMask()==1)lines.Add(TEXT("我把它们用书脊上的红线松松系好。打到第二个结，我忽然认出了祖母手指停下来的地方。"));
    Speak(TEXT("阿禾"),MoveTemp(lines));
}

void SPaperboundBoard::RestoreDen()
{
    if(Stage.IsValid() && State.scene==1 && State.journey>=BookState::Fled)
    {
        Stage->SetDenStoryState(2);
        Stage->SetDenWatchBeat(State.journey);
    }
}
// 广场谱例以同一个时钟合成铜管长音与鼓点；静音时谜面也写出音色和拍型。
void SPaperboundBoard::PlayMarketPhrase()
{
    if(!Sound || !Stage.IsValid() || !Stage->GetWorld()->AllowAudioPlayback() || (MarketVoice.IsValid() && MarketVoice->IsPlaying()))return;
    constexpr int rate=22050;
    constexpr double bar=2.0, release=.25;
    TArray<int16> samples;
    samples.SetNumUninitialized(int((bar+release)*rate));
    for(int i=0;i<samples.Num();++i)
    {
        const double t=double(i)/rate;
        const double attack=FMath::Min(1.,t/.11);
        const double envelope=attack*FMath::Clamp((bar-t)/.18,0.,1.);
        const double phase=2.*PI*(t<=1. ? 196.*t : 196.+246.94*(t-1.));
        const double horn=envelope*(.55*FMath::Sin(phase)+.21*FMath::Sin(2.*phase)+.12*FMath::Sin(3.*phase));
        const double drumTime=t-FMath::Min(3.,double(FMath::FloorToInt(t/.5)))*.5;
        const double drum=FMath::Exp(-13.*drumTime)*FMath::Min(1.,drumTime/.005)*
            FMath::Sin(2.*PI*(62.*drumTime+1.2*(1.-FMath::Exp(-20.*drumTime))));
        samples[i]=int16(11000.*horn+13000.*drum);
    }
    auto* wave=NewObject<USoundWaveProcedural>();
    wave->SetSampleRate(rate);
    wave->NumChannels=1;
    wave->Duration=bar+release;
    wave->bLooping=false;
    wave->QueueAudio(reinterpret_cast<const uint8*>(samples.GetData()),samples.Num()*sizeof(int16));
    if(auto* voice=UGameplayStatics::SpawnSound2D(Stage.Get(),wave,.48f))
    {
        MarketVoice=voice;
        voice->StopDelayed(wave->Duration);
    }
}
void SPaperboundBoard::BeginTale()
{
    TaleHint.Empty();
    Enter(Layer::Tale);
    if(State.journey==11 || State.journey==12)PlayMarketPhrase();
    SyncPointer();
}
void SPaperboundBoard::AnswerTale(int option)
{
    if(Screen!=Layer::Tale || !State.OnJourney() || State.journey>=BookState::HomeConcert)return;
    const auto& beat=BremenBeat(State.journey);
    if(option<0 || option>=4 || !beat.Options[option])return;
    if(beat.Correct>=0 && option!=beat.Correct)
    {
        TaleHint=beat.Hint;
        Note(220.f,.09f,.20f);
        return;
    }
    ++State.journey;
    Save();
    if(State.journey==BookState::Fled)
    {
        Enter(Layer::Walk);
        Stage->SetDenStoryState(1);
        Stage->SetDenWatchBeat(State.journey);
        return;
    }
    if(State.journey>BookState::Fled)Stage->SetDenWatchBeat(State.journey);
    if(State.journey<BookState::HomeConcert && BremenBeat(State.journey).Spot==beat.Spot)
    {
        TaleHint=beat.Result;
        Note(392.f,.1f,.22f);
        return;
    }
    Speak(TEXT("旅途手记"),{beat.Result});
}
