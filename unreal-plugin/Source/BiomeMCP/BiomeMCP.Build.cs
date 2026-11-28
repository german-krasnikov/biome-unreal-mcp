using UnrealBuildTool;

public class BiomeMCP : ModuleRules
{
    public BiomeMCP(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = ModuleRules.PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(new string[]
        {
            "Core",
            "CoreUObject",
            "Engine",
            "Sockets",           // FSocket, ISocketSubsystem
            "Networking",        // FTcpListener, FTcpSocketBuilder, FIPv4Endpoint
            "Json",              // TSharedPtr<FJsonObject>, FJsonSerializer
            "JsonUtilities",     // FJsonObjectConverter
        });

        PrivateDependencyModuleNames.AddRange(new string[]
        {
            "UnrealEd",          // GEditor, UEditorActorSubsystem
            "LevelEditor",       // FLevelEditorModule
            "DeveloperSettings", // UDeveloperSettings
        });

        // Editor-only plugin — never shipped in cooked builds
        bEditorModule = true;
    }
}
