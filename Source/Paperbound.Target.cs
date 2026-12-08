using UnrealBuildTool;
public class PaperboundTarget : TargetRules
{
    // 配置本目标使用的模块、编译规则或编辑器入口。
    public PaperboundTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V6;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_7;
        ExtraModuleNames.Add("Paperbound");
    }
}