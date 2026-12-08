#include "PaperStage.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "Sound/SoundWave.h"
#include "StoryCutscene.h"

// 两路音频组件交替使用，旧轨淡出的同时新轨淡入，任何切换都不会出现硬切。
void APaperStage::PlayMusic(int track, float fade)
{
    static const TCHAR *names[] = {TEXT("M_Title"), TEXT("M_Attic"), TEXT("M_Mill"), TEXT("M_Ending")};
    if (!MusicA || !MusicB || track == MusicTrack || track < 0 || track > 3)
        return;
    // 资产还没导入时保持上一条轨，等它出现再切，避免阁楼或磨坊整段无声。
    USoundWave *wave = LoadObject<USoundWave>(
        nullptr, *FString::Printf(TEXT("/Game/Audio/Music/%s.%s"), names[track], names[track]));
    if (!wave)
        return;
    wave->bLooping = true;
    UAudioComponent *next = MusicCurrent == MusicA ? MusicB : MusicA;
    if (MusicCurrent && MusicCurrent->IsPlaying())
        MusicCurrent->FadeOut(fade, 0.f);
    MusicCurrent = next;
    MusicTrack = track;
    if (!MusicEnabled || !GetWorld() || !GetWorld()->AllowAudioPlayback())
    {
        next->Stop();
        return;
    }
    next->SetSound(wave);
    next->SetVolumeMultiplier(MusicVolume * SpeechBedLevel);
    next->FadeIn(fade, MusicVolume);
}

void APaperStage::SetMusicEnabled(bool on)
{
    if (MusicEnabled == on)
        return;
    MusicEnabled = on;
    if (!on && IsValid(ConcertVoice)) ConcertVoice->Stop();
    if (!on) StopStoryVoice();
    if (!MusicCurrent)
        return;
    if (!on)
    {
        if (MusicCurrent->IsPlaying())
            MusicCurrent->FadeOut(.4f, 0.f);
    }
    else if (MusicTrack != INDEX_NONE)
    {
        const int track = MusicTrack;
        MusicTrack = INDEX_NONE;
        PlayMusic(track, .6f);
    }
}

// 在过场切入时载入该场台词，开口时无需临时等磁盘；结局按实际题记选择录音。
void APaperStage::PrepareStoryVoices(ECutscene id, int ending)
{
    StopStoryVoice();
    StoryVoice->SetSound(nullptr);
    StoryVoiceClips.Reset();
    static const TCHAR *names[] = {TEXT("Opening"),TEXT("Landing"),TEXT("ChapterEnd"),TEXT("Ending"),TEXT("Prologue")};
    for (int i = 0; i < Cutscene(id).Captions.Num(); ++i)
    {
        const bool away = id == ECutscene::Ending && i == 0 && ending != 1;
        const FString name = FString::Printf(TEXT("VO_%s_%02d%s"), names[static_cast<int>(id)], i+1, away ? TEXT("_Away") : TEXT(""));
        StoryVoiceClips.Add(LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Audio/Voices/%s.%s"), *name, *name)));
    }
}

double APaperStage::StoryVoiceDuration(int line) const
{
    return StoryVoiceClips.IsValidIndex(line) && StoryVoiceClips[line] ? StoryVoiceClips[line]->Duration : 0.;
}

void APaperStage::PlayStoryVoice(int line, double startSeconds)
{
    if (!MusicEnabled || startSeconds >= StoryVoiceDuration(line) || !GetWorld()->AllowAudioPlayback()) return;
    StoryVoice->SetSound(StoryVoiceClips[line]);
    StoryVoice->SetVolumeMultiplier(.92f);
    StoryVoice->Play(static_cast<float>(FMath::Max(0., startSeconds)));
}

void APaperStage::StopStoryVoice()
{
    if (StoryVoice) StoryVoice->Stop();
}

// 台词起声时平滑收低配乐，换气与句末缓慢抬回，连续对话时避免音量忽大忽小。
void APaperStage::UpdateSpeechBed(float dt)
{
    const bool speaking = StoryVoice && StoryVoice->IsPlaying();
    const float target = speaking ? .55f : 1.f;
    if (SpeechBedLevel == target) return;
    SpeechBedLevel = FMath::FInterpConstantTo(SpeechBedLevel,target,dt,speaking ? 2.8f : .65f);
    if (MusicCurrent) MusicCurrent->SetVolumeMultiplier(MusicVolume * SpeechBedLevel);
}
