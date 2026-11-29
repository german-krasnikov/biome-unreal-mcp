// Copyright biome-unreal-mcp
#include "BiomeMCPSettings.h"

UBiomeMCPSettings* UBiomeMCPSettings::Get()
{
    return GetMutableDefault<UBiomeMCPSettings>();
}

bool UBiomeMCPSettings::IsCategoryEnabled(const FString& Category) const
{
    if (Category == TEXT("SCENE"))      return bEnableScene;
    if (Category == TEXT("ACTORS"))     return bEnableActors;
    if (Category == TEXT("TRANSFORM"))  return bEnableTransform;
    if (Category == TEXT("COMPONENTS")) return bEnableComponents;
    if (Category == TEXT("MATERIALS"))  return bEnableMaterials;
    if (Category == TEXT("ANIMATION"))  return bEnableAnimation;
    if (Category == TEXT("VFX"))        return bEnableVFX;
    if (Category == TEXT("TIMELINE"))   return bEnableTimeline;
    if (Category == TEXT("BLUEPRINT"))  return bEnableBlueprint;
    if (Category == TEXT("VIEWPORT"))   return bEnableViewport;
    if (Category == TEXT("CONSOLE"))    return bEnableConsole;
    if (Category == TEXT("PLAY"))       return bEnablePlay;
    if (Category == TEXT("ASSETS"))     return bEnableAssets;
    if (Category == TEXT("SYSTEM"))     return bEnableSystem;
    if (Category == TEXT("DELEGATES"))  return bEnableDelegates;
    if (Category == TEXT("EDITOR"))     return bEnableEditor;
    if (Category == TEXT("FILES"))      return bEnableFiles;
    if (Category == TEXT("SETTINGS"))   return bEnableSettings;
    if (Category == TEXT("VERIFY"))     return bEnableVerify;
    if (Category == TEXT("TESTING"))    return bEnableTesting;
    if (Category == TEXT("BATCH"))      return bEnableBatch;
    if (Category == TEXT("META"))       return bEnableMeta;
    return true;
}

void UBiomeMCPSettings::ApplyMinimalPreset()
{
    bEnableScene = true;  bEnableSystem = true;
    bEnableActors = false; bEnableTransform = false; bEnableComponents = false;
    bEnableMaterials = false; bEnableAnimation = false; bEnableVFX = false;
    bEnableTimeline = false; bEnableBlueprint = false; bEnableViewport = false;
    bEnableConsole = false; bEnablePlay = false; bEnableAssets = false;
    bEnableDelegates = false; bEnableEditor = false; bEnableFiles = false;
    bEnableSettings = false; bEnableVerify = false; bEnableTesting = false;
    bEnableBatch = false; bEnableMeta = false;
    SaveConfig();
}

void UBiomeMCPSettings::ApplyFullPreset()
{
    bEnableScene = true; bEnableActors = true; bEnableTransform = true;
    bEnableComponents = true; bEnableMaterials = true; bEnableAnimation = true;
    bEnableVFX = true; bEnableTimeline = true; bEnableBlueprint = true;
    bEnableViewport = true; bEnableConsole = true; bEnablePlay = true;
    bEnableAssets = true; bEnableSystem = true; bEnableDelegates = true;
    bEnableEditor = true; bEnableFiles = true; bEnableSettings = true;
    bEnableVerify = true; bEnableTesting = true; bEnableBatch = true;
    bEnableMeta = true;
    SaveConfig();
}

void UBiomeMCPSettings::ApplyNoVisualsPreset()
{
    ApplyFullPreset();
    bEnableViewport = false;
    SaveConfig();
}
