#if WITH_DEV_AUTOMATION_TESTS
#include "BookLayout.h"
#include "BremenTale.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/PlayerController.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "InputCoreTypes.h"
#include "Misc/AutomationTest.h"
#include "Misc/ScopeExit.h"
#include "PaperboundBoard.h"
#include "StoryInvestigations.h"
#include "PaperboundMode.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPaperboundJourneyTest, "Paperbound.Story.FullJourney",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext |
                                     EAutomationTestFlags::EngineFilter)
// 使用正式的鼠标、键盘、碰撞、存档与界面走完全章。测试存档与正式存档隔离。
bool FPaperboundJourneyTest::RunTest(const FString &)
{
    UWorld *world = nullptr;
    for (auto &ctx : GEngine->GetWorldContexts())
        if (ctx.World() && ctx.World()->IsGameWorld())
            world = ctx.World();
    if (!TestNotNull(TEXT("用 -game 运行实机场景"), world))
        return false;
    auto *mode = Cast<APaperboundMode>(world->GetAuthGameMode());
    if (!mode || !mode->Presentation())
        return false;
    auto b = StaticCastSharedPtr<SPaperboundBoard>(mode->Presentation());
    auto *stage = b->Stage.Get();
    if (!stage)
        return false;
    auto oldState = b->State;
    auto oldScreen = b->Screen;
    bool oldSave=b->HasSave, oldSound=b->Sound, oldPrologue=b->PrologueSeen;
    const auto oldPending=b->ProloguePending;
    const auto oldBookmarkScene=b->BookmarkScene;
    const auto oldBookmarkPosition=b->BookmarkPosition;
    const auto oldBookmarkYaw=b->BookmarkYaw;
    FString file = FPaths::CreateTempFilename(*FPaths::ProjectSavedDir(), TEXT("JourneyCheck"), TEXT(".ini"));
    TGuardValue<FString> guard(
        GGameUserSettingsIni, FConfigCacheIni::NormalizeConfigIniPath(FPaths::ConvertRelativePathToFull(file)));
    FConfigFile scratch;
    GConfig->SetFile(GGameUserSettingsIni, &scratch);
    ON_SCOPE_EXIT
    {
        GConfig->UnloadFile(GGameUserSettingsIni);
        IFileManager::Get().Delete(*file);
    };
    auto geometry = FGeometry::MakeRoot(FVector2f(1100, 619), FSlateLayoutTransform(1.1f, FVector2f(20, 33)));
    auto click = [&](FVector2f p) {
        auto absolute = BoardGeometry(geometry).LocalToAbsolute(p);
        FPointerEvent e(0, absolute, absolute, TSet<FKey>{EKeys::LeftMouseButton}, EKeys::LeftMouseButton, 0,
                        FModifierKeysState());
        b->OnMouseButtonDown(geometry, e);
    };
    auto key = [&](FKey k) {
        FKeyEvent e(k, FModifierKeysState(), 0, false, 0, 0);
        b->OnKeyDown(geometry, e);
        b->OnKeyUp(geometry, e);
    };
    auto simulate = [&](float dt, int count) {
        for (int i = 0; i < count; i++)
        {
            b->Tick(geometry, 0, dt);
            stage->Tick(dt);
            if(auto* skin=stage->HeroSkin())
            {
                skin->TickAnimation(dt,false);
                skin->RefreshBoneTransforms();
            }
            world->GetFirstPlayerController()->PlayerCameraManager->UpdateCamera(dt);
        }
    };
    auto interact = [&](int id, SPaperboundBoard::Layer expected) {
        if(b->MouseLook()) key(EKeys::Escape);
        world->GetFirstPlayerController()->PlayerCameraManager->UpdateCamera(0.f);
        auto pt = b->ScreenPos(id, geometry);
        if(id==b->GoalSpot())click({127,69});
        else if(pt.X>=29 && pt.X<=1078 && pt.Y>=112 && pt.Y<=558)click(pt);
        else
        {
            // 镜头外的可选调查不自动占用当前目标，让阿禾走到物件旁再用实际 E 键阅读。
            if(!stage->Walk.Route(stage->Approach(id)))return false;
            for(int i=0;i<4200 && !stage->Walk.Path.IsEmpty();++i)simulate(1.f/30,1);
            key(EKeys::E);
        }
        for(int i=0;i<4200 && b->Screen==SPaperboundBoard::Layer::Walk && b->Pending!=INDEX_NONE;++i)
            simulate(1.f/30,1);
        return TestTrue(FString::Printf(TEXT("第%d章任务%d目标%d应进入界面%d，实际%d，角色(%.0f, %.0f)，点击(%.0f, %.0f)"),
            b->State.scene,b->State.journey,id,int(expected),int(b->Screen),stage->Walk.Pos.X,stage->Walk.Pos.Y,pt.X,pt.Y), b->Screen == expected);
    };
    using L = SPaperboundBoard::Layer;
    auto read=[&](){
        for(int line=0;line<20 && b->Screen==L::Talk;++line)key(EKeys::SpaceBar);
        return b->Screen!=L::Talk;
    };
    // 已经写完的第一版没有中途选择；迁移后保留原题记、结局和选读新内容的资格。
    GConfig->SetString(TEXT("Paperbound.FirstEdition"),TEXT("Bookmark"),TEXT("1,1,2,3,2,3,1,3,2"),GGameUserSettingsIni);
    b->Load();
    if(!TestTrue(TEXT("第一版逐页保留题记及总书结局"),b->State.CompleteCount()==1 && b->State.ending==2 &&
        b->State.inscription[0]==2 && b->State.coda[0]==3 && b->State.branch[0]==0 && b->State.visited[0]==0 &&
        b->State.CanReadClue(0) && b->PrologueSeen))return false;
    b->State={};b->Load();
    if(!TestTrue(TEXT("已迁移书签可再次读取"),b->State.CompleteCount()==1 && b->State.CanReadClue(1)))return false;
    b->Open(0);
    const auto atticSpot=stage->Walk.Pos;
    b->Enter(L::Journal);click({PrologueTab.X+70,PrologueTab.Y+20});
    if(!TestTrue(TEXT("已读旧前传能用目录新题签重播"),b->PrologueSeen && b->Screen==L::Cutscene && b->CutsceneId==ECutscene::Prologue))return false;
    b->TickCutscene(3.);
    b->State={};b->Load();
    if(!TestTrue(TEXT("重读期间书签保留阁楼与已写的旧题记"),stage->Scene==1 && b->State.scene==0 && b->State.inscription[0]==2 && b->State.ending==2))return false;
    key(EKeys::Escape);
    if(!TestTrue(TEXT("跳过前传回到原阁楼位置和故事目录"),b->Screen==L::Journal && stage->Scene==0 && stage->Walk.Pos.Equals(atticSpot,1.)))return false;
    b->Open(1);b->Use(3);read();
    if(!TestTrue(TEXT("旧题记可主动补读调查，原选择及结局保留"),b->State.visited[0]==1 &&
        b->State.inscription[0]==2 && b->State.ending==2 && b->State.Stage()==3))return false;
    // 已完成的旧书签从窗边重演，仍保有原题记、结局和已收物件。
    stage->Walk.Pos=stage->Approach(11);
    b->Use(11);key(EKeys::Two);
    if(!TestTrue(TEXT("旧书签可另行重演且保留结局"),b->State.OnJourney() && b->State.journey==1 && b->State.ending==2 && b->State.inscription[0]==2))return false;
    b->State={};b->Load();
    if(!TestTrue(TEXT("重演独立保存下一步"),b->State.OnJourney() && b->State.journey==1))return false;
    // 上一版书签没有坐标；坏坐标也只能退回安全入口，任务、题记和结局都应保留。
    const FString oldFormat=TEXT("3,1,2,3,2,0,0,0,0,7,1,1,0,0,0,0,0,0,10");
    for(const bool brokenPose:{false,true})
    {
        const FString entry=brokenPose?TEXT("4")+oldFormat.Mid(1)+TEXT(",1,900000,900000,90"):oldFormat;
        GConfig->SetString(TEXT("Paperbound.FirstEdition"),TEXT("Bookmark"),*entry,GGameUserSettingsIni);
        b->Load();stage->Open(1);b->RestoreDen();
        const FVector2D spawn=stage->Walk.Pos;
        b->Enter(L::Cover);key(EKeys::Enter);
        if(!TestTrue(TEXT("旧书签及越界坐标都从安全入口继续原任务"),stage->Walk.Pos.Equals(spawn) &&
            b->State.journey==10 && b->State.inscription[0]==2 && b->State.ending==2))return false;
    }
    b->State = {};
    b->HasSave = false;
    b->PrologueSeen=false;
    b->Sound = false;
    stage->Open(0);
    b->Enter(L::Cover);
    // 同一路径在不同渲染帧率下共用固定步长，既要到点，也要真的停下来。
    for (float fps : {30.f, 60.f, 120.f})
    {
        stage->Open(0);
        stage->Walking = true;
        stage->Walk.Pos = {94, -127};
        if (!TestTrue(TEXT("可绕过书桌规划路线"), stage->Walk.Route({94, 125})))
            return false;
        for (int i = 0; i < fps * 5; i++)
        {
            stage->Tick(1 / fps);
            if (!TestTrue(TEXT("角色始终在可走地面"), stage->Walk.Clear(stage->Walk.Pos)))
                return false;
        }
        if (!TestTrue(TEXT("三种帧率均能准确停靠"),
                      (stage->Walk.Pos - FVector2D(94, 125)).Size() < 3 && stage->Walk.Velocity.Size() < 1))
            return false;
    }
    stage->Open(0);
    click({147, 486});
    if (!TestTrue(TEXT("翻开故事书先进入开场过场"), b->Screen == L::Cutscene))
        return false;
    key(EKeys::Escape);
    if (!TestTrue(TEXT("跳过开场过场后回到探索"), b->Screen == L::Walk))
        return false;
    key(EKeys::H);
    if (!TestTrue(TEXT("环视时 H 打开操作简介并释放鼠标"), b->Screen == L::Guide && !b->MouseLook()))
        return false;
    key(EKeys::Escape);
    if (!TestTrue(TEXT("收起简介恢复环视"), b->MouseLook())) return false;
    key(EKeys::Escape);
    click(ExplorationIconCenter(EExplorationIcon::Guide));
    click({GuidePage.X+100.f,GuidePage.Y+128.f});
    if (!TestTrue(TEXT("缩放窗口下点手柄打开简介，页内点击不触发场景"), b->Screen == L::Guide))
        return false;
    click({GuideClose.X+21.f,GuideClose.Y+21.f});
    if (!TestTrue(TEXT("点叉恢复原指针状态"), b->Screen == L::Walk && b->PointerMode)) return false;
    click(ExplorationIconCenter(EExplorationIcon::Sound));
    if (!TestTrue(TEXT("声音图标可切换声音状态"), b->Sound)) return false;
    key(EKeys::M);
    if (!TestFalse(TEXT("M 与声音图标操作同一状态"), b->Sound)) return false;
    click(ExplorationIconCenter(EExplorationIcon::Journal));
    if (!TestTrue(TEXT("书本图标打开故事书"), b->Screen == L::Journal)) return false;
    click({770,180});
    if(!TestTrue(TEXT("窗下插画打开本章记录"),b->JournalLeaf==1 && b->Screen==L::Journal))return false;
    click({782,516});key(EKeys::Three);
    if(!TestTrue(TEXT("翻回目录后可用键盘阅读城市记录"),b->JournalLeaf==2 && b->Screen==L::Journal))return false;
    key(EKeys::Escape);
    if(!TestTrue(TEXT("从记录返回目录保留任务现场"),b->JournalLeaf==0 && b->Screen==L::Journal && stage->Scene==0))return false;
    key(EKeys::J);
    simulate(1.f/60,32);
    if(!TestTrue(TEXT("收书后恢复此前的探索指针"),b->PointerMode))return false;
    if (!interact(1, L::Performance))
        return false;
    for(int i=0;i<120 && b->PerformanceAligning;++i)simulate(1.f/60,1);
    const double beforePauseKey=b->PerformanceElapsed;
    key(EKeys::P);
    simulate(1.f/60,8);
    if(!TestTrue(TEXT("演出不再有暂停：按 P 后表演继续推进"),b->Screen==L::Performance && b->PerformanceElapsed>beforePauseKey))return false;
    key(EKeys::Escape);
    if(!TestTrue(TEXT("跳过桌边翻页后进入选章"),b->Screen==L::Journal))return false;
    BookState inquiryPhoto, windowPhoto, bandPhoto, townPhoto, codaPhoto;
    for (int page : {1})
    {
        const auto card=JournalCard(page-1);
        click({card.X+card.W*.50f,card.Y+card.H*.50f});
        if (!TestTrue(TEXT("翻开磨坊页先进入入岛过场"), b->Screen == L::Cutscene))
            return false;
        b->TickCutscene(3.);
        b->SaveBeforeExit();
        b->State={};b->PrologueSeen=true;b->ProloguePending=false;b->Load();
        if(!TestTrue(TEXT("第一次前传中途退出保留阁楼书签及待播状态"),b->State.scene==0 && !b->PrologueSeen && b->ProloguePending))return false;
        stage->Open(0);b->Enter(L::Cover);key(EKeys::Enter);
        if(!TestTrue(TEXT("继续游戏重新进入未读前传"),b->Screen==L::Cutscene && b->CutsceneId==ECutscene::Prologue))return false;
        key(EKeys::Escape);
        b->Load();
        if(!TestTrue(TEXT("主动跳过前传在同一次保存中提交已读和登岛状态"),b->PrologueSeen && !b->ProloguePending && b->State.scene==1))return false;
        if (!TestEqual(TEXT("章节访问"), b->State.scene, page) || b->Screen != L::Walk)
            return false;
        if (!interact(0, L::Talk))
            return false;
        read();
        if(!TestEqual(TEXT("读取委托"),b->State.Stage(),1))return false;
        const int first=page==3?1:0,second=1-first;
        const int selected=page==2?2:1;
        if(!interact(first+3,L::Talk) || !read())return false;
        if(!TestEqual(TEXT("首个线索独立存档"),b->State.visited[page-1],1<<first))return false;
        b->State={};b->Load();
        if(!TestTrue(TEXT("从已读线索继续而非重置整页"),b->State.scene==page && b->GoalSpot()==3+second))return false;
        if(!interact(second+3,L::Talk) || !read() || !TestTrue(TEXT("先后交换仍解锁同一中途分支"),b->Screen==L::InquiryChoice))
            return false;
        b->State={};b->Load();b->Enter(L::Cover);key(EKeys::Enter);
        if(!TestTrue(TEXT("两条线索读完后退出，重开仍能选择"),b->Screen==L::InquiryChoice))return false;
        if(page==1)inquiryPhoto=b->State;
        key(selected==1?EKeys::One:EKeys::Two);
        b->State={};b->Load();
        if(!TestTrue(TEXT("中途选择单独持久化"),b->State.branch[page-1]==selected &&
            b->State.visited[page-1]==3 && !b->State.inscription[page-1]))return false;
        if(!interact(5,L::Talk))return false;
        const FString response=Investigation(page).ThirdLines[selected-1][0];
        if(!TestTrue(TEXT("第三处实际对白随已保存选择变化"),!b->Lines.IsEmpty() && response.StartsWith(b->Lines[0])))return false;
        if(!read() || !TestEqual(TEXT("三处调查都已读"),b->State.visited[page-1],7) || !interact(1,L::Puzzle))
            return false;
        int len = PagePuzzle::Length(page);
        click(PuzzlePoint(page, (PagePuzzle::Expected(page, 0) + 1) % len));
        if (!TestEqual(TEXT("错误操作保留进度"), b->Puzzle.progress, 0))
            return false;
        for (int j = 0; j < len; j++)
            click(PuzzlePoint(page, PagePuzzle::Expected(page, j)));
        if(!TestTrue(TEXT("最后一步先触发现场演出"),b->Screen==L::Performance && b->State.Stage()==1))return false;
        click({1015,587});
        if(!TestTrue(TEXT("篱边排练后去强盗屋后窗"),b->Screen==L::Walk && b->State.OnJourney() && b->GoalSpot()==11))return false;
        for(int step=0;step<BookState::HomeConcert;++step)
        {
            const auto& task=BremenBeat(step);
            if(b->Screen!=L::Tale && !interact(task.Spot,L::Tale))return false;
            if(step==2)windowPhoto=b->State;
            if(step==11)
            {
                bandPhoto=b->State;
                if(!TestNotNull(TEXT("广场谱例的原创插画已载入"),stage->Art(5)))return false;
            }
            if(step==12)townPhoto=b->State;
            if(step==0)
            {
                key(EKeys::One);
                if(!TestTrue(TEXT("错误的搭高次序给出线索且不推进"),b->State.journey==0 && !b->TaleHint.IsEmpty()))return false;
            }
            const int choice=FMath::Max(0,task.Correct);
            const auto r=TaleOption(choice);
            click({r.X+r.W*.5f,r.Y+r.H*.5f});
            if(!TestEqual(FString::Printf(TEXT("旅途第%d步只提交一次"),step+1),b->State.journey,step+1))return false;
            if(step+1==BookState::Fled)
            {
                if(!TestTrue(TEXT("齐鸣后留在现场观看强盗出逃"),b->Screen==L::Walk))return false;
                simulate(1.f/30,420);
            }
            if(b->Screen==L::Talk)read();
            if(step==9)
            {
                const FVector2D table=stage->Walk.Pos;
                stage->Walk.Yaw=-128.4;
                b->SaveBeforeExit();
                b->State={};b->Load();stage->Open(1);b->RestoreDen();b->Enter(L::Cover);key(EKeys::Enter);
                if(!TestTrue(TEXT("关闭再继续落在屋内长桌旁且保持转身方向"),stage->Walk.Pos.Equals(table,.2) &&
                    FMath::Abs(stage->Walk.Yaw+128.4)<.2 && stage->Walk.InDen))return false;
                if(!TestTrue(TEXT("续篇书签保留进城任务及已敞开的屋门"),b->State.journey==10 && stage->IsDenDoorOpen()))return false;
                key(EKeys::J);key(EKeys::R);
                if(!TestTrue(TEXT("续篇书签可按 R 独立重读前传"),b->Screen==L::Cutscene))return false;
                b->TickCutscene(3.);
                if(!TestTrue(TEXT("前传内独立还原四位伙伴的舞台"),!stage->IsDenDoorOpen() && b->State.journey==10))return false;
                b->TickCutscene(Cutscene(ECutscene::Prologue).Length+1.);
                if(!TestTrue(TEXT("自然播完回目录并恢复进城任务和屋门"),b->Screen==L::Journal && b->State.journey==10 && stage->IsDenDoorOpen()))return false;
                key(EKeys::J);simulate(1./60.,32);
            }
        }
        if(!interact(1,L::Performance))return false;
        click({1015,587});
        if(!TestTrue(TEXT("为家人合奏后进入章节收尾过场"),b->State.journey==BookState::FinaleReady && b->Screen==L::Cutscene))return false;
        key(EKeys::Escape);
        if(!TestTrue(TEXT("过场结束后进入章节收尾"),b->Screen==L::Coda))return false;
        if(page==1)
        {
            // 做了一步就离开；重开游戏后由原来的窗台重新开始，不提前写入收藏。
            key(EKeys::Two);click(CodaMark(0));key(EKeys::Escape);
            if(!TestTrue(TEXT("暂离收尾保留小游戏成果，尚无收藏"),b->Screen==L::Walk && b->State.Stage()==2 && !b->State.coda[0]))return false;
            b->State={};b->Load();stage->Open(b->State.scene);b->RestoreDen();b->Enter(L::Cover);key(EKeys::Enter);
            if(!interact(2,L::Coda) || !TestTrue(TEXT("重新进入收尾可重新选择做法"),b->CodaChoice==0 && b->CodaBeat==0))return false;
        }
        const int codaAnswer=page==1?2:1;
        if(page==1)codaPhoto=b->State;
        const auto option=CodaOption(codaAnswer-1);
        click({option.X+option.W*.5f,option.Y+option.H*.5f});
        if(!TestEqual(TEXT("点击正确的尾声选项"),b->CodaChoice,codaAnswer))return false;
        click(CodaMark(1));
        if(!TestEqual(TEXT("提前点击第二个动作不会推进"),b->CodaBeat,0))return false;
        click(CodaMark(0));click(CodaMark(0));
        if(!TestEqual(TEXT("当前落点只计一次"),b->CodaBeat,1))return false;
        click(CodaMark(1));key(EKeys::SpaceBar);
        if(!TestTrue(TEXT("完成三个动作后写入所选回应"),b->Screen==L::Talk && !b->Lines.IsEmpty() &&
            FString(Investigation(page).CodaReactions[codaAnswer-1]).StartsWith(b->Lines[0])))return false;
        if(!read() || !TestTrue(TEXT("完成收尾后可以题记"),b->State.coda[page-1]==codaAnswer && b->Screen==L::Walk))return false;
        BookState saved = b->State;
        b->State = {};
        b->Load();
        if (!TestEqual(TEXT("重新读取书签"), b->State.Stage(), saved.Stage()))
            return false;
        if (!interact(2, L::Choice))
            return false;
        click({page % 2 ? 701.f : 365.f, 425});
        read();
        if (!TestTrue(TEXT("页边题记只写一次，自动回到目录"), b->State.Stage() == 3 && b->Screen == L::Journal))
            return false;
        click({card.X+card.W*.50f,card.Y+card.H*.50f});
        key(EKeys::Escape);
        if(!TestTrue(TEXT("回读书页可重见本章选中的回响"),b->Screen==L::Talk && b->Lines.Contains(Investigation(page).Echoes[selected-1])))return false;
        read();key(EKeys::J);
    }
    key(EKeys::Four);
    if (!TestTrue(TEXT("磨坊页完成后装订"), b->Screen == L::Ending))
        return false;
    key(EKeys::Two);
    if (!TestEqual(TEXT("保存所选结局"), b->State.ending, 2))
        return false;
    b->State = {};
    b->Load();
    if (!TestTrue(TEXT("重进后保留题记及结局"), b->State.CompleteCount() == 1 && b->State.ending == 2))
        return false;
    b->Open(0);
    // 从真正走完的三章回到阁楼；核对猫爪的灰、窗沿鞋跟和白石纹各自对应刚选的做法。
    b->Target(0);
    for(int i=0;i<600 && b->Pending!=INDEX_NONE;++i)simulate(1.f/30,1);
    // 只完成磨坊一页时，窗边是「猫爪收藏」加「祖母红线」两行。
    if(!TestTrue(FString::Printf(TEXT("沿正式路线可到窗边查看猫爪收藏与祖母的红线（界面%d 收藏%d 行数%d）"),
        int(b->Screen),b->AtticMementoMask(),b->Lines.Num()),b->Screen==L::Talk &&
        b->AtticMementoMask()==1 && b->Lines.Num()==2 && b->Lines[0].Contains(TEXT("猫爪")) &&
        b->Lines[1].Contains(TEXT("红线"))))return false;
    const BookState atticPhoto=b->State;
    read();
    b->State.stage[0] = 42;
    b->State.Validate();
    if (!TestTrue(TEXT("异常进度不会产生结局"), b->State.ending == 0))
        return false;
    // 用已通过验证的真实游戏场景渲染各章截图；只在开发自动化中触发。
    FString dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Review"));
    IFileManager::Get().MakeDirectory(*dir, true);
    // 使用本趟实际产生的三份书签恢复画面。-UserDir 隔离测试存档，取景图固定交付到项目 Saved。
    const FString storyPhotos=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Saved/Review/IslandRevision"));
    IFileManager::Get().MakeDirectory(*storyPhotos,true);
    auto photograph=[this,storyPhotos](const TCHAR* name)
    {
        const FString file=storyPhotos/FString(name);
        AddCommand(new FWaitLatentCommand(.65f));
        AddCommand(new FFunctionLatentCommand([file](){FScreenshotRequest::RequestScreenshot(file,true,false);return true;}));
        AddCommand(new FWaitLatentCommand(.65f));
    };
    AddCommand(new FFunctionLatentCommand([b,inquiryPhoto](){
        b->State=inquiryPhoto;b->Stage->Open(inquiryPhoto.scene);b->Stage->Walk.Pos=b->Stage->Approach(4);
        b->Enter(L::InquiryChoice);b->Turned=-100;b->Toast.Empty();return true;
    }));
    photograph(TEXT("StoryInvestigationChoice.png"));
    auto captureTale = [&](BookState state,const TCHAR* fileName)
    {
        AddCommand(new FFunctionLatentCommand([b,state](){
            b->State=state;
            b->Stage->Open(1);
            b->RestoreDen();
            const int id=b->GoalSpot();
            b->Stage->Walk.Pos=b->Stage->Approach(id);
            b->Enter(L::Walk);
            b->Use(id);
            b->Toast.Empty();
            return true;
        }));
        photograph(fileName);
    };
    AddCommand(new FFunctionLatentCommand([b](){
        b->Enter(L::Journal);b->JournalHover=5;return true;
    }));
    photograph(TEXT("StoryJournalReplay.png"));
    captureTale(windowPhoto,TEXT("StoryDenWindowChoice.png"));
    captureTale(bandPhoto,TEXT("StoryBremenMarketBand.png"));
    captureTale(townPhoto,TEXT("StoryBremenMarket.png"));
    AddCommand(new FFunctionLatentCommand([b,codaPhoto](){
        b->State=codaPhoto;b->Stage->Walk.Pos=b->Stage->Approach(1);b->BeginChapterCoda();b->CodaInput(1);b->CodaInput(2);return true;
    }));
    photograph(TEXT("StoryCodaActions.png"));
    auto windowCamera=MakeShared<TWeakObjectPtr<ACameraActor>>();
    AddCommand(new FFunctionLatentCommand([b,atticPhoto,windowCamera,this](){
        b->State=atticPhoto;b->Stage->Open(0);b->Enter(L::Walk);b->Stage->Walk.Pos=b->Stage->Approach(0);
        b->Stage->LayOutMementos(b->AtticMementoMask());b->Use(0);
        if(!TestTrue(TEXT("阁楼取景前已打开收藏对白"),b->Screen==L::Talk && b->Lines.Num()==2))return true;
        // 让实物和最后一行红线同屏。直接翻到已测试的这句不会再次写入玩家书签。
        b->Line=b->Lines.Num()-1;
        auto* w=b->Stage->GetWorld();*windowCamera=w->SpawnActor<ACameraActor>();
        const FVector eye(30,-345,137),subject(167,-307,44);
        windowCamera->Get()->SetActorLocationAndRotation(eye,(subject-eye).Rotation());
        windowCamera->Get()->GetCameraComponent()->SetFieldOfView(42);
        w->GetFirstPlayerController()->SetViewTarget(windowCamera->Get());return true;
    }));
    photograph(TEXT("StoryAtticKeepsakes.png"));
    AddCommand(new FFunctionLatentCommand([b,windowCamera](){
        b->Stage->GetWorld()->GetFirstPlayerController()->SetViewTarget(b->Stage.Get());
        if(windowCamera->IsValid())windowCamera->Get()->Destroy();return true;
    }));
    for (int scene = 0; scene < 2; ++scene)
    {
        AddCommand(new FFunctionLatentCommand([b, scene]() {
            b->State = {};
            b->State.Visit(scene);
            b->Stage->Open(scene);
            b->Enter(L::Walk);
            b->Toast.Empty();
            b->Turned = -100;
            return true;
        }));
        AddCommand(new FWaitLatentCommand(1.0f));
        AddCommand(new FFunctionLatentCommand([dir, scene]() {
            FScreenshotRequest::RequestScreenshot(dir / FString::Printf(TEXT("Chapter%d.png"), scene), true,
                                                  false);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.5f));
        if (scene == 1)
        {
            AddCommand(new FFunctionLatentCommand([b]() { b->ToggleGuide(); return true; }));
            AddCommand(new FWaitLatentCommand(.3f));
            AddCommand(new FFunctionLatentCommand([dir]() {
                FScreenshotRequest::RequestScreenshot(dir/TEXT("MillControlsGuide.png"),true,false);
                return true;
            }));
            AddCommand(new FWaitLatentCommand(.4f));
        }
    }
    AddCommand(new FFunctionLatentCommand([b]() {
        b->State.Visit(1); b->Stage->Open(1); b->Enter(L::Walk);
        return true;
    }));
    AddCommand(new FWaitLatentCommand(2.f));
    for (FName view : {FName("StoryCamera"),FName("SideCamera"),FName("PlanCamera")})
    {
        AddCommand(new FFunctionLatentCommand([this,b,view]() {
            auto* w = b->Stage->GetWorld();
            for (TActorIterator<ACameraActor> it(w);it;++it)
                if (it->ActorHasTag(view)) { w->GetFirstPlayerController()->SetViewTarget(*it); return true; }
            AddError(FString::Printf(TEXT("Missing mill camera %s"),*view.ToString())); return true;
        }));
        AddCommand(new FWaitLatentCommand(.5f));
        AddCommand(new FFunctionLatentCommand([dir,view]() {
            FScreenshotRequest::RequestScreenshot(dir / (view.ToString()+TEXT(".png")),false,false);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.4f));
    }
    AddCommand(new FFunctionLatentCommand([b]() {
        b->Stage->GetWorld()->GetFirstPlayerController()->SetViewTarget(b->Stage.Get());
        return true;
    }));
    // 保留正面、斜侧、高机位的真实室内画面，离开测试时销毁临时相机。
    // 鞋匠铺与星空两页已从流程删除，室内取景只剩阁楼。
    for (int room : {0})
    {
        AddCommand(new FFunctionLatentCommand([this,b,room]() {
            b->State.Visit(room); b->Stage->Open(room);
            TArray<UStaticMeshComponent*> parts; b->Stage->GetComponents(parts);
            const FName asset(TEXT("SM_GrandmotherAttic"));
            TestTrue(TEXT("室内使用可编辑三维网格"),parts.ContainsByPredicate([asset](const UStaticMeshComponent* part){
                return part->GetStaticMesh() && part->GetStaticMesh()->GetFName()==asset;
            }));
            return true;
        }));
        auto camera=MakeShared<TWeakObjectPtr<ACameraActor>>();
        for(int angle=0;angle<3;++angle)
        {
            AddCommand(new FFunctionLatentCommand([b,camera,angle](){
                auto* world=b->Stage->GetWorld();
                if (!camera->IsValid()) *camera=world->SpawnActor<ACameraActor>();
                const FVector eyes[]={FVector(-800,0,236),FVector(-680,-95,212),FVector(-455,35,338)};
                const FRotator rotations[]={FRotator(-10,0,0),FRotator(-8,6,0),FRotator(-18,-2,0)};
                camera->Get()->SetActorLocationAndRotation(eyes[angle],rotations[angle]);
                camera->Get()->GetCameraComponent()->SetFieldOfView(58);
                world->GetFirstPlayerController()->SetViewTarget(camera->Get()); return true;
            }));
            AddCommand(new FWaitLatentCommand(.55f));
            AddCommand(new FFunctionLatentCommand([room,angle,dir](){
                FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("Room%dView%d.png"),room,angle),false,false);return true;
            }));
            AddCommand(new FWaitLatentCommand(.35f));
        }
        AddCommand(new FFunctionLatentCommand([b,camera](){
            b->Stage->GetWorld()->GetFirstPlayerController()->SetViewTarget(b->Stage.Get());
            if(camera->IsValid()) camera->Get()->Destroy();return true;
        }));
    }
    AddCommand(new FFunctionLatentCommand([b, oldState, oldScreen, oldSave, oldSound, oldPrologue,oldPending,oldBookmarkScene,oldBookmarkPosition,oldBookmarkYaw]() {
        b->State = oldState;
        b->Stage->Open(oldState.scene);
        b->Enter(oldScreen);
        b->HasSave = oldSave;
        b->Sound = oldSound;
        b->PrologueSeen=oldPrologue;
        b->ProloguePending=oldPending;
        b->BookmarkScene=oldBookmarkScene;
        b->BookmarkPosition=oldBookmarkPosition;
        b->BookmarkYaw=oldBookmarkYaw;
        return true;
    }));
    return true;
}
#endif
