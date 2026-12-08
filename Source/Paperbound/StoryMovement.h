#pragma once
#include "CoreMinimal.h"
#include "GardenGate.h"

// 走动范围与家具碰撞共用平面坐标，点击和键盘都遵循相同的通行规则。
struct StoryObstacle
{
    FVector2D Mid, Half;
    double Clearance=28.;
};
struct StoryAnimalFootprint
{
    FVector2D Center, Facing;
    double HalfLine=0., Radius=0.;
    double DistanceTo(FVector2D p) const
    {
        const auto delta=p-Center;
        return (delta-Facing*FMath::Clamp(FVector2D::DotProduct(delta,Facing),-HalfLine,HalfLine)).Size()-Radius;
    }
};
struct StoryMovement
{
    FVector2D Pos{-120, -140}, Velocity{0, 0};
    TArray<StoryObstacle> Walls;
    TArray<StoryAnimalFootprint> Animals;
    TArray<FVector2D> Path;
    double Yaw = 15, Travel = 0, Blend = 0;
    static constexpr double Left = -370, Right = 370, Near = -245, Far = 326;
    static constexpr double MillNear = -2680., MillFar = 3568., MillLeft = -2774., MillRight = 2818.;
    int Chapter = 0;
    bool InMill = false;
    bool InDen = false;
    bool DenDoorOpen = false;
    bool Running = false;
    static constexpr double WalkSpeed=100., RunSpeed=225.;
    double GateAngle = GardenGate::Closed;
    double FloorZ(FVector2D p) const;
    double MillGround(FVector2D p) const;
    double StepHeight(FVector2D p) const;
    bool PickFloor(FVector eye, FVector direction, FVector2D& hit) const;
    bool Clear(FVector2D p) const;
    bool ClearScenery(FVector2D p) const;
    bool ClearGate(FVector2D p, double angle) const;
    bool OnRoad(FVector2D p) const;
    bool InBrook(FVector2D p) const;
    bool Route(FVector2D target);
    void Step(double dt, FVector2D axis);
    void Stop()
    {
        Path.Reset();
        Velocity = FVector2D::ZeroVector;
        Blend = 0;
    }
private:
    bool FindRoute(FVector2D dest, bool roadsOnly);
};
