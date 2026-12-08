#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequence.h"
#include "Animation/BlendSpace1D.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PaperStage.h"
#include "ProceduralMeshComponent.h"

// 截面由下到上依次给出高度、前后半径、左右半径和前向偏心量；连续法线让衣褶与身体保持圆润。
UProceduralMeshComponent *APaperStage::Sculpt(USceneComponent *parent, FVector pos,
                                              const TArray<FTurnedSection> &rings, uint32 col, FRotator angle,
                                              int slices)
{
    auto *mesh = NewObject<UProceduralMeshComponent>(this);
    AddInstanceComponent(mesh);
    mesh->SetupAttachment(parent ? parent : GetRootComponent());
    mesh->SetRelativeLocationAndRotation(pos, angle);
    mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    TArray<FVector> v, n;
    TArray<int32> ix;
    TArray<FVector2D> uv;
    TArray<FLinearColor> colors;
    TArray<FProcMeshTangent> tangents;
    for (int r = 0; r < rings.Num(); r++)
    {
        auto p = rings[r];
        auto prev = rings[FMath::Max(r - 1, 0)], next = rings[FMath::Min(r + 1, rings.Num() - 1)];
        for (int j = 0; j <= slices; j++)
        {
            double a = 2 * PI * j / slices, cs = FMath::Cos(a), sn = FMath::Sin(a);
            v.Add({p.Offset + p.Depth * cs, p.Width * sn, p.Height});
            FVector around(-p.Depth * sn, p.Width * cs, 0),
                up(next.Offset - prev.Offset + (next.Depth - prev.Depth) * cs, (next.Width - prev.Width) * sn,
                   next.Height - prev.Height);
            n.Add(FVector::CrossProduct(around, up).GetSafeNormal());
            uv.Add({double(j) / slices,
                    (p.Height - rings[0].Height) / FMath::Max(1., rings.Last().Height - rings[0].Height)});
            if (j < slices && r + 1 < rings.Num())
            {
                int a0 = r * (slices + 1) + j;
                ix.Append({a0, a0 + slices + 1, a0 + 1, a0 + 1, a0 + slices + 1, a0 + slices + 2});
            }
        }
    }
    mesh->CreateMeshSection_LinearColor(0, v, ix, n, uv, colors, tangents, false);
    mesh->SetMaterial(0, Pigment(col));
    mesh->RegisterComponent();
    if (!Keep)
        Scenery.Add(mesh);
    return mesh;
}
namespace
{
constexpr uint32 Coat = 0x6e8064, Hem = 0x63755d, Skin = 0xe6ac82, Hair = 0x79543c, HairDark = 0x644631,
                 Cap = 0x4d506a, CapEdge = 0x42465b, Boot = 0x69513f, Leather = 0x9b5f41, Brass = 0xd3ad68;
}
// 头发包住后脑，帽冠有收束的分片，衣摆、领口和外套背缝均随躯干移动。
USkeletalMeshComponent* APaperStage::HeroSkin() const {return AheMesh;}
void APaperStage::MakeChild()
{
    Character = Joint({0, 0, 0});
    Character->SetRelativeScale3D(FVector(HeroScale));
    auto* skin = LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Characters/Ahe/AutoRig/SK_AheARP.SK_AheARP"));
    IdleClip = LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Ahe/AutoRig/AheARP_Idle.AheARP_Idle"));
    WalkClip = LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Ahe/AutoRig/AheARP_Walk.AheARP_Walk"));
    if (skin && IdleClip && WalkClip)
    {
        AheMesh = NewObject<USkeletalMeshComponent>(this);
        AddInstanceComponent(AheMesh);
        AheMesh->SetupAttachment(Character);
        AheMesh->SetSkeletalMesh(skin);
        AheMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        // 特写切到手或书页时，角色离开画面也要继续评估骨骼。
        AheMesh->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        AheMesh->RegisterComponent();
        Gaits=LoadObject<UBlendSpace1D>(nullptr,TEXT("/Game/Characters/Ahe/AutoRig/BS_AheGaits.BS_AheGaits"));
        AheMesh->PlayAnimation(Gaits ? static_cast<UAnimationAsset*>(Gaits.Get()) : IdleClip.Get(),true);
        Shadow({-2,0,.5},{44,36},Character);
        return;
    }
    Character->SetRelativeScale3D(FVector(1.14*HeroScale));
    Shadow({-4, 0, .55}, {55, 42}, Character);
    Torso = Joint({0, 0, 42}, Character);
    Sculpt(Torso, {0, 0, 0},
           {{-6, .1, .1, 0},
            {-6, 16.8, 19.8, -2},
            {-4, 17, 20, -2},
            {0, 16.8, 19.6, -2},
            {10, 13, 16.5, -.5},
            {20, 12.5, 15.8, 0},
            {27, 12.4, 16.8, 0},
            {30, 11.4, 14, 1},
            {33, 7.5, 8, 1},
            {33, .1, .1, 1}},
           Coat);
    Sculpt(Torso, {0, 0, 0}, {{-5.8, 16.95, 19.9, -2}, {-4.4, 17.15, 20.1, -2}}, Hem);
    Rod({-12.2, 0, 27}, {-15.3, 0, 7}, .85, Hem, Torso);
    Sculpt(Torso, {0, 0, 0}, {{28, 10, 11, 0}, {29.4, 13, 13, 0}, {32.5, 10.4, 10.7, 1}, {33, 8, 9, 1}},
           0x8b9573);
    Form(Orb, {2, 0, 39}, {14, 15, 17}, Skin, {}, Torso);
    Sculpt(Torso, {0, 0, 0},
           {{36, .2, .2, 4},
            {37.2, 8.4, 8.2, 5},
            {40, 13.2, 13, 3.5},
            {45, 15.7, 15.7, 2},
            {50.5, 16.2, 16.3, 1},
            {56, 14.8, 16, 0},
            {59.5, 11.1, 12.9, 0},
            {61, .1, .1, 0}},
           Skin);
    Form(Orb, {16.8, 0, 45.5}, {7, 7, 7}, Skin, {}, Torso);
    Form(Orb, {-4.8, 0, 49}, {28.4, 33.7, 30}, HairDark, {}, Torso);
    for (int s : {-1, 1})
    {
        Form(Orb, {2, s * 15.5, 45}, {7, 4.8, 9}, Skin, {}, Torso);
        Form(Orb, {14.4, s * 7.2, 48.3}, {3.4, 3.2, 4}, 0x4b3a34, {}, Torso);
        Form(Orb, {15.8, s * 7.5, 49.25}, {1, 1, 1}, 0xffe4bc, {}, Torso);
        Rod({13.5, s * 5.6, 51.6}, {12.8, s * 9., 51.4}, 1.1, HairDark, Torso);
    }
    for (int i = 0; i < 21; i++)
    {
        double a = .74 + i * (2 * PI - 1.48) / 20, depth = FMath::Cos(a), wave = FMath::Sin(i * 2.7);
        double z = 50 + 4 * depth + 1.9 * wave;
        Form(Orb, {14.2 * depth - 2, 15.2 * FMath::Sin(a), z}, {8.5, 7.7, 13 + 2 * wave},
             i % 4 ? Hair : 0x876145, {14 * wave, 0, 9 * wave}, Torso);
    }
    Sculpt(Torso, {-2, 0, 0},
           {{53, 13, 16, 1},
            {54.5, 18, 18.5, 0},
            {57, 20, 20, -.3},
            {61, 20.3, 20.6, -1.6},
            {65, 16.5, 17.8, -2.4},
            {68, 8.8, 10, -2.7},
            {69, .2, .2, -2.8}},
           Cap, {0, 0, -6});
    Form(Orb, {10.6, 0, 55.6}, {24.3, 34.5, 3.5}, CapEdge, {-4, 0, -3}, Torso);
    for (int i = 0; i < 6; i++)
    {
        double a = i * PI / 3 + .22;
        FVector tip(-4, 0, 68.6), mid(-3 + 15.4 * FMath::Cos(a), 16.5 * FMath::Sin(a), 65),
            edge(-2 + 19 * FMath::Cos(a), 19.2 * FMath::Sin(a), 59);
        Rod(tip, mid, .52, 0x64667c, Torso);
        Rod(mid, edge, .62, 0x626478, Torso);
    }
    Form(Orb, {-5, 0, 69}, {4, 4, 2.7}, CapEdge, {}, Torso);
    for (int side : {-1, 1})
    {
        auto *arm = Joint({1, side * 14.4, 25}, Torso);
        Arms.Add(arm);
        Sculpt(arm, {0, 0, 0},
               {{-21, 4.2, 4.3, 1.8},
                {-20, 5.4, 5.6, 1.2},
                {-13, 5.1, 5.8, .1},
                {-6, 5.8, 6.3, -1},
                {-1, 5.4, 6.3, -1},
                {3, 3.3, 4.3, -1},
                {4, .1, .1, -1}},
               Coat, {0, 0, side * 7.});
        Form(Orb, {2.4, side * 1., -23.3}, {7.5, 8.3, 10}, Skin, {}, arm);
        auto *leg = Joint({0, side * 7.4, 39}, Character);
        Legs.Add(leg);
        Sculpt(leg, {0, 0, 0},
               {{-20, 6, 6, -.2}, {-16, 7.2, 6.9, 0}, {-4, 7.5, 7.1, 0}, {.5, 6.5, 6.4, 0}, {1, .1, .1, 0}},
               0x7f705b);
        auto *knee = Joint({0, 0, -18}, leg);
        Shins.Add(knee);
        Sculpt(knee, {0, 0, 0}, {{-11.5, 5.6, 5.2, 0}, {-8, 6.7, 6.2, .2}, {-6, 6.1, 6.5, 0}, {1, 6.3, 6.8, 0}},
               0x81735e);
        Sculpt(knee, {0, 0, 0},
               {{-18, .1, .1, 3},
                {-17.8, 10.1, 6, 3},
                {-15.8, 10.4, 6.1, 3},
                {-13.2, 9.5, 6.2, 2.7},
                {-11.1, 6.7, 5.8, .4},
                {-6.8, 6, 5.5, 0},
                {-5.8, 6.2, 5.9, 0}},
               Boot);
        Form(Orb, {3.4, 0, -17.7}, {21, 12.6, 3.6}, 0x554438, {}, knee);
    }
    Rod({-9, -12, 29}, {-17, 1, 13}, 3, Leather, Torso);
    Rod({-17, 1, 13}, {-16, 11, 1}, 3, Leather, Torso);
    Rod({9, -10, 28}, {14, 1, 14}, 2.8, Leather, Torso);
    Rod({14, 1, 14}, {7, 14, 1}, 2.8, Leather, Torso);
    Sculpt(Torso, {-15, 9, 0},
           {{-8, 2, 9, 0}, {-7, 4.2, 11, 0}, {7, 4.8, 11, 0}, {10, 3.9, 10.7, 0}, {10.5, .1, .1, 0}}, Leather,
           {0, -8, 0});
    Form(Block, {-16, 9, 10}, {6.3, 18.1, 4}, 0xe5d1a5, {0, -8, 0}, Torso);
    Form(Block, {-20.1, 9, 1.5}, {1.8, 3, 4}, Brass, {}, Torso);
    for (int i = 0; i < 3; i++)
        Form(Orb, {13, 0, 24 - i * 7.}, {2.1, 2.6, 2.6}, Brass, {}, Torso);
}
