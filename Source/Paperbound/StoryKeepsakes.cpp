#include "Components/StaticMeshComponent.h"
#include "PaperStage.h"
// 任务进度投射到场景道具；回访时同一阶段只生成一次。
void APaperStage::Reflect(int progress, int choice)
{
    if (Scene == 0)
        return;
    if (progress >= 2 && !RewardShown)
        RewardShown = true;
    if (progress == 3 && !GiftShown)
    {
        GiftShown = true;
        // 合奏后解开磨坊院门的门闩，阿禾走到院口即可亲手推开。
        if(Scene==1 && !GardenGateReleased)
        {
            GardenGateReleased=true;
            GardenPoseTime=GardenGate::ClipEnd;
            GardenRequestedAngle=GardenGate::Open;
        }
    }
}
// 桌板、纸样和红线都使用真实厚度；离开阁楼时由章节清理逻辑统一回收。
void APaperStage::LayOutMementos(int mask)
{
    if(Scene!=0 || !mask || mask==MementosOnDisplay)return;
    for(int i=0;i<3;i++)
    {
        const int bit=1<<i;
        if(!(mask&bit) || (MementosOnDisplay&bit))continue;
        const FVector p(162.+i*19.,-382.,53.94);
        Form(Block,p,{23.,15.,.8},i==1?0xceb799:0xe6d6ac,{0.,0.,0.});
        if(i==0)
        {
            for(int row=0;row<4;row++)Rod(p+FVector(-8,-4+row*2.4,.60),p+FVector(8,-4+row*2.4,.60),.15,0x9b8064);
            for(int k=0;k<3;k++)Form(Orb,p+FVector(-5.+k*4.,-1.+k,.71),{1.5,1.15,.34},0x6b5143);
        }
        else if(i==1)
        {
            Form(Orb,p+FVector(0,-2,.60),{12,4.3,.38},0xa07656);
            Form(Orb,p+FVector(-2,3,.60),{10,3.6,.38},0x9b7153);
        }
        else
        {
            for (int j=0;j<3;j++)Rod(p+FVector(-8.,-4.+j*2,.65),p+FVector(6.,-1.+j*2,.65),.24,0x989687);
        }
    }
    MementosOnDisplay=mask;
}
