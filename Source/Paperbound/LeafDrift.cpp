#include "PaperStage.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

// 同一批叶片反复使用。叶面沿中央叶脉折起，两边有圆钝的橡叶裂片。
void APaperStage::PlantLeaves()
{
    const uint32 colors[]={0xA47B42,0xC49451,0x928653,0xB46C3A,0xB3A166};
    for(int i=0;i<18;++i)
    {
        auto* leaf=NewObject<UProceduralMeshComponent>(this);
        AddInstanceComponent(leaf);leaf->SetupAttachment(GetRootComponent());
        leaf->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        leaf->SetCastShadow(false);
        leaf->ComponentTags.Add(TEXT("CanopyLeaf"));
        TArray<FVector> vertices;TArray<int32> indices;
        const double width[]={.045,.065,.45,.94,.52,1.26,.74,1.15,.53,.72,.22,.02};
        for(int row=0;row<UE_ARRAY_COUNT(width);++row)
        {
            const double x=-3.55+row*.61,curve=.32*FMath::Square(x/3.55);
            vertices.Append({{x,-width[row],curve},{x,0.,curve+.22*width[row]},{x,width[row]*.93,curve+.11*width[row]}});
            if(!row)continue;
            for(int j=0;j<2;++j)
            {
                int k=(row-1)*3+j;
                indices.Append({k,k+3,k+1,k+1,k+3,k+4,k+1,k+3,k,k+4,k+3,k+1});
            }
        }
        TArray<FVector> normals;normals.Init(FVector::UpVector,vertices.Num());
        leaf->CreateMeshSection_LinearColor(0,vertices,indices,normals,{}, {},{},false);
        leaf->SetMaterial(0,Pigment(colors[i%UE_ARRAY_COUNT(colors)]));
        leaf->RegisterComponent();Scenery.Add(leaf);Leaves.Add(leaf);
    }
    AnimateLeaves();
}

// 叶片在各自树冠下错时脱落，倾斜翻转，触地后缩隐；翻到室内章节时随场景回收。
void APaperStage::AnimateLeaves()
{
    static const FVector2D groves[]={{180,-298},{-901,522},{-871,-155},{-700,-984}};
    for(int i=0;i<Leaves.Num();++i)
    {
        const FVector2D center=groves[i<9?0:1+(i%3)];
        const double seed=i*2.39996, duration=7.4+.57*(i%5);
        const double t=FMath::Fmod(Elapsed/duration+i*.381966,1.);
        const double wind=t*5.2+seed;
        const double x=center.X+94.*FMath::Cos(seed)+52.*t+20.*FMath::Sin(wind);
        const double y=center.Y+88.*FMath::Sin(seed)+23.*FMath::Sin(t*8.+seed);
        const double z=Walk.FloorZ({x,y})+2.+(190.+(i%4)*15.)*(1.-FMath::SmoothStep(0.,.9,t));
        Leaves[i]->SetRelativeLocationAndRotation({x,y,z},{(1.-t)*43.*FMath::Cos(wind),seed*50.+t*133.,(1.-t)*66.*FMath::Sin(wind*1.65)});
        const double show=FMath::SmoothStep(0.,.07,t)*(1.-FMath::SmoothStep(.90,1.,t));
        Leaves[i]->SetRelativeScale3D(FVector(show*(.86+.09*(i%4))));
    }
}
