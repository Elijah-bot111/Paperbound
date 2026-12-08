#pragma once
#include "GameFramework/Actor.h"
#include "StoryMovement.h"
#include "DenLayout.h"
#include "PaperStage.generated.h"

enum class EStoryGesture : uint8 { TurnPage, PlayTune, FitShoe, TendLamp, OpenGate };

struct FTurnedSection
{
    double Height, Depth, Width, Offset;
};
// 用同一个旋转中心连接两台机位，镜头不会直线穿过阿禾。
FVector BlendEye(FVector start, FVector end, FVector pivot, double t);
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class UCameraComponent;
class ADirectionalLight;
class ASkyLight;
class AExponentialHeightFog;
class USkeletalMeshComponent;
class UAnimSequence;
class UBlendSpace1D;
class ULevelStreamingDynamic;
class UAudioComponent;
struct FCutscene;
enum class ECutscene : uint8;
class USoundWave;
struct FCutsceneShot;
class UProceduralMeshComponent;
class UPointLightComponent;
struct FStreamableHandle;

// 负责绘本投影、可绕行的前景、立体人物和实际摄像机。
UCLASS()
class APaperStage : public AActor
{
    GENERATED_BODY()
  public:
    static constexpr double HeroScale = .84;
    APaperStage();
    void BeginPlay() override;
    void EndPlay(const EEndPlayReason::Type reason) override;
    void Tick(float dt) override;
    void Open(int page);
    void RestoreHeroPose(FVector2D position,double yaw);
    void Aim(double yawDelta, double pitchDelta=0.);
    void Zoom(double steps);
    void ToggleIslandView();
    void LandOnPage();
    bool IsOverlooking() const { return Overview; }
    bool FaceInteraction(double targetYaw, double dt);
    void OpenDenDoor();
    void SetDenStoryState(int phase);
    void SetDenWatchBeat(int beat);
    bool IsDenConcertPlaying() const { return DenConcertClock>=0.; }
    bool IsDenDoorOpen() const { return DenDoorAngle > .85; }
    bool IsDenPushing() const { return DenAligning || DenPush > 0.; }
    FVector2D DenDoorDock() const { return Den::ToWorld(FVector2D(268., 0.)); }
    FVector DenDoorMark() const { return Den::ToWorld(FVector(262., -62., 172.)); }
    FVector LocationOf(int spot) const;
    FVector2D Approach(int spot) const;
    int Nearest() const;
    void Greet(int spot);
    void Reflect(int progress, int choice);
    void LayOutMementos(int mask);
    UTexture2D *Art(int page) const;
    USkeletalMeshComponent* HeroSkin() const;
    bool PlayStoryGesture(EStoryGesture gesture,bool backwards=false);
    void StopStoryGesture();
    bool IsStoryGesturePlaying() const {return GestureClip!=nullptr;}
    FVector StoryGestureHand(bool left) const;
    FVector StoryPageContact() const;
    void PoseStoryPage(double elapsed,bool foldCover=false);
    FVector PrepareStoryHandProps(EStoryGesture gesture);
    void PoseStoryHandProps(EStoryGesture gesture,double elapsed);
    void ClearStoryHandProps();
    bool CanPushGardenGate() const;
    FVector GardenLatchContact() const;
    FVector2D GardenGateApproach() const;
    void PoseGardenGate(double elapsed);
    void StartStoryCamera(EStoryGesture gesture,FVector worldContact,double durationSeconds);
    void EndStoryCamera(bool immediate=false);
    void StartCutsceneCamera(const FCutscene *cutscene);
    void EndCutsceneCamera(bool immediate=false);
    void SetCutsceneTime(double t);
    void PoseAnimalsForCutscene(const FCutscene *cutscene, double time, double timelineRate);
    void EndAnimalTracks();
    void SetHeroHidden(bool hidden);
    void BuildPrologueProps();
    bool IsCutsceneCameraActive() const { return CutsceneActive && !CutsceneReturning; }
    double FacingOf(int spot) const;
    void PlayMusic(int track,float fade=1.6f);
    void SetMusicEnabled(bool on);
    void PrepareStoryVoices(ECutscene id, int ending);
    double StoryVoiceDuration(int line) const;
    void PlayStoryVoice(int line, double startSeconds);
    void StopStoryVoice();
    // 强盗屋里的三个海盗：待机常驻，受惊与逃跑由第二幕的过场驱动。
    struct FPirate
    {
        TWeakObjectPtr<USkeletalMeshComponent> Skin;
        FString IdlePath, StartlePath, RunPath;
        FVector Home = FVector::ZeroVector;
        double Yaw = 0., Clock = 0., StartleLength = 0.;
        TArray<FVector2D> EscapeRoute;
        int Waypoint = 0;
        bool Waiting = false;
        double RunSpeed = 0., AuthoredRunSpeed = 100., GaitWeight = 0.;
        int State = 0; // 0 待机，1 受惊，2 沿通道逃跑，3 在院外停下
    };
    TArray<FPirate> Pirates;
    void ScarePirates();
    void CalmPirates();
    void SetPiratesVisible(bool on);
    StoryMovement Walk;
    FVector2D Axis = FVector2D::ZeroVector;
    int Scene = 0;
    bool Walking = true;

  private:
    friend class FDenApproachRouteTest;
    UPROPERTY() TObjectPtr<UCameraComponent> Camera;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Painted;
    UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Forms;
    UPROPERTY() TArray<TObjectPtr<UTexture2D>> Pages;
    UPROPERTY() TObjectPtr<UMaterialInterface> Clay;
    UPROPERTY() TObjectPtr<UMaterialInterface> CanvasMaterial;
    UPROPERTY() TMap<uint32, TObjectPtr<UMaterialInstanceDynamic>> Colors;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Scenery;
    UPROPERTY() TObjectPtr<USceneComponent> Character;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> AheMesh;
    UPROPERTY() TObjectPtr<UAnimSequence> IdleClip;
    UPROPERTY() TObjectPtr<UAnimSequence> WalkClip;
    UPROPERTY() TObjectPtr<UBlendSpace1D> Gaits;
    bool ClosingLeaf = false;
    UPROPERTY() TObjectPtr<UAnimSequence> GestureClip;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> StoryWorkbench;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> StoryHandTool;
    FVector StoryToolRest=FVector::ZeroVector;
    void DressStoryHandProps();
    UPROPERTY() TObjectPtr<USceneComponent> Torso;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Arms;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Legs;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Shins;
    UPROPERTY() TObjectPtr<USceneComponent> Listener;
    UPROPERTY() TObjectPtr<USceneComponent> Traveller;
    double Homeward = 0;
    FVector Marks[3];
    FVector2D Stops[3];
    double Elapsed = 0, GreetTime = -10, BaseListenerYaw = 0;
    double Look = 0, CameraYaw = 0, Pitch = -14, TargetPitch = -14, Arm = 390, TargetArm = 390;
    double SafeArm = 390, Arrival = 0, VistaBlend = 0;
    bool Overview = false;
    FVector FollowPivot = FVector::ZeroVector;
    void UpdateCamera(double dt);
    void UpdateStoryCamera(double dt);
    void UpdateCutsceneCamera(double dt);
    void CutsceneFrame(const FCutsceneShot &shot,FVector &anchor,FVector &forward,FVector &right) const;
    FVector SafeStoryEye(FVector anchor,FVector eye,bool checkGround=true) const;
    struct FStoryShot
    {
        bool Active=false,Returning=false;
        EStoryGesture Gesture=EStoryGesture::TurnPage;
        FVector Contact=FVector::ZeroVector,Forward=FVector::ForwardVector,Right=FVector::RightVector;
        FTransform From=FTransform::Identity,Normal=FTransform::Identity;
        float FromFov=66.f,NormalFov=66.f;
        double Clock=0.,Length=0.;
    } StoryShot;
    const FCutscene *CutsceneData=nullptr;
    double CutsceneTime=0.,CutsceneReturnClock=0.;
    int CutsceneIndex=INDEX_NONE;
    bool CutsceneActive=false,CutsceneReturning=false,CutsceneLastValid=false;
    FTransform CutsceneFrom=FTransform::Identity,CutsceneLast=FTransform::Identity;
    float CutsceneFromFov=66.f,CutsceneLastFov=66.f;
    UPROPERTY() TObjectPtr<UAudioComponent> MusicA;
    UPROPERTY() TObjectPtr<UAudioComponent> StoryVoice;
    UPROPERTY() TArray<TObjectPtr<USoundWave>> StoryVoiceClips;
    UPROPERTY() TObjectPtr<UAudioComponent> MusicB;
    TObjectPtr<UAudioComponent> MusicCurrent=nullptr;
    int MusicTrack=INDEX_NONE;
    bool MusicEnabled=true;
    // 循环轨已归一到 RMS 0.12；压到 0.30 让音乐留在拨弦音效之下，不盖住提示音。
    float MusicVolume=.30f;
    float SpeechBedLevel=1.f;
    void UpdateSpeechBed(float dt);
    void BuildIsland();
    void BuildDen();
    void BuildDenWindowGallery();
    void BuildPirates();
    void AnimateDen(double dt);
    void TickDenConcert(double dt);
    void FrameDenConcert();
    UPROPERTY() TArray<TObjectPtr<UBlendSpace1D>> PirateGaits;
    UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> ConcertAnimals;
    UPROPERTY() TObjectPtr<UAudioComponent> ConcertVoice;
    int DenStoryPhase=0, DenWatchBeat=-1;
    TArray<FVector2D> ScoutRoute;
    double DenConcertClock=-1.;
    UPROPERTY() TObjectPtr<USceneComponent> DenRoot;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> DenDoorL;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> DenDoorR;
    UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> DenLights;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> DenSmoke;
    double DenSmokeTime = 0.;
    bool DenAligning = false;
    double PivotStride = 0.;
    double DenDoorAngle = 0., DenDoorTarget = 0., DenPush = 0., DenInside = 0., ShownZ = 0.;
    void MakeAtmosphere();
    void DressAtmosphere();
    UPROPERTY() TObjectPtr<ADirectionalLight> Sun;
    UPROPERTY() TObjectPtr<ADirectionalLight> Fill;
    UPROPERTY() TObjectPtr<ASkyLight> Sky;
    UPROPERTY() TObjectPtr<AExponentialHeightFog> Haze;
    void BuildAtticRoom();
    void PlaceAtticFurniture();
    UPROPERTY() TObjectPtr<UStaticMeshComponent> TurningLeaf;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> FoldingCover;
    void PlantLeaves();
    void AnimateLeaves();
    UPROPERTY() TArray<TObjectPtr<UProceduralMeshComponent>> Leaves;
    int MementosOnDisplay=0;
    bool Keep = false, RewardShown = false, GiftShown = false;
    // 前传：主角不出镜，动物由过场轨道摆位。
    bool HeroHidden = false, AnimalTracks = false;
    enum Shape
    {
        Orb,
        Block,
        Tube,
        Taper
    };
    UMaterialInstanceDynamic *Pigment(uint32 color);
    USceneComponent *Joint(FVector pos, USceneComponent *parent = nullptr);
    UStaticMeshComponent *Form(Shape shape, FVector pos, FVector dims, uint32 color, FRotator rot = {},
                               USceneComponent *parent = nullptr);
    void Rod(FVector start, FVector end, double width, uint32 color, USceneComponent *parent = nullptr);
    UProceduralMeshComponent *Sculpt(USceneComponent *parent, FVector pos, const TArray<FTurnedSection> &rings,
                                     uint32 color, FRotator angle = {}, int slices = 24);
    void SetPainting();
    void ShowMill(bool show);
    void AnimateMill(double dt);
    UPROPERTY() TObjectPtr<ULevelStreamingDynamic> MillLevel;
    TSharedPtr<FStreamableHandle> MillFacadeAssets;
    bool MillFacadePrepared=false;
    TWeakObjectPtr<AActor> MillSails, MillGate;
    TWeakObjectPtr<AActor> GateIron,GateHandle;
    bool GardenGateReleased=false;
    double GardenRequestedAngle=GardenGate::Closed,GardenHandlePitch=0.,GardenPoseTime=-1.;
    void SwingGardenGate(double target);
    void UpdateGateGeometry() const;
    bool MillActorsReady = false;
    void Shadow(FVector p, FVector2D size, USceneComponent *parent = nullptr);
    UPROPERTY() TObjectPtr<UMaterialInterface> ShadowInk;
    void MakeChild();
    struct FRoamingAnimal
    {
        TWeakObjectPtr<USceneComponent> Root;
        TWeakObjectPtr<USkeletalMeshComponent> Skin;
        FVector2D Position;
        TArray<FVector2D> Destinations, Route;
        int GoingTo=INDEX_NONE, LastPlace=INDEX_NONE, PreviousPlace=INDEX_NONE;
        double Yaw=0., Speed=0., Cruise=0., Wait=0., HalfLine=0., Radius=0.;
        double TrackAt=-1.;
        FRandomStream Random;
    };
    UPROPERTY() TObjectPtr<UAnimSequence> CatLeap;
    UPROPERTY() TObjectPtr<UBlendSpace1D> CatGait;
    TArray<FRoamingAnimal> Animals;
    void MakeMillAnimals();
    void TickAnimals(double dt);
    bool AnimalCanStand(int index,FVector2D pos,double yaw) const;
    bool AnimalCanCross(int index,FVector2D from,FVector2D to) const;
    bool PlanAnimalRoute(int index,FVector2D goal);
    void UpdateAnimalStops();

    void Person(FVector pos, bool girl);
    void Table(FVector p, double width);
    void Lamp(FVector p);
    void Book(FVector p);
    void Fence(FVector p, int count);
    void SetDressing();
    void Anim(double dt);
};
