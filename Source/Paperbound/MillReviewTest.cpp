#if WITH_DEV_AUTOMATION_TESTS
#include "Animation/AnimSequence.h"
#include "UObject/StrongObjectPtr.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "PaperStage.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

// 与 StoryMovement.cpp 共用同一份小石块高度网格，用来核对"踩上去"的手感。
namespace MillSteps
{
#include "MillStepRuns.inl"
}

// 使用实际导入的蒙皮与动画资源，在游戏视口核对关节、可行走路线和三个姿势。
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMillReview, "Paperbound.Mill.ModelAndWalkability",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FMillReview::RunTest(const FString&)
{
    UWorld* world = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("游戏世界"),world)) return false;
    TActorIterator<APaperStage> it(world);
    if (!it) { AddError(TEXT("缺少绘本舞台")); return false; }
    auto* stage=*it;
    stage->Open(1);
    auto* hero=stage->HeroSkin();
    if (!TestNotNull(TEXT("活动蒙皮组件"),hero)) return false;
    auto* clip=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Ahe/AutoRig/AheARP_JointChecks.AheARP_JointChecks"));
    if (!TestNotNull(TEXT("关节测试动画"),clip) || !TestNotNull(TEXT("已落盘骨架"),hero->GetSkeletalMeshAsset()->GetSkeleton())) return false;
    TestTrue(TEXT("测试动作与游戏使用同一骨架"),clip->GetSkeleton()==hero->GetSkeletalMeshAsset()->GetSkeleton());
    auto crossing=stage->Walk;
    TestTrue(TEXT("从正门走到桥对岸"),crossing.Route({631,-807}));
    for (int tick=0;tick<2800 && !crossing.Path.IsEmpty();++tick) crossing.Step(1./120.,FVector2D::ZeroVector);
    TestTrue(TEXT("阿禾走下对岸桥台"),(crossing.Pos-FVector2D(631,-807)).Size()<3.);
    TestTrue(TEXT("拱顶高于两端"),stage->Walk.FloorZ({610,-515})>stage->Walk.FloorZ({610,-745})+15);
    TestFalse(TEXT("溪水只能通过石桥穿越"),stage->Walk.Clear({-40,-563}));
    // 小石块可以踩上去：石面不再算障碍，踩上去脚下抬高，移开石块就回到地面。
    {
        FVector2D stone(0, 0), axis(0, 0);
        int height = 0;
        for (int row = 0; row < MillSteps::Rows; ++row)
            for (int i = MillSteps::RowStart[row]; i < MillSteps::RowStart[row + 1]; ++i)
            {
                const int h = MillSteps::Spans[i][2];
                const FVector2D p(MillSteps::OriginX + MillSteps::Spans[i][0] * MillSteps::Cell,
                                  MillSteps::OriginY + row * MillSteps::Cell);
                // 只取远离拱桥、且某一轴向两侧 16 厘米都是干净地面的石块，避开桥面分支和陡坡。
                if (h <= height || FMath::Abs(p.X - 610.) < 200. || !stage->Walk.ClearScenery(p)) continue;
                for (const FVector2D& d : {FVector2D(16, 0), FVector2D(0, 16)})
                    if (!stage->Walk.StepHeight(p + d) && !stage->Walk.StepHeight(p - d) &&
                        stage->Walk.ClearScenery(p + d) && stage->Walk.ClearScenery(p - d))
                    { stone = p; height = h; axis = d; break; }
            }
        TestTrue(TEXT("找到一块可踩的小石块"), height >= 3);
        TestTrue(TEXT("小石块不再挡住去路"), stage->Walk.ClearScenery(stone));
        // 两侧取平均抵消地形坡度，剩下的差值就是石面高度。
        const double around = .5 * (stage->Walk.FloorZ(stone + axis) + stage->Walk.FloorZ(stone - axis));
        TestTrue(TEXT("踩上去脚下随石面抬高"), FMath::Abs(stage->Walk.FloorZ(stone) - around - height) < 1.5);
    }

    // 让正式移动逻辑从门口经过弯道走到磨坊，不能把终点悄悄截在坡脚。
    auto trip=stage->Walk;
    trip.Pos={64,-30};trip.Stop();
    for (FVector2D waypoint : {FVector2D(150,-54),FVector2D(260,-65),FVector2D(460,-126),
             FVector2D(530,-99),FVector2D(610,49),FVector2D(680,106),FVector2D(805,-37),
             FVector2D(865,3),FVector2D(913,100),FVector2D(1080,248),FVector2D(1370,242),
             FVector2D(1610,190),FVector2D(1835,96),FVector2D(1970,-85),stage->Approach(2)})
    {
        if (!TestTrue(TEXT("上坡路各段都连通"),trip.Route(waypoint))) return false;
        for (int frame=0;frame<450 && !trip.Path.IsEmpty();++frame) trip.Step(1./60.,FVector2D::ZeroVector);
        if (!TestTrue(TEXT("角色实际走到了点击的路段"),(trip.Pos-waypoint).Size()<4.)) return false;
    }
    TestTrue(TEXT("门前缓坡接上石门槛"),FMath::Abs(trip.FloorZ(trip.Pos)-198.)<2.);
    trip.Stop(); trip.Pos={64,-30};
    TestTrue(TEXT("一次点到磨坊门口可沿弯道上山"),trip.Route(stage->Approach(2)));
    bool stayedOnRoad=true;
    for(int frame=0;frame<4500 && !trip.Path.IsEmpty();++frame)
    {
        trip.Step(1./120.,FVector2D::ZeroVector);
        stayedOnRoad &= trip.OnRoad(trip.Pos);
    }
    TestTrue(TEXT("整段贴路行走，树根、围栏和石块均未挡路"),stayedOnRoad && (trip.Pos-stage->Approach(2)).Size()<4.);
    for (int x=2045;x<=2110;x+=5)
        for (int y=-177;y<=-102;y+=5)
            TestTrue(TEXT("门口整片地面连续，没有局部鼓包"),FMath::Abs(trip.FloorZ({double(x),double(y)})-198.)<1.5);
    TestFalse(TEXT("宽水面无法抄近路涉水"),trip.Clear({360,-610}));
    TestFalse(TEXT("门内是实墙"),trip.Clear({2160,-135}));
    const FVector cameraEye(1580.,-230.,278.);
    const FVector2D door=stage->Approach(2);
    const FVector target(door,trip.FloorZ(door));
    FVector2D picked;
    TestTrue(TEXT("从画面点门前落在门前平台"),trip.PickFloor(cameraEye,(target-cameraEye).GetSafeNormal(),picked) && (picked-FVector2D(target)).Size()<1.);
    for(int index=0;index<3;++index)
        TestTrue(TEXT("所有任务触点能从出生点到达"),stage->Walk.Route(stage->Approach(index)));
    stage->Walk.Stop(); stage->Walking=false;stage->Walk.Pos={-124,-82};stage->Walk.Yaw=202.;
    stage->Tick(.016f);
    auto* camera=world->SpawnActor<ACameraActor>();
    const FVector foot=hero->GetComponentLocation();
    const FVector eye=foot+FVector(-355,-195,111);
    camera->SetActorLocationAndRotation(eye,(foot+FVector(0,0,66)-eye).Rotation());
    camera->GetCameraComponent()->SetFieldOfView(40);
    world->GetFirstPlayerController()->SetViewTarget(camera);
    const auto dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Review"));
    IFileManager::Get().MakeDirectory(*dir,true);
    auto clipHold=MakeShared<TStrongObjectPtr<UAnimSequence>>(clip);
    auto neutral=MakeShared<TMap<FName,FVector>>();
    const FName joints[]={TEXT("hand_L"),TEXT("foot_R"),TEXT("head")};
    for(FName j:joints) TestTrue(TEXT("骨名对应手脚和头"),hero->GetBoneIndex(j)!=INDEX_NONE);
    AddCommand(new FWaitLatentCommand(2.0f));
    for(int pose=0;pose<4;++pose)
    {
        AddCommand(new FFunctionLatentCommand([this,hero,clipHold,pose,neutral](){
            auto* clip=clipHold->Get();
            const float times[]={0,.5f,31.f/30,47.f/30};
            hero->PlayAnimation(clip,false);hero->SetPosition(times[pose],false);hero->Stop();
            hero->RefreshBoneTransforms();
            const FName joints[]={TEXT("hand_L"),TEXT("foot_R"),TEXT("head")};
            for(FName j:joints)
            {
                auto v=hero->GetSocketLocation(j);
                TestFalse(TEXT("关节位置有效"),v.ContainsNaN());
                if(!pose)neutral->Add(j,v);
            }
            if(pose==1)TestTrue(TEXT("左手抬起"),hero->GetSocketLocation(joints[0]).Z-neutral->FindChecked(joints[0]).Z>20.);
            if(pose==2)TestTrue(TEXT("右脚抬升"),hero->GetSocketLocation(joints[1]).Z-neutral->FindChecked(joints[1]).Z>6.);
            if(pose==0)AddInfo(FString::Printf(TEXT("蒙皮包围盒 %s"),*hero->Bounds.BoxExtent.ToString()));
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.25f));
        AddCommand(new FFunctionLatentCommand([pose,dir](){
            FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("AhePose%d.png"),pose),false,false);return true;
        }));
        AddCommand(new FWaitLatentCommand(.45f));
    }
    // 腰包正侧面和背面各取一帧，防止衣服颜色侵入包盖或后背重复出现包体。
    for(int view=0;view<2;++view)
    {
        AddCommand(new FFunctionLatentCommand([hero,camera,clipHold,foot,view](){
            hero->PlayAnimation(clipHold->Get(),false);hero->SetPosition(0.f,false);hero->Stop();
            const FVector front=FRotator(0,202,0).Vector(),side=FRotator(0,292,0).Vector();
            const FVector target=foot+FVector(0,0,view?76:50);
            const FVector eye=target+(view ? -front*215. : front*142.+side*52.)+FVector(0,0,12);
            camera->SetActorLocationAndRotation(eye,(target-eye).Rotation());
            camera->GetCameraComponent()->SetFieldOfView(view?48.f:33.f);return true;
        }));
        AddCommand(new FWaitLatentCommand(.4f));
        AddCommand(new FFunctionLatentCommand([dir,view](){
            FScreenshotRequest::RequestScreenshot(dir/(view?TEXT("AheRear.png"):TEXT("AheSatchel.png")),false,false);return true;
        }));
        AddCommand(new FWaitLatentCommand(.45f));
    }
    // 复查坡脚、弯道和门槛同处一个连续路面。人物位置来自正式寻路的实际终点。
    for (int shot=0;shot<3;++shot)
    {
        AddCommand(new FFunctionLatentCommand([this,stage,camera,shot](){
            if(shot==0) stage->Walk.Pos={64,-30};
            const FVector2D stops[]={FVector2D(460,-126),FVector2D(1370,242),stage->Approach(2)};
            if(!TestTrue(TEXT("取景点可步行到达"),stage->Walk.Route(stops[shot]))) return true;
            for(int frame=0;frame<2000 && !stage->Walk.Path.IsEmpty();++frame) stage->Walk.Step(1./60.,FVector2D::ZeroVector);
            TestTrue(TEXT("取景时人物已到达路面"),(stage->Walk.Pos-stops[shot]).Size()<4.);
            stage->Tick(.016f);
            const FVector eyes[]={FVector(-120,21,215),FVector(773,56,315),FVector(1750,-377,321)};
            const FVector sight[]={FVector(770,0,177),FVector(1530,239,276),FVector(2140,-134,278)};
            camera->SetActorLocationAndRotation(eyes[shot],(sight[shot]-eyes[shot]).Rotation());camera->GetCameraComponent()->SetFieldOfView(60);
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.5f));
        AddCommand(new FFunctionLatentCommand([dir,shot](){
            FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("MillRoad%d.png"),shot),false,false);return true;
        }));
        AddCommand(new FWaitLatentCommand(.4f));
    }
    AddCommand(new FFunctionLatentCommand([this,world,stage](){
        int woodCount=0,nearTris=0;bool seats=false;
        UStaticMeshComponent* bridge=nullptr;
        for(TActorIterator<AActor> it(world);it;++it)
        {
            auto* part=it->FindComponentByClass<UStaticMeshComponent>();
            if (!part || !part->GetStaticMesh()) continue;
            const UStaticMesh* model=part->GetStaticMesh();const FName name=model->GetFName();
            if (name==TEXT("SM_BridgeAbutments"))seats=true;
            if (name==TEXT("SM_OriginalStoneBridge"))bridge=part;
            if (name==TEXT("SM_FieldOak") || name==TEXT("SM_FieldLeafClose")) nearTris+=model->GetNumTriangles(0);
            if (name!=TEXT("SM_FieldOak") && name!=TEXT("SM_FieldOakFar")) continue;
            if(it->IsHidden() || !part->IsVisible())continue;
            ++woodCount;const auto pos=it->GetActorLocation();
            const auto scale=it->GetActorScale3D();
            const double root=15.*FMath::Max(FMath::Abs(scale.X),FMath::Abs(scale.Y));
            bool offRoad=!stage->Walk.OnRoad(FVector2D(pos)),dry=true;
            for(int j=0;j<32;++j)
            {
                const FVector2D d(FMath::Cos(2*PI*j/32.),FMath::Sin(2*PI*j/32.));
                offRoad &= !stage->Walk.OnRoad(FVector2D(pos)+d*(root+10.));
                const auto q=FVector2D(pos)+d*root;
                const double b=FMath::Max(0.,1.-FMath::Square((q.X-170.)/420.));
                const double cy=-555.+.055*q.X+31.*FMath::Sin(q.X/210.)-200.*b*b-1060.*FMath::SmoothStep(1000.,2100.,q.X);
                const double w=153.+16.*FMath::Sin(q.X/189.)+8.*FMath::Sin(q.X/81.);
                dry &= FMath::Abs(q.Y-cy)>w*1.12;
            }
            TestTrue(FString::Printf(TEXT("树根避开石路及水面 (%.0f, %.0f)"),pos.X,pos.Y),offRoad && dry);
            const double bend=FMath::Max(0.,1.-FMath::Square((pos.X-170.)/420.));
            const double center=-555.+.055*pos.X+31.*FMath::Sin(pos.X/210.)-200.*bend*bend-1060.*FMath::SmoothStep(1000.,2100.,pos.X);
            const double edge=153.+16.*FMath::Sin(pos.X/189.)+8.*FMath::Sin(pos.X/81.);
            TestTrue(TEXT("可近看的树干与根际在岸上"),FMath::Abs(pos.Y-center)>edge*1.12+35.);
        }
        TestFalse(TEXT("两岸不再使用外加的方形桥台"),seats);
        if (TestNotNull(TEXT("关卡使用 Tripo 原拱桥"),bridge))
        {
            // 把脚底计算同 UE 真正导入的石板逐点核对，能发现轴向或变换错误。
            FCollisionQueryParams query(SCENE_QUERY_STAT(OriginalBridgeDeck),true);
            for(double offset:{-155.,-75.,0.,80.,150.})
            {
                for(double dx:{-22.5, 0., 22.5})
                {
                    const FVector xy(610.+dx,-514.177+offset,0.);
                    FHitResult hit;
                    if(TestTrue(TEXT("射线命中原桥铺石"),bridge->LineTraceComponent(hit,xy+FVector(0,0,240),xy-FVector(0,0,100),query)))
                        TestTrue(FString::Printf(TEXT("角色脚底贴合实物桥面 x%.0f y%.0f"),dx,offset),
                                 FMath::Abs(stage->Walk.FloorZ(FVector2D(xy))-hit.ImpactPoint.Z)<4.5);
                }
            }
        }
        TestTrue(TEXT("实机关卡有主树和两岸树群"),woodCount>=20);
        TestTrue(TEXT("主树保留近景几何并与高模分离"),nearTris>2500 && nearTris<=9000);
        for(double sign:{-1.,1.})
        {
            auto a=FVector2D(610.,-514.177+sign*259.);
            auto b=FVector2D(610.,-514.177+sign*262.);
            TestTrue(TEXT("两端桥面与岸上道路顺接"),FMath::Abs(stage->Walk.FloorZ(a)-stage->Walk.FloorZ(b))<2.);
        }
        return true;
    }));
    for (int side=0;side<2;++side)
    {
        AddCommand(new FFunctionLatentCommand([camera,side](){
            const FVector target=side?FVector(615,-753,20):FVector(613,-284,22);
            const FVector eye=target+FVector(-266,side?-148:148,96);
            camera->SetActorLocationAndRotation(eye,(target-eye).Rotation());
            return true;
        }));
        AddCommand(new FWaitLatentCommand(.45f));
        AddCommand(new FFunctionLatentCommand([dir,side](){
            FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("BridgeSeat%d.png"),side),false,false);return true;
        }));
        AddCommand(new FWaitLatentCommand(.30f));
    }
    AddCommand(new FFunctionLatentCommand([camera](){
        const FVector eye(81,-727,184), focus(612,-513,29);
        camera->SetActorLocationAndRotation(eye,(focus-eye).Rotation());
        return true;
    }));
    for(int frame=0;frame<18;++frame)
    {
        AddCommand(new FWaitLatentCommand(frame==0 ? .7f : .10f));
        AddCommand(new FFunctionLatentCommand([dir,frame](){
            FScreenshotRequest::RequestScreenshot(dir/FString::Printf(TEXT("Brook%02d.png"),frame),false,false);return true;
        }));
    }
    AddCommand(new FFunctionLatentCommand([stage,camera,world](){
        world->GetFirstPlayerController()->SetViewTarget(stage);camera->Destroy();stage->Open(0);return true;
    }));
    return true;
}
#endif
