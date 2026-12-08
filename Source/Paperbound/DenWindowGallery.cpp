#include "PaperStage.h"
#include "DenLayout.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

// 后窗的旧卸货台。纵梁架在实地的排桩上，中央留给四位乐师，两端的短板顺着草坡落地。
void APaperStage::BuildDenWindowGallery()
{
    TArray<FVector> vertices,normals;
    TArray<int32> indices;
    TArray<FVector2D> uv;
    FRandomStream grain(5347);
    auto timberFace=[&](FVector a,FVector b,FVector c,FVector d,int tile,const FVector4* sample=nullptr)
    {
        const int first=vertices.Num();
        vertices.Append({a,b,c,d});
        const auto normal=FVector::CrossProduct(b-a,c-a).GetSafeNormal();
        normals.Append({normal,normal,normal,normal});
        // 使用与阁楼梁柱相同的手绘木纹，每块板在色板中取不同的一段。
        const double u0=sample?sample->X:grain.FRandRange(.025f,.22f),u1=sample?sample->Y:grain.FRandRange(.77f,.97f);
        const double v0=sample?sample->Z:grain.FRandRange(.04f,.56f),v1=sample?sample->W:FMath::Min(.97,v0+.33);
        for(const FVector2D st : {FVector2D(u0,v0),FVector2D(u1,v0),FVector2D(u1,v1),FVector2D(u0,v1)})
            uv.Add({(tile%4+st.X)*.25,(tile/4+st.Y)*.25});
        indices.Append({first,first+2,first+1,first,first+3,first+2});
    };
    auto terrain=[&](FVector2D at){ return Walk.MillGround(Den::ToWorld(at))-Den::AnchorZ; };
    auto point=[&](double x,double y){ return FVector(x,y,Den::GalleryHeight(y,terrain({x,y}))); };
    auto plank=[&](FVector a,FVector b,FVector c,FVector d,double deep,int tile)
    {
        const FVector up(0,0,deep);
        const double u0=grain.FRandRange(.03f,.18f),u1=grain.FRandRange(.82f,.97f),v0=grain.FRandRange(.04f,.55f);
        // 坡脚贴合横向微弯的地形。整块板的木纹连续穿过分段，不产生可见拼缝。
        const int segments=FMath::Max(FMath::Abs(a.Y),FMath::Abs(d.Y))>Den::GalleryFlatEnd?6:1;
        for(int s=0;s<segments;++s)
        {
            const double from=double(s)/segments,to=double(s+1)/segments;
            const FVector lo=point(FMath::Lerp(a.X,b.X,from),a.Y),hi=point(FMath::Lerp(a.X,b.X,to),a.Y);
            const FVector loNext=point(FMath::Lerp(d.X,c.X,from),d.Y),hiNext=point(FMath::Lerp(d.X,c.X,to),d.Y);
            const FVector4 sample(FMath::Lerp(u0,u1,from),FMath::Lerp(u0,u1,to),v0,v0+.33);
            timberFace(lo,hi,hiNext,loNext,tile,&sample);
            timberFace(hi,lo,lo-up,hi-up,4);
            timberFace(loNext,hiNext,hiNext-up,loNext-up,4);
            timberFace(loNext-up,hiNext-up,hi-up,lo-up,4);
        }
        timberFace(c,b,b-up,c-up,4);
        timberFace(a,d,d-up,a-up,4);
    };
    auto beam=[&](FVector a,FVector b,double width,double depth,int tile)
    {
        const auto along=(b-a).GetSafeNormal();
        const FVector cross=FMath::Abs(along.Z)>.98 ? FVector(0.,1.,0.) :
            FVector::CrossProduct(FVector::UpVector,along).GetSafeNormal();
        const auto edge=cross*(width*.5),normal=FVector::CrossProduct(along,cross)*(depth*.5);
        const FVector p0=a-edge+normal,p1=b-edge+normal,p2=b+edge+normal,p3=a+edge+normal,t=2.*normal;
        timberFace(p0,p1,p2,p3,tile);
        timberFace(p0-t,p1-t,p1,p0,tile);
        timberFace(p3,p2,p2-t,p3-t,tile);
        timberFace(p3-t,p2-t,p1-t,p0-t,tile);
        timberFace(p0,p3,p3-t,p0-t,4);
        timberFace(p1-t,p2-t,p2,p1,4);
    };
    constexpr int planks=52;
    for(int row=0;row<planks;++row)
    {
        const double y0=-Den::GalleryEnd+2.*Den::GalleryEnd*row/planks+.16;
        const double y1=-Den::GalleryEnd+2.*Den::GalleryEnd*(row+1)/planks-.16;
        plank(point(Den::GalleryWest(y0),y0),point(Den::GalleryEast(y0),y0),
              point(Den::GalleryEast(y1),y1),point(Den::GalleryWest(y1),y1),5.,grain.RandRange(0,2));
    }
    // 沿岛边的桩脚往岸内收，再用斜撑托住外挑端；横梁两端都压在木桩上。
    constexpr double stations[]={-442.,-410.,-325.,-245.,-123.,0.,123.,245.,325.,410.,442.};
    FVector lastRail=FVector::ZeroVector,lastOuter=FVector::ZeroVector,lastInner=FVector::ZeroVector;
    for(int i=0;i<UE_ARRAY_COUNT(stations);++i)
    {
        const double y=stations[i],left=Den::GalleryWest(y),right=Den::GalleryEast(y);
        const auto edge=point(left+6.,y),outer=edge-FVector(0,0,10.);
        const auto inner=point(right-8.,y)-FVector(0,0,10.);
        const auto post=point(left+68.,y)-FVector(0,0,11.);
        const auto footing=FVector(post.X,y,terrain({post.X,y})-10.);
        beam(footing,post,12.,14.,4);
        beam({inner.X,y,terrain({inner.X,y})-12.},inner,11.,13.,4);
        beam(outer,inner,13.,13.,4);
        if(post.Z-footing.Z>25.) beam(footing,outer,8.,9.,4);
        beam(outer-FVector(0,0,5.),edge+FVector(0,0,58.),9.,10.,4);
        if(i)
        {
            beam(lastOuter,outer,12.,14.,4);
            beam(lastInner,inner,12.,14.,4);
            for(double h:{24.,53.}) beam(lastRail+FVector(0,0,h),edge+FVector(0,0,h),5.,7.,5);
        }
        lastRail=edge;lastOuter=outer;lastInner=inner;
    }
    auto* mesh=NewObject<UProceduralMeshComponent>(this);
    AddInstanceComponent(mesh);
    mesh->SetupAttachment(DenRoot);
    mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    mesh->SetReceivesDecals(false);
    mesh->ComponentTags.Add(TEXT("DenWindowGallery"));
    mesh->CreateMeshSection_LinearColor(0,vertices,indices,normals,uv,{}, {},false);
    auto* material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Mill/Attic/M_AtticWoodAndLime.M_AtticWoodAndLime"));
    mesh->SetMaterial(0,material ? material : Pigment(0x937351));
    mesh->RegisterComponent();
    Scenery.Add(mesh);
}
