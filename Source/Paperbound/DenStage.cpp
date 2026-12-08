#include "PaperStage.h"
#include "DenLayout.h"
#include "DenYardBoxes.inl"
#include "Animation/AnimSequence.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/DecalComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

namespace
{
// 室内暖光：炉火、吊灯、门边壁灯与后墙拱窗。位置与 build_den.py 写出的 den_layout.json 一致。
struct FDenGlow
{
    FVector At;
    FColor Tint;
    float Power, Radius;
};
const FDenGlow Glows[] = {
    {{-39., 185., 88.}, FColor(255, 150, 60), 2.4f, 430.f},
    {{-10., -140., 263.}, FColor(255, 205, 140), 1.7f, 520.f},
    {{110., 0., 269.}, FColor(255, 205, 140), 1.8f, 560.f},
    {{-10., 185., 263.}, FColor(255, 200, 135), 1.6f, 520.f},
    {{198., -160., 203.}, FColor(255, 205, 140), 1.3f, 430.f},
    {{198., 160., 203.}, FColor(255, 205, 140), 1.3f, 430.f},
    {{-52., 0., 195.}, FColor(255, 210, 150), 1.5f, 520.f},
};
} // namespace

// 强盗屋：Tripo 外壳、门廊与两扇带铰链的门扇，室内盒，院子里的道具、树与提灯，
// 以及投在岛上草甸上的泥土地面。所有部件都挂在锚点下的 DenRoot 上，局部坐标与 DenLayout.h 一致。
void APaperStage::BuildDen()
{
    DenRoot = Joint({Den::AnchorX, Den::AnchorY, Den::AnchorZ});
    auto model = [&](const FString &path, FVector at, double yaw, double scale, bool shadow) -> UStaticMeshComponent *
    {
        auto *mesh = LoadObject<UStaticMesh>(nullptr, *path);
        if (!ensureMsgf(mesh, TEXT("缺少强盗屋资产 %s"), *path))
            return nullptr;
        auto *part = NewObject<UStaticMeshComponent>(this);
        AddInstanceComponent(part);
        part->SetupAttachment(DenRoot);
        part->SetStaticMesh(mesh);
        part->SetMobility(EComponentMobility::Movable);
        part->SetRelativeLocationAndRotation(at, FRotator(0, yaw, 0));
        part->SetRelativeScale3D(FVector(scale));
        part->SetCastShadow(shadow);
        part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        // 泥土地面是投在草甸上的贴花；房屋、门廊和室内不接收，免得墙根被刷上一圈泥。
        part->SetReceivesDecals(false);
        part->RegisterComponent();
        Scenery.Add(part);
        return part;
    };
    const FString house(TEXT("/Game/PirateHouse/Tripo/")), den(TEXT("/Game/PirateHouse/Den/")),
        mill(TEXT("/Game/Mill/Tripo/"));
    model(house + TEXT("SM_PirateHouse.SM_PirateHouse"), FVector::ZeroVector, 0., 1., true);
    model(house + TEXT("SM_PiratePorch.SM_PiratePorch"), FVector::ZeroVector, 0., 1., true);
    DenDoorL = model(house + TEXT("SM_PirateDoorL.SM_PirateDoorL"), FVector(Den::HingeX, Den::HingeL, 0.), 0., 1., true);
    DenDoorR = model(house + TEXT("SM_PirateDoorR.SM_PirateDoorR"), FVector(Den::HingeX, Den::HingeR, 0.), 0., 1., true);
    if (auto *room = model(den + TEXT("SM_PirateDen.SM_PirateDen"), FVector::ZeroVector, 0., 1., true))
    {
        room->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, *(den + TEXT("M_PirateDen.M_PirateDen"))));
        room->SetMaterial(1, LoadObject<UMaterialInterface>(nullptr, *(den + TEXT("M_PirateDenGlow.M_PirateDenGlow"))));
    }
    // 院子里的柴垛、劈柴墩、水井、石头、灌木与提灯柱，位置与碰撞框都由 build_yard.py 写出。
    if (auto *yard = model(den + TEXT("SM_DenYard.SM_DenYard"), FVector::ZeroVector, 0., 1., true))
    {
        yard->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, *(den + TEXT("M_DenYard.M_DenYard"))));
        yard->SetMaterial(1, LoadObject<UMaterialInterface>(nullptr, *(den + TEXT("M_DenYardGlow.M_DenYardGlow"))));
        for (const auto &box : DenYard::Boxes)
            Walk.Walls.Add({Den::ToWorld(FVector2D((box[0] + box[2]) * .5, (box[1] + box[3]) * .5)),
                            FVector2D((box[2] - box[0]) * .5, (box[3] - box[1]) * .5)});
    }
    // 石砌基座：屋后的地面随岛沿下沉，基座向下埋到 -70，把墙脚与地面之间的空隙堵住。
    Form(Block, {65.5, 0., -33.}, {341., 690., 74.}, 0x5f5a52, {}, DenRoot);
    Form(Block, {-125., 0., -33.}, {40., 410., 74.}, 0x5f5a52, {}, DenRoot);
    BuildDenWindowGallery();

    // 后窗的搁板按老驴两只前蹄的实测高度搭建，两道斜撑把受力传回墙脚。
    const double sill=Walk.FloorZ(Den::ToWorld(FVector2D(-224.,0.)))+40.-Den::AnchorZ;
    Form(Block,{-165.,0.,sill-3.5},{66.,75.,7.},0x765038,{},DenRoot)->SetReceivesDecals(false);
    for(double y:{-25.,25.}) Rod({-190.,y,sill-7.},{-139.,y,sill-41.},6.,0x583b2b,DenRoot);
    // 门内短梁供公鸡栖脚，端头嵌入前墙。
    Form(Block,{198.,117.,225.},{62.,16.,12.},0x684832,{},DenRoot);
    Rod({169.,117.,219.},{217.,117.,193.},5.,0x5e402c,DenRoot);

    // 泥土地面：把烘好的泥土贴图按世界坐标投到岛上的草甸上，覆盖房屋基座、门廊台阶与门前土坪。
    if (auto *dirt = LoadObject<UMaterialInterface>(nullptr, *(den + TEXT("M_DenRoad.M_DenRoad"))))
    {
        auto *decal = NewObject<UDecalComponent>(this);
        AddInstanceComponent(decal);
        decal->SetupAttachment(DenRoot);
        decal->SetMobility(EComponentMobility::Movable);
        // 贴花沿自身 X 轴投影：俯仰 -90 让它朝下，Y/Z 半长对应世界 Y/X。
        decal->SetRelativeLocationAndRotation({320., 60., 0.}, {-90., 0., 0.});
        decal->DecalSize = FVector(90., 580., 800.);
        decal->SetDecalMaterial(dirt);
        decal->RegisterComponent();
        Scenery.Add(decal);
    }

    // 屋后与 +Y 一侧的树：-Y 一侧的树会把影子压到屋子和院子上，不再种。
    for (const auto &tree : DenYard::Trees)
    {
        const FVector2D world = Den::ToWorld(FVector2D(tree[0], tree[1]));
        const FVector base(tree[0], tree[1], Walk.FloorZ(world) - 6.);
        model(mill + TEXT("SM_FieldOakFar.SM_FieldOakFar"), base, tree[3], tree[2], true);
        model(mill + TEXT("SM_FieldLeafMiddle.SM_FieldLeafMiddle"), base, tree[3], tree[2], true);
        Walk.Walls.Add({world, FVector2D(24., 24.)});
    }

    // 草甸上的小花：避开岛上的小路与溪水。
    FRandomStream bloom(77);
    const TCHAR *kinds[] = {TEXT("SM_PaintedDaisies"), TEXT("SM_PaintedLavender"), TEXT("SM_PaintedSage")};
    for (int i = 0; i < 44; ++i)
    {
        const double x = bloom.FRandRange(440., 1150.), y = (i % 2 ? 1. : -1.) * bloom.FRandRange(480., 900.);
        const FVector2D at(x, y), world = Den::ToWorld(at);
        if (Den::OnPath(at, 30.) || Walk.InBrook(world))
            continue;
        model(mill + kinds[i % 3] + TEXT(".") + kinds[i % 3], {x, y, Walk.FloorZ(world) - 1.},
              bloom.FRandRange(0., 360.), bloom.FRandRange(.14, .26), false);
    }

    DenLights.Reset();
    for (const auto &glow : Glows)
    {
        auto *light = NewObject<UPointLightComponent>(this);
        AddInstanceComponent(light);
        light->SetupAttachment(DenRoot);
        light->SetMobility(EComponentMobility::Movable);
        light->SetRelativeLocation(glow.At);
        light->bUseInverseSquaredFalloff = false;
        light->SetAttenuationRadius(glow.Radius);
        light->SetIntensity(glow.Power);
        light->SetLightColor(FLinearColor(glow.Tint));
        light->SetCastShadows(false);
        light->RegisterComponent();
        Scenery.Add(light);
        DenLights.Add(light);
    }
    // 院口提灯柱上的四盏灯只做暖色补光，位置与 build_yard.py 写出的清单一致。
    for (const auto &lamp : DenYard::Lanterns)
    {
        auto *light = NewObject<UPointLightComponent>(this);
        AddInstanceComponent(light);
        light->SetupAttachment(DenRoot);
        light->SetMobility(EComponentMobility::Movable);
        light->SetRelativeLocation({lamp[0], lamp[1], lamp[2]});
        light->bUseInverseSquaredFalloff = false;
        light->SetAttenuationRadius(360.f);
        light->SetIntensity(1.1f);
        light->SetLightColor(FLinearColor(FColor(255, 200, 130)));
        light->SetCastShadows(false);
        light->RegisterComponent();
        Scenery.Add(light);
    }
    // 烟囱的炊烟：几团纸艺风格的烟球循环上升，飘向屋后。
    DenSmoke.Reset();
    DenSmokeTime = 0.;
    for (int i = 0; i < 10; ++i)
        if (auto *puff = Form(Orb, {Den::ChimneyX, Den::ChimneyY, Den::ChimneyZ + 8.}, FVector(26.), 0x8c8884, {}, DenRoot))
        {
            puff->SetCastShadow(false);
            DenSmoke.Add(puff);
        }
    BuildPirates();
}

// 推门时主角原地站定，两扇门向屋内转开；门开之后才放行屋内的行走范围。
void APaperStage::OpenDenDoor()
{
    if (Scene != 1 || DenDoorTarget > 0.)
        return;
    if (IsDenPushing()) return;
    Walk.Stop();
    DenAligning = true;
}

void APaperStage::AnimateDen(double dt)
{
    if (DenAligning && FaceInteraction(180.,dt))
    {
        DenAligning = false;
        if (PlayStoryGesture(EStoryGesture::OpenGate)) DenPush = GardenGate::ClipEnd;
        else DenDoorTarget = 1.;
    }
    if (DenPush > 0.)
    {
        DenPush = FMath::Max(0.,DenPush-dt);
        const double elapsed = GardenGate::ClipEnd-DenPush;
        // 指尖碰到门板再推；松手后，门扇依惯性继续打开。
        DenDoorTarget = .12*FMath::SmoothStep(16./30.,35./30.,elapsed)
                      + .88*FMath::SmoothStep(35./30.,GardenGate::ClipEnd,elapsed);
    }
    DenDoorAngle = FMath::FInterpConstantTo(DenDoorAngle, DenDoorTarget, dt, 2.8);
    const double eased = FMath::SmoothStep(0., 1., DenDoorAngle);
    if (DenDoorL)
        DenDoorL->SetRelativeRotation({0., -90. * eased, 0.});
    if (DenDoorR)
        DenDoorR->SetRelativeRotation({0., 90. * eased, 0.});
    if (DenDoorAngle > .85 && !Walk.DenDoorOpen)
    {
        Walk.DenDoorOpen = true;
        Walk.Walls.Add({Den::ToWorld(FVector2D(189., 88.75)), FVector2D(47., 9.05), 12.});
        Walk.Walls.Add({Den::ToWorld(FVector2D(194.9, -81.1)), FVector2D(42.9, 9.), 12.});
    }
    // 进屋后天光不再直接照进封闭的房间，暖光由室内灯接手。
    const auto viewer=Den::ToLocal(Walk.Pos);
    const bool indoors=viewer.X>=Den::RoomX0 && viewer.X<Den::RoomX1-6. && FMath::Abs(viewer.Y)<Den::RoomY;
    DenInside=FMath::FInterpTo(DenInside,indoors?1.:0.,dt,3.);
    if (Sky)
        if (auto *sky = Sky->GetLightComponent())
            sky->SetIntensity(FMath::Lerp(DenWatchBeat>=5 && DenWatchBeat<=8?.76f:2.3f, .5f, float(DenInside)));
    if (Fill)
        if (auto *fill = Cast<UDirectionalLightComponent>(Fill->GetLightComponent()))
            fill->SetIntensity(FMath::Lerp(.45f, .12f, float(DenInside)));
    // 炊烟：每团烟从小变大、越飘越高，寿命末尾缩回去，循环时看不出接缝。
    DenSmokeTime += dt;
    for (int i = 0; i < DenSmoke.Num(); ++i)
    {
        const double t = FMath::Fmod(DenSmokeTime * .16 + double(i) / DenSmoke.Num(), 1.);
        const double fade = FMath::Min(1., t / .1) * FMath::Min(1., (1. - t) / .25);
        // 每团烟的大小与飘动略有不同，免得排成一串等大的珠子。
        const double swell = .85 + .25 * FMath::Sin(i * 2.4 + DenSmokeTime * .9);
        const double wobble = FMath::Sin(DenSmokeTime * 1.3 + i * 1.7);
        // 开头就长得快：相邻两团始终叠在一起，看上去是一股烟而不是一串珠子。
        const double size = FMath::Lerp(34., 92., FMath::Sqrt(t)) * fade * swell;
        DenSmoke[i]->SetRelativeLocation({Den::ChimneyX - t * t * 170. + wobble * 10., Den::ChimneyY + t * t * 230. + wobble * 14.,
                                           Den::ChimneyZ + 8. + t * 380.});
        DenSmoke[i]->SetRelativeScale3D(FVector(FMath::Max(.01, size / 100.)));
    }
    TickDenConcert(dt);
    for (int i=0;i<Pirates.Num();++i)
    {
        auto& pirate=Pirates[i];
        auto* body=pirate.Skin.Get();
        if (!body || (pirate.State!=1 && pirate.State!=2)) continue;
        if (pirate.State==1)
        {
            pirate.Clock+=dt;
            if (pirate.Clock<pirate.StartleLength) continue;
            // 两人共用南侧门道。披风强盗先收回受惊姿势，让靠门的头领先穿过窄口。
            if (pirate.Home.Y < -60. && Pirates[0].Waypoint<3 && Pirates[0].State!=3)
            {
                if (!pirate.Waiting)
                    if (auto* idle=LoadObject<UAnimSequence>(nullptr,*pirate.IdlePath)) body->PlayAnimation(idle,true);
                pirate.Waiting=true;
                continue;
            }
            pirate.Waiting=false;
            UAnimationAsset* run=PirateGaits[i];
            if(!run)run=LoadObject<UAnimSequence>(nullptr,*pirate.RunPath);
            if (!run) continue;
            body->PlayAnimation(run,true);
            pirate.State=2;
        }
        const FVector2D at(body->GetRelativeLocation());
        const auto& route=(i==2 && !ScoutRoute.IsEmpty()) ? ScoutRoute : pirate.EscapeRoute;
        const FVector2D delta=route[pirate.Waypoint]-at;
        const double distance=delta.Size();
        const FVector2D direction=delta.GetSafeNormal();
        const double targetYaw=FMath::RadiansToDegrees(FMath::Atan2(delta.Y,delta.X))-90.;
        const double yaw=FMath::FixedTurn(body->GetRelativeRotation().Yaw,targetYaw,dt*320.);
        const double turnError=FMath::Abs(FMath::FindDeltaAngleDegrees(yaw,targetYaw));
        const double cruise=125.;
        double desired=cruise*FMath::Clamp((85.-turnError)/55.,0.,1.);
        if (pirate.Waypoint==route.Num()-1)
            desired=FMath::Min(desired,FMath::Sqrt(2.*340.*distance));
        pirate.RunSpeed=FMath::FInterpConstantTo(pirate.RunSpeed,desired,dt,340.);
        const double step=FMath::Min(distance,pirate.RunSpeed*dt);
        const FVector2D next=at+direction*step;
        const FVector2D world=Den::ToWorld(next);
        // 行至门口会等门打开，穿过狭窄通道时给阿禾与前面经过的同伴让路。
        bool clear=Walk.ClearScenery(world);
        auto closing=[&](FVector2D other,double radius)
        {
            const double gap=FVector2D::Distance(next,other);
            return gap<radius && gap<FVector2D::Distance(at,other);
        };
        if (closing(Den::ToLocal(Walk.Pos),26.)) clear=false;
        for (const auto& other : Pirates)
            if (&other!=&pirate && other.Skin.IsValid() && other.Skin->IsVisible() && closing(FVector2D(other.Skin->GetRelativeLocation()),24.)) clear=false;
        body->SetRelativeRotation(FRotator(0,yaw,0));
        if (clear) body->SetRelativeLocation(FVector(next,Walk.FloorZ(world)-Den::AnchorZ));
        else pirate.RunSpeed=0.;
        const bool waiting=!clear || (pirate.RunSpeed<1. && turnError<2.);
        // 碰到障碍收步，再启动时沿用同一套混合动作，不会反复跳回跑步第一帧。
        if (PirateGaits[i])
        {
            pirate.GaitWeight=FMath::FInterpConstantTo(pirate.GaitWeight,waiting?0.:pirate.RunSpeed/cruise,dt,4.2);
            if (auto* player=body->GetSingleNodeInstance())
            {
                player->SetBlendSpacePosition(FVector(100.*pirate.GaitWeight,0.,0.));
                player->SetPlayRate(FMath::Lerp(1.,cruise/pirate.AuthoredRunSpeed,pirate.GaitWeight));
            }
        }
        else if (pirate.Waiting!=waiting)
        {
            pirate.Waiting=waiting;
            if (auto* clip=LoadObject<UAnimSequence>(nullptr,*(waiting?pirate.IdlePath:pirate.RunPath)))
                body->PlayAnimation(clip,true);
        }
        if (!PirateGaits[i]) if (auto* player=body->GetSingleNodeInstance())
            player->SetPlayRate(waiting?1.:FMath::Max(turnError>2.?.28:0.,pirate.RunSpeed/cruise));
        if (clear && distance<=step+.01 && ++pirate.Waypoint==route.Num())
        {
            pirate.State=3;
            if (auto* idle=LoadObject<UAnimSequence>(nullptr,*pirate.IdlePath)) body->PlayAnimation(idle,true);
        }
    }
    if (DenStoryPhase==1 && DenConcertClock<0. && !Pirates.IsEmpty() &&
        !Pirates.ContainsByPredicate([](const FPirate& p){return p.State!=3;}))
    {
        // 最后一人走出院门才将屋子交还给探索。
        SetDenStoryState(2);
    }
}

// 强盗屋里的三个海盗：老大叉腰站在长桌头上，披风在桌边数钱，矮子在炉边挠头。
// 站位选在从后墙拱窗和门洞都看得见的地方；UE 里角色正面朝 +Y：0 度背对长桌望向屋内，90 度面向后墙。
void APaperStage::BuildPirates()
{
    Pirates.Reset();
    PirateGaits.Reset();
    struct FCast
    {
        const TCHAR *Name;
        FVector Home;
        double Yaw;
    };
    const FCast cast[] = {
        {TEXT("Chief"), {40., -12., Den::RoomZ0}, 0.},
        {TEXT("Cloak"), {122., -140., Den::RoomZ0}, 90.},
        {TEXT("Dwarf"), {60., 150., Den::RoomZ0}, 90.},
    };
    const FString folder(TEXT("/Game/Characters/Pirates/")), anims(TEXT("/Game/Characters/Pirates/Anim/"));
    for (const auto &c : cast)
    {
        const FString mesh = FString(TEXT("SK_Pirate")) + c.Name;
        auto *skin = LoadObject<USkeletalMesh>(nullptr, *(folder + mesh + TEXT(".") + mesh));
        if (!ensureMsgf(skin, TEXT("缺少海盗网格 %s"), *mesh))
            continue;
        auto &pirate = Pirates.AddDefaulted_GetRef();
        pirate.Home = c.Home;
        pirate.AuthoredRunSpeed=FCString::Strcmp(c.Name,TEXT("Cloak"))==0?110.:FCString::Strcmp(c.Name,TEXT("Dwarf"))==0?96.:100.;
        const FString gait=TEXT("BS_Pirate")+FString(c.Name);
        PirateGaits.Add(LoadObject<UBlendSpace1D>(nullptr,*(anims+gait+TEXT(".")+gait)));
        // 三条路线从桌旁、炉边分别汇入门廊，从左右两个方向绕出院落。
        const double lane=c.Home.Y>50.?32.:-32.;
        const double aisle=c.Home.Y> -60. && c.Home.Y<50.?160.:122.;
        pirate.EscapeRoute={{aisle,c.Home.Y},{aisle,lane},{310.,lane},{466.,lane},
                            {c.Home.Y < -60.?548.:516.,c.Home.Y < -60.?-88.:(c.Home.Y>50.?68.:-4.)}};
        pirate.Yaw = c.Yaw;
        auto clip = [&](const TCHAR *kind) {
            const FString asset = FString(TEXT("AS_Pirate")) + c.Name + TEXT("_") + kind;
            return anims + asset + TEXT(".") + asset;
        };
        pirate.IdlePath = clip(TEXT("Idle"));
        pirate.StartlePath = clip(TEXT("Startle"));
        pirate.RunPath = clip(TEXT("Run"));
        auto *body = NewObject<USkeletalMeshComponent>(this);
        AddInstanceComponent(body);
        body->SetupAttachment(DenRoot);
        body->SetSkeletalMesh(skin);
        body->SetMobility(EComponentMobility::Movable);
        body->SetRelativeLocationAndRotation(c.Home, FRotator(0, c.Yaw, 0));
        body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        body->SetReceivesDecals(false);
        body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        body->RegisterComponent();
        Scenery.Add(body);
        pirate.Skin = body;
        if (auto *idle = LoadObject<UAnimSequence>(nullptr, *pirate.IdlePath))
        {
            body->PlayAnimation(idle, true);
            // 三个人的待机循环错开起播，免得整齐划一地同步摆动。
            body->SetPosition(.55f * Pirates.Num(), false);
        }
        else
            ensureMsgf(false, TEXT("缺少海盗待机动画 %s"), *pirate.IdlePath);
    }
}

// 齐声吓跑强盗：三个海盗同时受惊，一次性动作播完后各自转入逃跑循环。
void APaperStage::ScarePirates()
{
    for (auto &pirate : Pirates)
    {
        if (!pirate.Skin.IsValid())
            continue;
        auto *clip = LoadObject<UAnimSequence>(nullptr, *pirate.StartlePath);
        if (!clip)
            continue;
        pirate.State = 1;
        pirate.Waiting = false;
        pirate.Waypoint = 0;
        pirate.RunSpeed = pirate.GaitWeight = 0.;
        pirate.Clock = 0.;
        pirate.StartleLength = clip->GetPlayLength();
        pirate.Skin->PlayAnimation(clip, false);
    }
}

// 复位：回到各自的站位并恢复待机，翻页重建场景时也会走这条路。
void APaperStage::CalmPirates()
{
    for (auto &pirate : Pirates)
    {
        if (!pirate.Skin.IsValid())
            continue;
        pirate.State = 0;
        pirate.Waiting = false;
        pirate.Waypoint = 0;
        pirate.RunSpeed = pirate.GaitWeight = 0.;
        pirate.Clock = 0.;
        pirate.Skin->SetRelativeLocationAndRotation(pirate.Home, FRotator(0, pirate.Yaw, 0));
        if (auto *idle = LoadObject<UAnimSequence>(nullptr, *pirate.IdlePath))
            pirate.Skin->PlayAnimation(idle, true);
    }
}

void APaperStage::SetPiratesVisible(bool on)
{
    for (auto &pirate : Pirates)
        if (pirate.Skin.IsValid())
            pirate.Skin->SetVisibility(on, true);
}
