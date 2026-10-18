using UnrealBuildTool;

public class Station : ModuleRules
{
	public Station(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "RHI", "WebSockets", "Json", "ImageWrapper" });
	}
}
