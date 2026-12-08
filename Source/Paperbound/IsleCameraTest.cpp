#if WITH_DEV_AUTOMATION_TESTS
#include "PaperboundBoard.h"
#include "BookLayout.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "ProceduralMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Texture2D.h"
#include "PaperboundMode.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FIsleCameraTest,"Paperbound.Island.BookAndOrbit",EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FIsleCameraTest::RunTest(const FString&)
{
    UWorld* world=AutomationCommon::GetAnyGameWorld();
    auto* mode=world ? Cast<APaperboundMode>(world->GetAuthGameMode()) : nullptr;
    if(!mode || !mode->Presentation()) return false;
    auto board=StaticCastSharedPtr<SPaperboundBoard>(mode->Presentation());
    auto* stage=board->Stage.Get(); if(!stage) return false;
    auto* camera=stage->FindComponentByClass<UCameraComponent>();
    const auto box=FGeometry::MakeRoot(FVector2f(1100,619),FSlateLayoutTransform());
    const bool stageTick=stage->IsActorTickEnabled();
    const bool heroTick=stage->HeroSkin() && stage->HeroSkin()->IsComponentTickEnabled();
    const auto oldState=board->State;const auto oldLayer=board->Screen;const bool oldSave=board->HasSave;
    board->State={};stage->Open(0);board->Enter(SPaperboundBoard::Layer::Walk);
    stage->Walk.Pos=stage->Approach(1);
    auto key=[&](FKey k){FKeyEvent e(k,FModifierKeysState(),0,false,0,0);board->OnKeyDown(box,e);board->OnKeyUp(box,e);};
    key(EKeys::E);
    if(!TestTrue(TEXT("阁楼书桌触发翻书动作"),board->Screen==SPaperboundBoard::Layer::Performance))return false;
    key(EKeys::Escape);
    if(!TestTrue(TEXT("阁楼书桌开启目录"),board->Screen==SPaperboundBoard::Layer::Journal)) return false;
    const auto* spread=stage->Art(4);
    if(!TestNotNull(TEXT("加载获确认的书页原画"),spread))return false;
    TestTrue(TEXT("保留书页原始像素"),spread->GetSizeX()==1672 && spread->GetSizeY()==941);
    TestEqual(TEXT("燕子搭扣覆盖整条绳尾"),JournalTarget({1061,437}),4);
    TestEqual(TEXT("左下门扉通向阁楼"),JournalTarget({162,542}),3);
    TestEqual(TEXT("缝线是已收好题记的记录区"),JournalTarget({817,532}),INDEX_NONE);
    for(auto viewport:{FVector2f(1280,720),FVector2f(1920,1080),FVector2f(1024,768),FVector2f(2520,1080)})
    {
        const auto scaled=BoardGeometry(FGeometry::MakeRoot(viewport,FSlateLayoutTransform()));
        for(auto pos:{FVector2f(350,318),FVector2f(760,160),FVector2f(778,372),FVector2f(124,551),FVector2f(1033,382)})
            TestEqual(TEXT("缩放后的画面与指针热区一致"),JournalTarget(FVector2f(scaled.AbsoluteToLocal(scaled.LocalToAbsolute(pos)))),JournalTarget(pos));
    }
    board->Click({1059,436},box);
    TestTrue(TEXT("合书绳触发闭合动画"),board->ClosingBook>=0.);
    key(EKeys::Two);
    for(int i=0;i<32;++i)board->Tick(box,0,1.f/60);
    TestTrue(TEXT("合书回到原场景并保持进度"),board->Screen==SPaperboundBoard::Layer::Walk && board->State.scene==0 && board->State.CompleteCount()==0);
    key(EKeys::J);
    key(EKeys::One);
    if(!TestTrue(TEXT("翻开第一张书页先进入入岛过场"),board->Screen==SPaperboundBoard::Layer::Cutscene)) return false;
    key(EKeys::Escape);
    if(!TestTrue(TEXT("从第一张书页抵达磨坊岛"),stage->Scene==1 && board->Screen==SPaperboundBoard::Layer::Walk)) return false;
    TestTrue(TEXT("探索默认使用无按键鼠标环视"),board->MouseLook());
    key(EKeys::Escape);TestFalse(TEXT("Esc 释放探索指针"),board->MouseLook());
    key(EKeys::Escape);TestTrue(TEXT("再次进入鼠标环视"),board->MouseLook());
    // 保留用户视角，移动方向则相对当前机位。整圈跨过 ±180 度时仍连续。
    // 在离屏测试中模拟系统已交付捕获；事件没有按下任何鼠标键。
    board->Orbiting=true;
    const FPointerEvent motion(0,FVector2D(100,70),FVector2D(60,70),TSet<FKey>{},EKeys::Invalid,0,FModifierKeysState());
    board->OnMouseMove(box,motion);board->Orbiting=false;
    stage->Aim(90.-40.*.23);for(int t=0;t<180;++t)stage->Tick(1.f/60);
    TestTrue(TEXT("转到角色侧面"),FMath::Abs(FMath::FindDeltaAngleDegrees(camera->GetComponentRotation().Yaw,90.))<1.);
    auto pace=stage->Walk;
    pace.Stop();pace.Pos={-510,-7};
    auto sprint=pace;
    FKeyEvent shift(EKeys::LeftShift,FModifierKeysState(),0,false,0,0);
    board->OnKeyDown(box,shift);sprint.Running=stage->Walk.Running;
    board->OnKeyUp(box,shift);
    TestTrue(TEXT("Shift 按下跑步，释放恢复步行"),sprint.Running&&!stage->Walk.Running);
    for(int t=0;t<45;++t){pace.Step(1./60.,{1,0});sprint.Step(1./60.,{1,0});}
    TestTrue(TEXT("相同时长内跑步比走路移动更远"),sprint.Pos.X>pace.Pos.X+40.);
    auto* sk=stage->HeroSkin();
    auto* playback=sk?sk->GetSingleNodeInstance():nullptr;
    auto* gaits=playback?Cast<UBlendSpace1D>(playback->GetCurrentAsset()):nullptr;
    TestTrue(TEXT("运行中的人物使用三段步态混合"),gaits && gaits->GetNumberOfBlendSamples()==3);
    const auto leaves=stage->GetComponentsByTag(UProceduralMeshComponent::StaticClass(),TEXT("CanopyLeaf"));
    if(TestTrue(TEXT("室外有树下落叶"),leaves.Num()>0)){
        auto* first=CastChecked<USceneComponent>(leaves[0]);
        const FVector beforeLeaf=first->GetRelativeLocation();
        for(int t=0;t<18;++t)stage->Tick(1.f/60);
        TestTrue(TEXT("叶子在同一场景内随时间飘动"),FVector::Dist(first->GetRelativeLocation(),beforeLeaf)>1.);
    }
    const auto oldPos=stage->Walk.Pos;stage->Axis={1,0};
    for(int t=0;t<30;++t) stage->Tick(1.f/60);
    TestTrue(TEXT("转镜头后向前键按观察方向移动"),stage->Walk.Pos.Y>oldPos.Y+32. && FMath::Abs(stage->Walk.Pos.X-oldPos.X)<4.);
    stage->Axis={0,0};stage->Walk.Stop();stage->Aim(100);
    for(int t=0;t<100;++t)stage->Tick(1.f/60);
    TestTrue(TEXT("绕到人物正面"),FMath::Abs(FMath::FindDeltaAngleDegrees(camera->GetComponentRotation().Yaw,190.))<1.);
    const auto before=FVector::Dist(camera->GetComponentLocation(),FVector(stage->Walk.Pos,89));
    stage->Zoom(3);for(int t=0;t<75;++t)stage->Tick(1.f/60);
    TestTrue(TEXT("滚轮实际拉近观察距离"),FVector::Dist(camera->GetComponentLocation(),FVector(stage->Walk.Pos,89))<before-20.);
    // 面向门柱并贴墙缩放，再绕一整圈，检查可见角色不会包住镜头。
    const auto savedPos=stage->Walk.Pos;stage->Walk.Pos=stage->Approach(2);stage->Zoom(12);
    auto* hero=stage->HeroSkin();
    bool outside=true;
    for(int j=0;j<24;++j)
    {
        stage->Aim(15.);
        for(int t=0;t<30;++t)stage->Tick(1.f/60);
        const FVector sole(stage->Walk.Pos,stage->Walk.FloorZ(stage->Walk.Pos));
        const double gap=FMath::PointDistToSegment(camera->GetComponentLocation(),sole+FVector(0,0,53),sole+FVector(0,0,118));
        outside &= !hero || !hero->IsVisible() || gap>55.;
    }
    TestTrue(TEXT("贴磨坊转镜时不显示主角模型内部"),hero && outside);
    stage->Walk.Pos=savedPos;
    for(FVector2D point : {FVector2D(-1410,214),FVector2D(-1000,-22),FVector2D(1410,-1280),FVector2D(-690,-10),FVector2D(-470,680),FVector2D(755,968),FVector2D(1660,392),FVector2D(-2140,750),FVector2D(3010,1220),FVector2D(260,-2220)})
    {
        auto walk=stage->Walk;
        bool routed=walk.Route(point);
        for(int t=0;t<11000 && !walk.Path.IsEmpty();++t)walk.Step(1./120,FVector2D::ZeroVector);
        TestTrue(FString::Printf(TEXT("新环路可走到 %.0f %.0f"),point.X,point.Y),routed && (walk.Pos-point).Size()<4.);
    }
    TestFalse(TEXT("云海边缘不可走出岛外"),stage->Walk.Clear({-2700,2690}));
    const FString dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Review"));
    IFileManager::Get().MakeDirectory(*dir,true);
    AddCommand(new FFunctionLatentCommand([board,stage](){stage->Open(0);board->Enter(SPaperboundBoard::Layer::Journal);return true;}));
    AddCommand(new FWaitLatentCommand(.65f));
    AddCommand(new FFunctionLatentCommand([dir](){FScreenshotRequest::RequestScreenshot(dir/TEXT("IslandBook.png"),true,false);return true;}));
    AddCommand(new FWaitLatentCommand(.5f));
    AddCommand(new FFunctionLatentCommand([board](){board->State.stage[1]=3;board->State.inscription[1]=1;return true;}));
    AddCommand(new FWaitLatentCommand(.3f));
    AddCommand(new FFunctionLatentCommand([dir](){FScreenshotRequest::RequestScreenshot(dir/TEXT("BookInscription.png"),true,false);return true;}));
    AddCommand(new FWaitLatentCommand(.4f));
    AddCommand(new FFunctionLatentCommand([board,stage](){board->State={};board->Open(1);stage->Aim(-12);stage->LandOnPage();return true;}));
    AddCommand(new FWaitLatentCommand(1.2f));
    AddCommand(new FFunctionLatentCommand([stage](){stage->Open(1);stage->Aim(-14);stage->LandOnPage();stage->SetActorTickEnabled(false);return true;}));
    // 每帧通过游戏镜头实际渲染，等待引擎写完本帧后才推进固定时间步。
    AddCommand(new FFunctionLatentCommand([this,world](){
        int ownIsland=0;
        for(TActorIterator<AActor> it(world);it;++it)
        {
            if(it->IsHidden()) continue;
            for(UActorComponent* c : it->GetComponents())
            {
                const auto* sm=Cast<UStaticMeshComponent>(c);
                if(!sm || !sm->IsVisible() || !sm->GetStaticMesh()) continue;
                const auto name=sm->GetStaticMesh()->GetFName();
                if(name==TEXT("SM_IsleMillCliffs")) ++ownIsland;
                TestFalse(TEXT("云海与四方天际线没有其他岛屿演员"),name==TEXT("SM_IsleSkyGardens") || name==TEXT("SM_IsleStarlight") || name==TEXT("SM_IsleShoemaker"));
            }
        }
        TestEqual(TEXT("只存在当前书页的一座可见岛"),ownIsland,1);return true;
    }));
    for(int frame=0;frame<168;++frame)
    {
        AddCommand(new FFunctionLatentCommand([stage,dir,frame,world](){
            if(FScreenshotRequest::IsScreenshotRequested()) return false;
            if(frame==58)stage->Walk.Route({73,-33});
            if(frame>=77 && frame<143)stage->Aim(2.05,.03);
            if(frame>=146 && frame<160)stage->Aim(.38,0);
            stage->Tick(1.f/24);
            world->GetFirstPlayerController()->PlayerCameraManager->UpdateCamera(1.f/24);
            FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("IsleFrame%03d.png"),frame),false,false);
            return true;
        }));
    }
    AddCommand(new FFunctionLatentCommand([board,dir](){
        if(FScreenshotRequest::IsScreenshotRequested())return false;
        FScreenshotRequest::RequestScreenshot(dir/TEXT("IslandWalkingHUD.png"),true,false);return true;
    }));
    AddCommand(new FWaitLatentCommand(.5f));
    // 留一张瀑口与草崖相接的低机位，另一张观察草甸；测试结束时交还玩家镜头。
    auto detail=[&](FVector eye,FVector target,const TCHAR* file){
        AddCommand(new FFunctionLatentCommand([camera,eye,target,world](){
            camera->SetWorldLocationAndRotation(eye,(target-eye).Rotation());camera->SetFieldOfView(55);
            world->GetFirstPlayerController()->PlayerCameraManager->UpdateCamera(1.f/24);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.4f));
        AddCommand(new FFunctionLatentCommand([dir,file](){FScreenshotRequest::RequestScreenshot(dir/file,false,false);return true;}));
        AddCommand(new FWaitLatentCommand(.4f));
    };
    // 从林下拍连续画面，观察叶片是否穿过地表以及是否盖住任务路口。
    for(int frame=0;frame<80;++frame)
    {
        AddCommand(new FFunctionLatentCommand([stage,camera,world,dir,frame](){
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            stage->Tick(1.f/20);
            const FVector eye(-180,-437,142),at(230,-155,128);
            camera->SetWorldLocationAndRotation(eye,(at-eye).Rotation());camera->SetFieldOfView(62);
            world->GetFirstPlayerController()->PlayerCameraManager->UpdateCamera(1.f/20);
            FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("Canopy%03d.png"),frame),false,false);
            return true;
        }));
    }
    detail({764,-538,13},{607,-687,13},TEXT("BridgeWestBearing.png"));
    detail({460,-489,16},{608,-346,15},TEXT("BridgeEastBearing.png"));
    detail({-518,-266,27},{-410,-170,17},TEXT("BenchFeet.png"));
    detail({65,-407,22},{180,-298,14},TEXT("OakFoot.png"));
    detail({2006,-147,226},{2134,-139,194},TEXT("MillThreshold.png"));
    detail({-69,25,104},{86,124,75},TEXT("DonkeyCoat.png"));
    detail({-122,-285,80},{70,-204,25},TEXT("Musicians.png"));
    detail({-3590,-1300,470},{-2550,-695,-100},TEXT("CliffWaterline.png"));
    detail({-2360,520,318},{-1920,1190,205},TEXT("NorthRidgeTrail.png"));
    detail({3020,830,370},{2560,1590,268},TEXT("EastHillTrail.png"));
    detail({-125,-1980,313},{560,-2170,185},TEXT("SouthBankTrail.png"));
    detail({-465,626,175},{-225,844,94},TEXT("MeadowClose.png"));
    // 在同一段石路和同一侧面机位记录起步、加速跑和收步。骨骼组件按录像帧率推进。
    AddCommand(new FFunctionLatentCommand([stage](){
        stage->Open(1);stage->SetActorTickEnabled(false);stage->Walk.Pos={-690,-16};stage->Walk.Stop();stage->Walk.Yaw=0;
        auto* sk=stage->HeroSkin();sk->SetComponentTickEnabled(false);
        return true;
    }));
    auto resting=MakeShared<TMap<FName,FQuat>>();
    auto swing=MakeShared<TMap<FName,double>>();
    for(int frame=0;frame<106;++frame)
    {
        AddCommand(new FFunctionLatentCommand([this,world,dir,stage,camera,frame,resting,swing](){
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            stage->Axis={0,0};stage->Walking=false;
            const FVector2D axis=(frame>=6 && frame<91)?FVector2D(1,0):FVector2D::ZeroVector;
            stage->Walk.Running=frame>=43 && frame<84;
            stage->Walk.Step(1./24,axis);
            stage->Tick(0.f);
            auto* sk=stage->HeroSkin();sk->SetVisibility(true,true);
            sk->TickAnimation(1.f/24,false);sk->RefreshBoneTransforms();
            // 读角色在实际速度混合之后的局部姿势，防止包体仅随整个角色平移。
            for(FName name : {FName(TEXT("satchel")),FName(TEXT("hem_L")),FName(TEXT("hem_R")),FName(TEXT("chest"))})
            {
                if(frame==0)TestTrue(TEXT("活动蒙皮含对应的躯干或随动骨"),sk->GetBoneIndex(name)!=INDEX_NONE);
                const FQuat q=sk->GetSocketTransform(name,RTS_ParentBoneSpace).GetRotation();
                if(frame==0)resting->Add(name,q);
                if(frame>=43 && frame<84)
                {
                    double& maxAngle=swing->FindOrAdd(name);
                    maxAngle=FMath::Max(maxAngle,FMath::RadiansToDegrees(q.AngularDistance(resting->FindChecked(name))));
                }
                if(frame==105)
                {
                    const double peak=swing->FindRef(name);
                    TestTrue(FString::Printf(TEXT("%s 在跑步时相对父骨摆动"),*name.ToString()),peak>1.);
                    AddInfo(FString::Printf(TEXT("Ahe motion %s peak %.2f degrees"),*name.ToString(),peak));
                }
            }
            const FVector foot(stage->Walk.Pos,stage->Walk.FloorZ(stage->Walk.Pos));
            const FVector eye=foot+FVector(117,-245,82),target=foot+FVector(12,0,58);
            camera->SetWorldLocationAndRotation(eye,(target-eye).Rotation());camera->SetFieldOfView(50);
            world->GetFirstPlayerController()->PlayerCameraManager->UpdateCamera(1.f/24);
            FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("Stride%03d.png"),frame),false,false);
            return true;
        }));
    }
    // 复核阁楼暖光下的正面书包与背面肩带，使用和正式游玩相同的网格及材质。
    struct FAheReviewView { const TCHAR* File; FVector EyeOffset; double Height; float Fov; };
    // 同一站位保留八个环绕方向，并拉近两侧脸、帽顶、挎包、双手和靴子。
    const FAheReviewView views[]={
        {TEXT("AheAtticFront.png"),{219,0,11},63,65}, {TEXT("AheAtticFrontL.png"),{159,-150,11},63,65},
        {TEXT("AheAtticLeft.png"),{0,-219,11},63,65}, {TEXT("AheAtticBackL.png"),{-154,-154,11},63,65},
        {TEXT("AheAtticRear.png"),{-219,0,11},63,65}, {TEXT("AheAtticBackR.png"),{-154,154,11},63,65},
        {TEXT("AheAtticRight.png"),{0,219,11},63,65}, {TEXT("AheAtticFrontR.png"),{159,150,11},63,65},
        {TEXT("AheCheekL.png"),{41,-115,3},101,39}, {TEXT("AheCheekR.png"),{45,115,3},101,39},
        {TEXT("AheBagClose.png"),{99,-104,9},55,39}, {TEXT("AheCapTop.png"),{51,-24,97},105,44},
        {TEXT("AheHands.png"),{126,24,-2},55,44}, {TEXT("AheBoots.png"),{105,-66,16},17,39}
    };
    for(int view=0;view<UE_ARRAY_COUNT(views);++view)
    {
        const auto shot=views[view];
        AddCommand(new FFunctionLatentCommand([stage,camera,world,view,shot](){
            if(FScreenshotRequest::IsScreenshotRequested())return false;
            if(view==0)
            {
                stage->Open(0);stage->SetActorTickEnabled(false);stage->Walk.Stop();
                stage->Walk.Yaw=0;stage->Tick(0.f);
            }
            auto* skin=stage->HeroSkin();
            skin->SetVisibility(true,true);
            const FVector focus=skin->GetComponentLocation()+FVector(0,0,shot.Height);
            const FVector eye=focus+shot.EyeOffset;
            camera->SetWorldLocationAndRotation(eye,(focus-eye).Rotation());camera->SetFieldOfView(shot.Fov);
            world->GetFirstPlayerController()->SetViewTarget(stage);
            world->GetFirstPlayerController()->PlayerCameraManager->UpdateCamera(1.f/24);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.45f));
        AddCommand(new FFunctionLatentCommand([dir,shot](){
            FScreenshotRequest::RequestScreenshot(dir/shot.File,false,false);return true;
        }));
        AddCommand(new FWaitLatentCommand(.35f));
    }
    AddCommand(new FFunctionLatentCommand([board,stage,oldState,oldSave,oldLayer,heroTick,stageTick](){
        if(auto* skin=stage->HeroSkin())skin->SetComponentTickEnabled(heroTick);
        stage->SetActorTickEnabled(stageTick);board->State=oldState;board->HasSave=oldSave;stage->Open(oldState.scene);board->Enter(oldLayer);return true;
    }));return true;
}
#endif
