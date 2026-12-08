#if WITH_DEV_AUTOMATION_TESTS
#include "PaperboundBoard.h"
#include "PaperboundMode.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#include "Sound/SoundSubmix.h"
#include "Sound/SoundWave.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FStoryVoicePlayback,"Paperbound.Story.VoicePlayback",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FStoryVoicePlayback::RunTest(const FString &)
{
    auto* world = AutomationCommon::GetAnyGameWorld();
    auto* mode = world ? world->GetAuthGameMode<APaperboundMode>() : nullptr;
    if (!mode || !mode->Presentation()) return false;
    auto board = StaticCastSharedPtr<SPaperboundBoard>(mode->Presentation());
    auto* stage = board->Stage.Get();
    if (!stage) return false;
    auto* device = world->AllowAudioPlayback() ? world->GetAudioDeviceRaw() : nullptr;
    TInlineComponentArray<UAudioComponent*> components(stage);
    UAudioComponent* voice = nullptr;
    for (auto* component : components)
        if (component->GetFName() == TEXT("StoryVoice")) voice = component;
    if (!TestNotNull(TEXT("独立的人声通道"), voice)) return false;
    const auto previousLayer = board->Screen;
    const bool previousSound = board->Sound;
    board->Sound = true;
    stage->SetMusicEnabled(true);
    int covered = 0;
    for (auto id : {ECutscene::Opening, ECutscene::Landing, ECutscene::ChapterEnd, ECutscene::Ending, ECutscene::Prologue})
    {
        stage->PrepareStoryVoices(id, 1);
        board->CutsceneId = id;
        for (int i = 0; i < Cutscene(id).Captions.Num(); ++i)
        {
            const auto &line = Cutscene(id).Captions[i];
            const auto duration = stage->StoryVoiceDuration(i);
            board->CutsceneTime = line.Start + .03;
            board->VoiceLine = INDEX_NONE;
            board->SyncCutsceneVoice();
            TestTrue(FString::Printf(TEXT("%s 第%d句有录音并留足收音时间"),Cutscene(id).Name,i+1),
                duration > .2 && duration <= (line.End-line.Start)/board->CutsceneSpeechRate()+.005);
            if (device)
                TestTrue(TEXT("到点播放该字幕的人声"),voice->GetSound()!=nullptr && voice->IsPlaying());
            ++covered;
        }
    }
    stage->PrepareStoryVoices(ECutscene::Ending, 2);
    TestTrue(TEXT("出发结局也有配音"),stage->StoryVoiceDuration(0)>.2);
    stage->PlayStoryVoice(0,0.);
    if (device)
        TestTrue(TEXT("出发结局选择独立的录音"),voice->GetSound() && voice->GetSound()->GetName().EndsWith(TEXT("_Away")));
    stage->SetMusicEnabled(false);
    TestFalse(TEXT("静音立即结束台词"),voice->IsPlaying());
    board->BeginCutscene(ECutscene::Opening,2);
    board->CutsceneTime = 1.1;
    stage->SetMusicEnabled(true);
    board->SyncCutsceneVoice();
    board->FinishCutscene();
    TestFalse(TEXT("跳过不会留下未读完的人声"),voice->IsPlaying());
    TestEqual(TEXT("所有字幕及分支"),covered+1,37);
    // 有音频设备时走一遍真实的开场，并从 UE 主混音导出试听，包含旁白和当前场景的配乐。
    if (!device)
    {
        board->Sound = previousSound;
        stage->SetMusicEnabled(previousSound);
        board->Enter(previousLayer);
        return true;
    }
    board->BeginCutscene(ECutscene::Opening,2);
    auto* mixer = &device->GetMainSubmixObject();
    mixer->StartRecordingOutput(world,10.f);
    auto mutedAt = MakeShared<double>(-1.);
    const double deadline = FPlatformTime::Seconds() + 35.;
    AddCommand(new FFunctionLatentCommand([=,this]()
    {
        const bool expired = FPlatformTime::Seconds() > deadline;
        if (!expired && board->CutsceneTime < 6.65) return false;
        const auto press = [&](FKey key)
        {
            board->OnKeyDown(FGeometry(), FKeyEvent(key,FModifierKeysState(),0,false,0,0));
        };
        if (*mutedAt < 0.)
        {
            const FString folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Review/Voice"));
            IFileManager::Get().MakeDirectory(*folder,true);
            mixer->StopRecordingOutput(world,EAudioRecordingExportType::WavFile,TEXT("阁楼开场_实机混音"),folder);
            TestFalse(TEXT("实播开场按时抵达阿禾的第一句"),expired);
            TestTrue(TEXT("人工操作前人声正在播放"),voice->IsPlaying());
            press(EKeys::M);
            TestFalse(TEXT("过场按 M 可静音"),voice->IsPlaying());
            *mutedAt = FPlatformTime::Seconds();
            return false;
        }
        if (FPlatformTime::Seconds() - *mutedAt < .35) return false;
        press(EKeys::M);
        TestTrue(TEXT("恢复时接上当前字幕"),voice->IsPlaying() && voice->GetSound() &&
            voice->GetSound()->GetName()==TEXT("VO_Opening_03"));
        press(EKeys::Escape);
        TestFalse(TEXT("玩家按 Esc 后不会串音"),voice->IsPlaying());
        if (!previousSound) board->ToggleSound();
        board->Enter(previousLayer);
        return true;
    }));
    return true;
}
#endif
