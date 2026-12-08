#pragma once
#include "CoreMinimal.h"

// 厘米尺寸来自 SM_GateLeafClose 实际铰链和上横枨。画面、角色占地和动物避让共用此轴。
namespace GardenGate
{
    inline constexpr double Closed=-90., Open=-5., ClipEnd=53./30.;
    inline const FVector2D Hinge(-65.,214.);
    inline const FVector HandlePin(10.,70.,54.);
    inline const FVector Grip(9.6,0.,6.5);
    inline FVector World(const FVector& local,double angle,double groundZ)
    {
        const FVector2D p=Hinge+FVector2D(local).GetRotated(angle);
        return FVector(p,groundZ-.3+local.Z);
    }
    inline void Spine(double yaw,FVector2D& a,FVector2D& b)
    {
        a=Hinge+FVector2D(4.1,-4.).GetRotated(yaw);
        b=Hinge+FVector2D(4.1,104.5).GetRotated(yaw);
    }
}
