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
            "AssetTools",        // IAssetTools::CreateAsset (Phase 3: materials)
            "AssetRegistry",     // FAssetRegistryModule (Phase 3: animation list_anims)
            "LevelSequence",     // ULevelSequence, UMovieScene (Phase 3: timeline)
            "MovieScene",        // UMovieSceneTrack, UMovieSceneSection (Phase 3: timeline)
            "MovieSceneTracks",  // UMovieSceneFloatTrack etc. (Phase 3: timeline)
            "Kismet",            // FKismetEditorUtilities (Phase 3: blueprint)
            "KismetCompiler",    // FCompilerResultsLog (Phase 3: blueprint)
            "BlueprintGraph",    // UBlueprint, FBlueprintEditorUtils (Phase 3: blueprint)
            "RenderCore",        // FlushRenderingCommands (Phase 5: viewport screenshot)
            "ImageWrapper",      // IImageWrapperModule, PNG encode (Phase 5: screenshot)
            "EditorSubsystem",   // UAssetEditorSubsystem (editor commands)
            "SubobjectDataInterface", // Object duplication helpers
            "Slate",             // SCompoundWidget, FSlateNotificationManager
            "SlateCore",         // FSlateColor, Slate types
            "ToolMenus",         // UToolMenus, toolbar registration
            "Settings",          // ISettingsModule, project settings viewer
        });

        // Niagara is optional — only add if the plugin is enabled in this project
        if (Target.bBuildEditor)
        {
            PrivateDependencyModuleNames.Add("Niagara");
            PrivateDefinitions.Add("WITH_NIAGARA_EDITOR=1");
        }

        // Editor-only: module Type=Editor in .uplugin ensures this never ships in cooked builds
    }
}
