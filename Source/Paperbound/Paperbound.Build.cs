using UnrealBuildTool;
public class Paperbound : ModuleRules
{
    // 配置本目标使用的模块、编译规则或编辑器入口。
    public Paperbound(ReadOnlyTargetRules target) : base(target)
    {
        bUseUnity = false;
        if (target.bBuildEditor) PrivateDependencyModuleNames.Add("AssetRegistry");
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] {"Core","CoreUObject","Engine","InputCore","Slate","SlateCore","ProceduralMeshComponent","Json","JsonUtilities"});
    }
}