#include "GardenGate.h"
#include "PaperStage.h"

bool APaperStage::CanPushGardenGate() const
{
    return Scene==1 && RewardShown && !GardenGateReleased && MillGate.IsValid() && GateHandle.IsValid();
}

FVector APaperStage::GardenLatchContact() const
{
    const FVector handle=FRotator(GardenHandlePitch,0,0).RotateVector(GardenGate::Grip);
    return GardenGate::World(GardenGate::HandlePin+handle,Walk.GateAngle,Walk.FloorZ(GardenGate::Hinge));
}

FVector2D APaperStage::GardenGateApproach() const
{
    // 第 16/30 秒的 UE 右腕局部位置实测为 (18.31,11.17,72.53)。留下指节到掌根的厚度。
    const FVector2D local(18.31*HeroScale+3.5,11.17*HeroScale);
    const FVector2D grip(GardenGate::World(GardenGate::HandlePin+GardenGate::Grip,GardenGate::Closed,0.));
    return grip-local.GetRotated(90.);
}

void APaperStage::UpdateGateGeometry() const
{
    const double a=Walk.GateAngle;
    if(MillGate.IsValid())MillGate->SetActorRotation(FRotator(0,a,0));
    if(GateIron.IsValid())GateIron->SetActorRotation(FRotator(0,a,0));
    if(GateHandle.IsValid())
        GateHandle->SetActorLocationAndRotation(
            GardenGate::World(GardenGate::HandlePin,a,Walk.FloorZ(GardenGate::Hinge)),
            FRotator(GardenHandlePitch,a,0));
}

void APaperStage::SwingGardenGate(double target)
{
    // 大帧、跳过和正常播放共用同一段扫掠，门扇遇到停在转动范围内的动物就暂时停住。
    const double previous=Walk.GateAngle;
    const int samples=FMath::CeilToInt(FMath::Abs(target-previous)/.8);
    for(int n=1;n<=samples;++n)
    {
        const double angle=FMath::Lerp(previous,target,double(n)/samples);
        if(!Walk.ClearGate(Walk.Pos,angle))break;
        FVector2D a,b;GardenGate::Spine(angle,a,b);
        bool occupied=false;
        for(const auto& animal:Walk.Animals)
        {
            const FVector2D axis=animal.Facing*animal.HalfLine;
            FVector onGate,onAnimal;
            FMath::SegmentDistToSegmentSafe(FVector(a,0),FVector(b,0),FVector(animal.Center-axis,0),
                FVector(animal.Center+axis,0),onGate,onAnimal);
            if(FVector::DistSquared(onGate,onAnimal)<FMath::Square(animal.Radius+9.))
            {
                occupied=true;break;
            }
        }
        if(occupied)break;
        Walk.GateAngle=angle;
    }
    UpdateGateGeometry();
}

void APaperStage::PoseGardenGate(double elapsed)
{
    if(Scene!=1 || !RewardShown || elapsed<GardenPoseTime)return;
    elapsed=FMath::Clamp(elapsed,0.,GardenGate::ClipEnd);
    GardenPoseTime=elapsed;
    GardenGateReleased=true;
    // 抵住扣手后先压拇指，随肩肘向前送出约六厘米，再松手让弹簧铰链缓缓展开。
    const double touch=16./30.,release=35./30.;
    const double pressure=FMath::SmoothStep(touch,22./30.,elapsed)*(1.-FMath::SmoothStep(30./30.,release+.10,elapsed));
    GardenHandlePitch=-6.*pressure;
    const double push=FMath::SmoothStep(touch,release,elapsed);
    const double coast=FMath::SmoothStep(release,GardenGate::ClipEnd,elapsed);
    GardenRequestedAngle=FMath::Lerp(GardenGate::Closed,GardenGate::Closed+4.8,push);
    GardenRequestedAngle=FMath::Lerp(GardenRequestedAngle,GardenGate::Open,coast);
    SwingGardenGate(GardenRequestedAngle);
}
