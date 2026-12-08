// 将同骨架的速度采样写入可打包的混合资源，角色和动物都通过实际移动速度驱动。
#if WITH_EDITOR
#include "Animation/AnimSequence.h"
#include "Animation/BlendSpace1D.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "HAL/IConsoleManager.h"
#include "Misc/PackageName.h"
#include "UObject/SavePackage.h"
namespace
{
struct FGaitSample {FString Clip; double Speed;};
bool SaveGait(const FString& folder,const FString& name,const TArray<FGaitSample>& samples)
{
    TArray<UAnimSequence*> clips;
    for(const auto& sample:samples)
    {
        auto* seq=LoadObject<UAnimSequence>(nullptr,*(folder+sample.Clip+TEXT(".")+sample.Clip));
        if(!seq || (!clips.IsEmpty() && seq->GetSkeleton()!=clips[0]->GetSkeleton())) return false;
        clips.Add(seq);
    }
    const FString path=folder+name;UPackage* package=CreatePackage(*path);package->FullyLoad();
    UBlendSpace1D* asset=FindObject<UBlendSpace1D>(package,*name);
    if(!asset){asset=NewObject<UBlendSpace1D>(package,*name,RF_Public|RF_Standalone);FAssetRegistryModule::AssetCreated(asset);}
    while(asset->GetNumberOfBlendSamples())asset->DeleteSample(asset->GetNumberOfBlendSamples()-1);
    asset->SetSkeleton(clips[0]->GetSkeleton());
    for(int i=0;i<clips.Num();++i)asset->AddSample(clips[i],{samples[i].Speed,0,0});
    asset->ValidateSampleData();asset->ResampleData();asset->PostEditChange();package->MarkPackageDirty();
    FSavePackageArgs args;args.TopLevelFlags=RF_Public|RF_Standalone;
    const FString file=FPackageName::LongPackageNameToFilename(path,FPackageName::GetAssetPackageExtension());
    return asset->GetNumberOfBlendSamples()==samples.Num() && UPackage::SavePackage(package,asset,*file,args);
}
void BakeStoryGaits()
{
    if(SaveGait(TEXT("/Game/Characters/Ahe/AutoRig/"),TEXT("BS_AheGaits"),
        {{TEXT("AheARP_Idle"),0},{TEXT("AheARP_Walk"),100./2.25},{TEXT("AheARP_Run"),100}}))
        UE_LOG(LogTemp,Display,TEXT("STORY_GAITS_READY"));
}
void BakeAnimalGaits()
{
    for(FString name:{FString(TEXT("OldDonkey")),FString(TEXT("LaneHound")),FString(TEXT("LaneRooster")),FString(TEXT("Cat"))})
        if(SaveGait(TEXT("/Game/Mill/Animals/")+name+TEXT("/"),TEXT("BS_")+name,
            {{TEXT("Idle_")+name,0},{TEXT("Walk_")+name,100}}))
            UE_LOG(LogTemp,Display,TEXT("ANIMAL_GAIT_READY %s"),*name);
}
void BakePirateGaits()
{
    for (FString name:{FString(TEXT("Chief")),FString(TEXT("Cloak")),FString(TEXT("Dwarf"))})
    {
        const FString base=TEXT("AS_Pirate")+name;
        if(SaveGait(TEXT("/Game/Characters/Pirates/Anim/"),TEXT("BS_Pirate")+name,
            {{base+TEXT("_Idle"),0},{base+TEXT("_Run"),100}}))
            UE_LOG(LogTemp,Display,TEXT("PIRATE_GAIT_READY %s"),*name);
    }
}
FAutoConsoleCommand PirateGaitBake(TEXT("Paperbound.BakePirateGaits"),TEXT("烘焙三位强盗的步态混合"),FConsoleCommandDelegate::CreateStatic(&BakePirateGaits));
FAutoConsoleCommand HeroGaits(TEXT("Paperbound.BakeGaits"),TEXT("烘焙阿禾的速度混合资源"),FConsoleCommandDelegate::CreateStatic(&BakeStoryGaits));
FAutoConsoleCommand AnimalGaits(TEXT("Paperbound.BakeAnimalGaits"),TEXT("烘焙磨坊岛动物的速度混合资源"),FConsoleCommandDelegate::CreateStatic(&BakeAnimalGaits));
}
#endif