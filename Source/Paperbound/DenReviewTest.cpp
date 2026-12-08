#if WITH_DEV_AUTOMATION_TESTS
#include "AssetCompilingManager.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "ShaderCompiler.h"
#include "Components/StaticMeshComponent.h"
#include "DenLayout.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "PaperStage.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

// 强盗屋的复核：先核对它并入磨坊岛后的通行、门槛高度、推门与屋内行走，再用实机镜头逐个机位截图。
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDenReview, "Paperbound.Den.ModelAndWalkability",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FDenReview::RunTest(const FString&)
{
    UWorld* world = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("游戏世界"), world)) return false;
    TActorIterator<APaperStage> it(world);
    if (!it) { AddError(TEXT("缺少绘本舞台")); return false; }
    auto* stage = *it;
    auto* pc = world->GetFirstPlayerController();
    // 房屋局部坐标 → 岛上世界坐标
    auto W = [](FVector2D p) { return Den::ToWorld(p); };
    auto W3 = [](FVector p) { return Den::ToWorld(p); };
    stage->Open(1);

    TestTrue(TEXT("强盗屋并入不来梅的乐师这一页"), stage->Scene == 1 && stage->Walk.InMill);
    TestFalse(TEXT("门关着时屋内不可通行"), stage->Walk.Clear(W({100., 0.})));
    TestFalse(TEXT("外壳占地不可通行"), stage->Walk.Clear(W({0., 300.})));
    TestFalse(TEXT("水井挡住去路"), stage->Walk.Clear(W({620., -430.})));
    TestFalse(TEXT("岛上的溪水挡住去路"), stage->Walk.Clear(W({600., -560.})));
    TestTrue(TEXT("屋侧草甸可以绕行"), stage->Walk.Clear(W({100., 460.})));
    TestEqual(TEXT("后窗有一座实体木台"),stage->GetComponentsByTag(USceneComponent::StaticClass(),TEXT("DenWindowGallery")).Num(),1);
    for(double x: {-395.,-352.,-309.,-266.,-223.})
        for(double y: {-195.,0.,195.})
            TestTrue(TEXT("窗前可以横向错身及原地转向，脚下齐平"),stage->Walk.Clear(W({x,y})) &&
                FMath::Abs(stage->Walk.FloorZ(W({x,y}))-Den::GalleryTop)<.1);
    TestFalse(TEXT("窗台搁板不穿身"),stage->Walk.Clear(W({-194.,0.})));
    TestFalse(TEXT("西侧木栏挡住悬崖"),stage->Walk.Clear(W({-431.,20.})));
    TestFalse(TEXT("离开木台边界不能走入云海"),stage->Walk.Clear(W({-455.,20.})));
    // 从北侧道路走到后窗，再经南坡返回。逆向也走一遍，检查折线实际可走且坡脚接地。
    const FVector2D stops[]={{158.,460.},{-186.,442.},{-227.,295.},{-350.,170.},{-220.,87.},
                             {-310.,-174.},{-204.,-348.},{-187.,-439.},{115.,-429.}};
    for(bool reverse:{false,true})
    {
        auto visit=stage->Walk;
        visit.Pos=W(stops[reverse?UE_ARRAY_COUNT(stops)-1:0]);
        for(int i=1;i<UE_ARRAY_COUNT(stops);++i)
        {
            const auto dest=W(stops[reverse?UE_ARRAY_COUNT(stops)-1-i:i]);
            if(!TestTrue(TEXT("顺向和逆向都能绕到西窗"),visit.Route(dest)))break;
            double largestRise=0.;
            for(int f=0;f<2800 && !visit.Path.IsEmpty();++f)
            {
                const double previous=visit.FloorZ(visit.Pos);
                visit.Step(1./120.,FVector2D::ZeroVector);
                largestRise=FMath::Max(largestRise,FMath::Abs(visit.FloorZ(visit.Pos)-previous));
            }
            TestTrue(TEXT("两侧绕行与窗外坡道可以连续步行"),visit.Pos.Equals(dest,.5) && largestRise<3.);
        }
    }
    // 角色从房屋侧面横穿门墙所在的 X 区段，整段都在墙外的空地上。
    for(bool open : {false,true})
    {
        auto meadow = stage->Walk;
        meadow.DenDoorOpen = open;
        meadow.Pos = W({150., 490.});
        const auto end = W({295., 490.});
        TestTrue(TEXT("门开关不影响草甸上的直线路线"), meadow.Route(end) && meadow.Path.Num()==1);
        meadow.Stop();
        for(int frame=0;frame<210;++frame) meadow.Step(1./120., {1.,0.});
        TestTrue(TEXT("沿小屋北侧步行能通过前墙边线"), meadow.Pos.X>=end.X);
    }
    TestTrue(TEXT("岛上的小路通到院子里"), stage->Walk.OnRoad(W({790., 214.})));
    TestTrue(TEXT("从出生点可以走到门前"), stage->Walk.Route(stage->DenDoorDock()));
    for (int frame = 0; frame < 6000 && !stage->Walk.Path.IsEmpty(); ++frame)
        stage->Walk.Step(1. / 120., FVector2D::ZeroVector);
    TestTrue(TEXT("阿禾走到了门前"), FVector2D::Distance(stage->Walk.Pos, stage->DenDoorDock()) < 3.);
    TestTrue(TEXT("门廊、门槛与屋内地板的高度"), FMath::Abs(stage->Walk.FloorZ(W({340., 0.})) - 64.5) < .5 &&
             FMath::Abs(stage->Walk.FloorZ(W({250., 0.})) - 69.) < .5 &&
             FMath::Abs(stage->Walk.FloorZ(W({0., 0.})) - 68.) < .5);
    TestTrue(TEXT("院子与屋后取岛上的地面高度"), FMath::Abs(stage->Walk.FloorZ(W({700., 0.}))) < .5 &&
             FMath::Abs(stage->Walk.FloorZ(W({-250., 0.}))) < 40.);

    TMap<FName, UStaticMeshComponent*> parts;
    TArray<UStaticMeshComponent*> meshes;
    stage->GetComponents(meshes);
    for (auto* part : meshes)
        if (part->GetStaticMesh()) parts.Add(part->GetStaticMesh()->GetFName(), part);
    for (FName name : {FName("SM_PirateHouse"), FName("SM_PiratePorch"), FName("SM_PirateDoorL"),
                      FName("SM_PirateDoorR"), FName("SM_PirateDen"), FName("SM_DenYard")})
        TestTrue(FString::Printf(TEXT("场景里有 %s"), *name.ToString()), parts.Contains(name));
    TestTrue(TEXT("屋里站着三个海盗"), stage->Pirates.Num() == 3);

    stage->Walking = true;
    stage->OpenDenDoor();
    for (int frame = 0; frame < 150; ++frame) stage->Tick(1. / 60.);
    TestTrue(TEXT("两扇门向屋内转开"), stage->IsDenDoorOpen() && stage->Walk.DenDoorOpen);
    if (auto* left = parts.FindRef(TEXT("SM_PirateDoorL")))
        TestTrue(TEXT("左门扇转到 -90 度"), FMath::Abs(left->GetRelativeRotation().Yaw + 90.) < 1.);
    if (auto* right = parts.FindRef(TEXT("SM_PirateDoorR")))
        TestTrue(TEXT("右门扇转到 90 度"), FMath::Abs(right->GetRelativeRotation().Yaw - 90.) < 1.);
    TestTrue(TEXT("门开后屋内可以通行"), stage->Walk.Clear(W({100., 0.})));
    TestFalse(TEXT("长桌挡住去路"), stage->Walk.Clear(W({6., -137.5})));
    TestFalse(TEXT("前墙里不能走"), stage->Walk.Clear(W({222., 200.})));
    TestTrue(TEXT("可以一路走进屋里"), stage->Walk.Route(W({-10., 0.})));
    for (int frame = 0; frame < 2400 && !stage->Walk.Path.IsEmpty(); ++frame)
        stage->Walk.Step(1. / 120., FVector2D::ZeroVector);
    TestTrue(TEXT("阿禾进到了屋里"), FVector2D::Distance(stage->Walk.Pos, W({-10., 0.})) < 3.);
    TestTrue(TEXT("屋内地板高度"), FMath::Abs(stage->Walk.FloorZ(stage->Walk.Pos) - 68.) < .5);
    TestFalse(TEXT("屋内的镜头位置是空的"), Den::Solid(FVector(100., 250., 150.)));
    TestTrue(TEXT("墙里的镜头位置是实的"), Den::Solid(FVector(100., 320., 150.)));
    TestFalse(TEXT("门洞里的镜头位置是空的"), Den::Solid(FVector(240., 3., 150.), true));
    TestTrue(TEXT("门关着时门洞对镜头是实的"), Den::Solid(FVector(240., 3., 150.), false));

    // 回到门关着的初始状态，开始逐机位截图。
    stage->Open(1);
    auto* camera = world->SpawnActor<ACameraActor>();
    const auto dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Review"));
    IFileManager::Get().MakeDirectory(*dir, true);
    auto view = [this, pc](AActor* target) {
        AddCommand(new FFunctionLatentCommand([pc, target]() { pc->SetViewTarget(target); return true; }));
    };
    auto burst = [&](const FString& name, float wait, float settle) {
        AddCommand(new FWaitLatentCommand(wait));
        AddCommand(new FFunctionLatentCommand([dir, name]() {
            FScreenshotRequest::RequestScreenshot(dir / (name + TEXT(".png")), false, false);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(settle));
    };
    auto shot = [&](const FString& name, FVector eye, FVector sight, float fov) {
        AddCommand(new FFunctionLatentCommand([camera, eye, sight, fov]() {
            camera->SetActorLocationAndRotation(eye, (sight - eye).Rotation());
            camera->GetCameraComponent()->SetFieldOfView(fov);
            return true;
        }));
        burst(name, .45f, .35f);
    };
    auto diag = [this]() {
        AddCommand(new FFunctionLatentCommand([]() {
            UE_LOG(LogTemp, Display, TEXT("DEN_DIAG assets=%d shaders=%d"),
                   FAssetCompilingManager::Get().GetNumRemainingAssets(),
                   (GShaderCompilingManager && GShaderCompilingManager->IsCompiling()) ? 1 : 0);
            return true;
        }));
    };
    AddCommand(new FWaitLatentCommand(2.0f));
    diag();
    // 实机跟随镜头：从院子里朝屋子走。
    AddCommand(new FFunctionLatentCommand([stage]() {
        stage->Walk.Pos = Den::ToWorld(FVector2D(900., 0.));
        stage->Walk.Yaw = 180.;
        stage->Aim(180.);
        stage->Tick(.016f);
        return true;
    }));
    view(stage);
    burst(TEXT("DenStart"), 1.2f, .3f);
    view(camera);
    shot(TEXT("DenExt_Front"), W3(FVector(1000., 0., 300.)), W3(FVector(150., 0., 220.)), 55.f);
    shot(TEXT("DenExt_QuarterR"), W3(FVector(760., -720., 420.)), W3(FVector(120., 0., 200.)), 55.f);
    shot(TEXT("DenExt_QuarterL"), W3(FVector(760., 720., 420.)), W3(FVector(120., 0., 200.)), 55.f);
    shot(TEXT("DenExt_BackR"), W3(FVector(-820., -520., 460.)), W3(FVector(0., 0., 220.)), 55.f);
    shot(TEXT("DenExt_BackL"), W3(FVector(-820., 520., 460.)), W3(FVector(0., 0., 220.)), 55.f);
    AddCommand(new FFunctionLatentCommand([stage](){
        stage->RestoreHeroPose(Den::ToWorld(FVector2D(-302.,72.)),2.);
        return true;
    }));
    shot(TEXT("DenWindowGallery_West"), W3(FVector(-840.,-206.,385.)), W3(FVector(-171.,10.,42.)), 70.f);
    shot(TEXT("DenWindowGallery_NorthRamp"), W3(FVector(-378.,630.,165.)), W3(FVector(-249.,240.,24.)), 63.f);
    shot(TEXT("DenWindowGallery_SouthRamp"), W3(FVector(-338.,-600.,145.)), W3(FVector(-248.,-210.,18.)), 68.f);
    AddCommand(new FFunctionLatentCommand([stage](){
        stage->RestoreHeroPose(Den::ToWorld(FVector2D(900.,0.)),180.);
        return true;
    }));
    shot(TEXT("DenExt_Side"), W3(FVector(80., -1150., 330.)), W3(FVector(80., 0., 230.)), 55.f);
    shot(TEXT("DenExt_Top"), W3(FVector(300., 0., 2600.)), W3(FVector(300., 0.01, 0.)), 50.f);
    shot(TEXT("DenExt_Base"), W3(FVector(700., -430., 70.)), W3(FVector(150., -330., 90.)), 55.f);
    shot(TEXT("DenExt_YardR"), W3(FVector(700., -420., 170.)), W3(FVector(340., -320., 40.)), 62.f);
    shot(TEXT("DenExt_YardL"), W3(FVector(700., 420., 170.)), W3(FVector(340., 320., 40.)), 62.f);
    shot(TEXT("DenExt_Well"), W3(FVector(760., -300., 170.)), W3(FVector(620., -430., 70.)), 55.f);
    shot(TEXT("DenExt_Path"), W3(FVector(1150., -260., 260.)), W3(FVector(600., 200., 40.)), 60.f);
    shot(TEXT("DenExt_Smoke"), W3(FVector(900., -300., 520.)), W3(FVector(218., -78., 760.)), 55.f);

    // 走到门前，用实机跟随镜头记录推门与进屋。
    AddCommand(new FFunctionLatentCommand([this, stage]() {
        if (!TestTrue(TEXT("取景前走到门前"), stage->Walk.Route(stage->DenDoorDock()))) return true;
        for (int frame = 0; frame < 2400 && !stage->Walk.Path.IsEmpty(); ++frame)
            stage->Walk.Step(1. / 120., FVector2D::ZeroVector);
        stage->Tick(.016f);
        return true;
    }));
    shot(TEXT("DenExt_Porch"), W3(FVector(470., -150., 150.)), W3(FVector(250., 0., 150.)), 50.f);
    shot(TEXT("DenExt_DoorSeam"), W3(FVector(335., 45., 150.)), W3(FVector(240., 0., 140.)), 60.f);
    view(stage);
    AddCommand(new FFunctionLatentCommand([stage]() { stage->Walking = true; stage->OpenDenDoor(); return true; }));
    for (int i = 0; i < 6; ++i) burst(FString::Printf(TEXT("DenOpen_%d"), i), .22f, .12f);
    AddCommand(new FFunctionLatentCommand([stage]() { stage->Walk.Route(Den::ToWorld(FVector2D(-10., 0.))); return true; }));
    for (int i = 0; i < 9; ++i) burst(FString::Printf(TEXT("DenEnter_%d"), i), .38f, .1f);

    view(camera);
    shot(TEXT("DenInt_Door"), W3(FVector(200., 3., 185.)), W3(FVector(-72., 0., 170.)), 85.f);
    shot(TEXT("DenInt_CornerA"), W3(FVector(-40., -260., 240.)), W3(FVector(70., 80., 110.)), 78.f);
    shot(TEXT("DenInt_CornerB"), W3(FVector(185., 270., 240.)), W3(FVector(-50., -150., 110.)), 78.f);
    shot(TEXT("DenInt_Hearth"), W3(FVector(70., 140., 175.)), W3(FVector(-40., 190., 110.)), 62.f);
    shot(TEXT("DenInt_Table"), W3(FVector(120., 20., 190.)), W3(FVector(0., -140., 120.)), 62.f);
    shot(TEXT("DenInt_Top"), W3(FVector(73., 0., 300.)), W3(FVector(73., 0.01, 68.)), 90.f);
    shot(TEXT("DenInt_FromOutside"), W3(FVector(520., 0., 170.)), W3(FVector(0., 0., 150.)), 50.f);
    view(stage);
    burst(TEXT("DenInsideCam"), .8f, .3f);
    // 三个海盗：先拍待机，再拍受惊与逃跑，最后复位。
    AddCommand(new FFunctionLatentCommand([stage]() { stage->Open(1); return true; }));
    AddCommand(new FWaitLatentCommand(1.5f));
    view(camera);
    shot(TEXT("DenPirate_Window"), W3(FVector(-45., 0., 180.)), W3(FVector(90., 0., 105.)), 85.f);
    shot(TEXT("DenPirate_Chief"), W3(FVector(20., 120., 165.)), W3(FVector(40., -28., 130.)), 50.f);
    shot(TEXT("DenPirate_Cloak"), W3(FVector(-40., -100., 200.)), W3(FVector(110., -140., 115.)), 45.f);
    shot(TEXT("DenPirate_Dwarf"), W3(FVector(-60., 40., 180.)), W3(FVector(60., 150., 128.)), 50.f);
    shot(TEXT("DenPirate_Top"), W3(FVector(73., 0., 320.)), W3(FVector(73., 0.01, 68.)), 100.f);
    shot(TEXT("DenPirate_All"), W3(FVector(200., 220., 220.)), W3(FVector(40., -40., 100.)), 70.f);
    AddCommand(new FFunctionLatentCommand([stage]() { stage->SetDenStoryState(1); return true; }));
    AddCommand(new FWaitLatentCommand(3.5f));
    for (int i = 0; i < 3; ++i) burst(FString::Printf(TEXT("DenPirate_Startle_%d"), i), .26f, .04f);
    for (int i = 0; i < 3; ++i) burst(FString::Printf(TEXT("DenPirate_Run_%d"), i), .26f, .04f);
    AddCommand(new FFunctionLatentCommand([stage]() { stage->CalmPirates(); return true; }));
    AddCommand(new FWaitLatentCommand(.6f));
    burst(TEXT("DenPirate_Calm"), .5f, .3f);
    // 回到起点再拍一次：同一机位隔了一整轮之后，房屋的明暗是否改变。
    AddCommand(new FFunctionLatentCommand([stage]() { stage->Open(1); return true; }));
    AddCommand(new FWaitLatentCommand(2.0f));
    diag();
    view(camera);
    shot(TEXT("DenExt_FrontLate"), W3(FVector(1000., 0., 300.)), W3(FVector(150., 0., 220.)), 55.f);
    AddCommand(new FFunctionLatentCommand([stage, camera, pc]() {
        pc->SetViewTarget(stage); camera->Destroy(); stage->Open(0); return true;
    }));
    return true;
}
#endif
