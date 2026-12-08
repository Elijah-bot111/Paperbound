#include "PaperStage.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
const FVector Eye(-800, 0, 236);
const FRotator Shot(-10, 0, 0);
constexpr float Field = 58.f;
constexpr uint32 Bark = 0x80563b, Wood = 0xb17c53, Gold = 0xe6b763, Sage = 0x748568, Navy = 0x414560,
                 Cream = 0xf7dfae, Skin = 0xe4ab7c, Hair = 0x604133, Leather = 0x985b40, Boot = 0x634837;
} // namespace
// 原生资产在构造时建立烘焙引用，关卡插画由打包目录一同烘焙。
APaperStage::APaperStage()
{
    PrimaryActorTick.bCanEverTick = true;
    auto *root = CreateDefaultSubobject<USceneComponent>(TEXT("StageRoot"));
    SetRootComponent(root);
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("StoryCamera"));
    Camera->SetupAttachment(root);
    Camera->SetFieldOfView(Field);
    Camera->SetAspectRatio(16.f / 9);
    Camera->bConstrainAspectRatio = true;
    Camera->SetRelativeLocationAndRotation(Eye, Shot);
    MusicA = CreateDefaultSubobject<UAudioComponent>(TEXT("MusicA"));
    MusicA->SetupAttachment(root);
    MusicA->bAutoActivate = false;
    MusicA->bIsUISound = true;
    MusicB = CreateDefaultSubobject<UAudioComponent>(TEXT("MusicB"));
    MusicB->SetupAttachment(root);
    MusicB->bAutoActivate = false;
    MusicB->bIsUISound = true;
    StoryVoice = CreateDefaultSubobject<UAudioComponent>(TEXT("StoryVoice"));
    StoryVoice->SetupAttachment(root);
    StoryVoice->bAutoActivate = false;
    StoryVoice->bIsUISound = true;
    StoryVoice->bAllowSpatialization = false;
    Painted = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("PaintedTerrain"));
    Painted->SetupAttachment(root);
    Painted->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Painted->SetCastShadow(false);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> a(TEXT("/Engine/BasicShapes/Sphere")),
        b(TEXT("/Engine/BasicShapes/Cube")), c(TEXT("/Engine/BasicShapes/Cylinder")),
        d(TEXT("/Engine/BasicShapes/Cone"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> floor(TEXT("/Engine/BasicShapes/Plane"));
    Forms = {a.Object, b.Object, c.Object, d.Object, floor.Object};
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> clay(
        TEXT("/Engine/BasicShapes/BasicShapeMaterial"));
    Clay = clay.Object;
}
// 两束较软的暖光与天光色补光塑造木偶体积，避免背光处一片黑。
void APaperStage::BeginPlay()
{
    Super::BeginPlay();
    const TCHAR *names[] = {TEXT("Attic"), TEXT("Bremen"), TEXT("Shop"), TEXT("Stars"), TEXT("T_GrandmasBook")};
    for (auto n : names)
        Pages.Add(LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Paint/%s.%s"), n, n)));
    Pages.Add(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Story/T_BremenSquare.T_BremenSquare")));
    Pages.Add(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Story/T_BremenChronicle.T_BremenChronicle")));
    if (auto *paperClay = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Paint/StoryClay.StoryClay")))
        Clay = paperClay;
    CanvasMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Paint/PageLight.PageLight"));
    MakeAtmosphere();
    ShadowInk = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Paint/ContactInk.ContactInk"));
    Keep = true;
    MakeChild();
    Keep = false;
    Open(0);
}
void APaperStage::EndPlay(const EEndPlayReason::Type reason)
{
    Walk.Stop();
    Super::EndPlay(reason);
}
// 同色表面共享材质实例，切章只释放本章前景组件。
UMaterialInstanceDynamic *APaperStage::Pigment(uint32 c)
{
    if (auto *item = Colors.Find(c))
        return *item;
    auto *m = UMaterialInstanceDynamic::Create(Clay, this);
    m->SetVectorParameterValue(TEXT("Color"), FLinearColor(FColor(c >> 16, (c >> 8) & 255, c & 255)));
    Colors.Add(c, m);
    return m;
}
USceneComponent *APaperStage::Joint(FVector pos, USceneComponent *parent)
{
    auto *j = NewObject<USceneComponent>(this);
    AddInstanceComponent(j);
    j->SetupAttachment(parent ? parent : GetRootComponent());
    j->SetRelativeLocation(pos);
    j->RegisterComponent();
    if (!Keep)
        Scenery.Add(j);
    return j;
}
// 尺寸用厘米表示，几何形状的中心与承重点分开，便于手脚绕关节摆动。
UStaticMeshComponent *APaperStage::Form(Shape s, FVector p, FVector dims, uint32 col, FRotator rot,
                                        USceneComponent *parent)
{
    auto *m = NewObject<UStaticMeshComponent>(this);
    AddInstanceComponent(m);
    m->SetupAttachment(parent ? parent : GetRootComponent());
    m->SetStaticMesh(Forms[s]);
    m->SetMaterial(0, Pigment(col));
    m->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    m->SetRelativeLocationAndRotation(p, rot);
    m->SetRelativeScale3D(dims / 100.);
    m->RegisterComponent();
    if (!Keep)
        Scenery.Add(m);
    return m;
}
void APaperStage::Rod(FVector a, FVector b, double w, uint32 col, USceneComponent *parent)
{
    auto v = b - a;
    Form(Tube, (a + b) * .5, {w, w, v.Size()}, col, FRotationMatrix::MakeFromZ(v).Rotator(), parent);
}
UTexture2D *APaperStage::Art(int p) const
{
    return Pages.IsValidIndex(p) ? Pages[p].Get() : nullptr;
}
// 把绘画按摄像机射线投到可行走地面，再连续折向远景，使近地脚步和物体具有真实透视。
void APaperStage::SetPainting()
{
    TArray<FVector> v, n;
    TArray<int32> tris;
    TArray<FVector2D> uv;
    TArray<FLinearColor> colors;
    TArray<FProcMeshTangent> tangents;
    constexpr int nx = 44, ny = 64;
    const double w = FMath::Tan(FMath::DegreesToRadians(Field * .5f));
    const auto basis = FRotationMatrix(Shot);
    for (int j = 0; j <= ny; ++j)
        for (int i = 0; i <= nx; ++i)
        {
            const double u = -.18 + 1.36 * i / nx, t = -.2 + 1.4 * j / ny;
            FVector dir = basis.GetUnitAxis(EAxis::X) + basis.GetUnitAxis(EAxis::Y) * ((u - .5) * 2 * w) +
                          basis.GetUnitAxis(EAxis::Z) * ((.5 - t) * 2 * w * 9 / 16);
            const double depth = dir.Z < -.0001 ? FMath::Min(3700., -Eye.Z / dir.Z) : 3700.;
            v.Add(Eye + dir * depth);
            uv.Add({FMath::Clamp(.035 + .93 * u, 0., 1.), FMath::Clamp(.035 + .93 * t, 0., 1.)});
            n.Add(FVector::UpVector);
            if (i < nx && j < ny)
            {
                int a = j * (nx + 1) + i;
                tris.Append({a, a + nx + 1, a + 1, a + 1, a + nx + 1, a + nx + 2});
            }
        }
    Painted->CreateMeshSection_LinearColor(0, v, tris, n, uv, colors, tangents, false);
    if (CanvasMaterial && Art(Scene))
    {
        auto *m = UMaterialInstanceDynamic::Create(CanvasMaterial, this);
        m->SetTextureParameterValue(TEXT("Illustration"), Art(Scene));
        Painted->SetMaterial(0, m);
    }
}
void APaperStage::Person(FVector p, bool girl)
{

    Listener = Joint(p);
    BaseListenerYaw = -138;
    Shadow({0, 0, .7}, {49, 44}, Listener);
    Listener->SetRelativeRotation({0, BaseListenerYaw, 0});
    auto *h = Listener.Get();
    uint32 cloth = girl ? 0xb46d52 : 0x747c77;
    for (int s : {-1, 1})
        Form(Orb, {3, s * 8., 7}, {21, 13, 14}, Boot, {}, h);
    Sculpt(h, {0, 0, 0},
           {{11, .3, .3, 0},
            {11, 17, 21, 0},
            {15, 18, 21, 0},
            {28, 15, 18.5, -1},
            {41, 12, 15, 0},
            {48, 13, 16, 1},
            {52, 11, 12, 0},
            {55, 6, 7, 0},
            {55, .3, .3, 0}},
           cloth);
    Form(Orb, {0, 0, 55}, {12, 13, 15}, Skin, {}, h);
    Form(Orb, {0, 0, 68}, {31, 32, 34}, Skin, {}, h);
    Form(Orb, {-4, 0, 78}, {34, 36, 22}, girl ? 0xc07f61 : 0xb8aaa1, {}, h);
    Form(Orb, {15, 0, 68}, {7, 7, 8}, Skin, {}, h);
    for (int s : {-1, 1})
    {
        Form(Orb, {13, s * 7., 70}, {4, 3, 4}, Boot, {}, h);
        Form(Orb, {2, s * 18., 43}, {11, 12, 29}, cloth, {}, h);
        Form(Orb, {6, s * 18., 31}, {10, 10, 11}, Skin, {}, h);
    }
    if (!girl)
    {
        for (int side : {-1, 1})
        {
            for (int i = 0; i < 8; i++)
            {
                double a = 2 * PI * i / 8, b = 2 * PI * (i + 1) / 8;
                Rod({14.2, side * 6.6 + 4 * FMath::Cos(a), 70 + 3.8 * FMath::Sin(a)},
                    {14.2, side * 6.6 + 4 * FMath::Cos(b), 70 + 3.8 * FMath::Sin(b)}, .8, Gold, h);
            }
        }
        Form(Orb, {-17, 0, 76}, {16, 18, 16}, 0xb8aaa1, {}, h);
        Form(Block, {15, 0, 36}, {3, 24, 27}, Leather, {}, h);
    }
    else
    {
        Form(Orb, {12, 17, 24}, {21, 21, 16}, Wood, {}, h);
        Form(Orb, {12, 17, 30}, {18, 18, 5}, Bark, {}, h);
    }
}
void APaperStage::Table(FVector p, double w)
{
    Shadow(p + FVector(0, 0, .7), {83, w + 21});
    for (int sx : {-1, 1})
        for (int sy : {-1, 1})
            Rod(p + FVector(sx * 22., sy * (w * .5 - 7), 2), p + FVector(sx * 22., sy * (w * .5 - 7), 47), 8,
                Bark);
    Form(Block, p + FVector(0, 0, 50), {60, w, 7}, Wood);
    Form(Block, p + FVector(0, 0, 45), {53, w - 7, 7}, Bark);
    Walk.Walls.Add({{p.X, p.Y}, {30, w * .5}});
}
void APaperStage::Lamp(FVector p)
{
    Walk.Walls.Add({{p.X,p.Y},{10,10}});
    Form(Tube, p + FVector(0, 0, 3), {20, 20, 6}, Bark);
    Rod(p, p + FVector(0, 0, 58), 4, Wood);
    Form(Tube, p + FVector(0, 0, 59), {17, 17, 4}, Bark);
    Form(Tube, p + FVector(0, 0, 68), {13, 13, 16}, 0xffd28b);
    Form(Taper, p + FVector(0, 0, 80), {23, 23, 11}, Bark);
}
void APaperStage::Book(FVector p)
{
    for (int s : {-1, 1})
    {
        Form(Block, p + FVector(0, s * 13., 0), {38, 27, 3}, Navy, {0, 0, s * 6.});
        Form(Block, p + FVector(0, s * 13., 2.3), {35, 25, 3}, Cream, {0, 0, s * 6.});
        for (int j = 0; j < 4; j++)
            Form(Block, p + FVector(-9 + j * 5, s * 13., 4.4), {.7, 15, 1}, 0xbba788, {0, 0, s * 6.});
    }
    Form(Block, p + FVector(0, 0, 4), {42, 2, 1}, Leather);
}
void APaperStage::Fence(FVector p, int count)
{
    for (int i = 0; i < count; i++)
    {
        auto a = p + FVector(0, i * 35., 0);
        Form(Block, a + FVector(0, 0, 22), {7, 6, 45}, Wood);
        Form(Taper, a + FVector(0, 0, 48), {8, 8, 7}, Wood);
    }
    for (int z : {16, 32})
        Rod(p + FVector(0, 0, z), p + FVector(0, (count - 1) * 35., z), 4, Bark);
    Walk.Walls.Add({{p.X, p.Y + (count - 1) * 17.5}, {4, (count - 1) * 17.5 + 4}});
}

void APaperStage::Shadow(FVector p, FVector2D size, USceneComponent *parent)
{
    if (!ShadowInk)
        return;
    auto *m = Form(static_cast<Shape>(4), p, {size.X, size.Y, 1}, 0x534738, {}, parent);
    m->SetMaterial(0, ShadowInk);
    m->SetCastShadow(false);
}
