// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles SETTINGS category: get_project_setting, set_project_setting, get_editor_pref. */
struct FSettingsCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
