// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles SCENE category commands: get_scene_tree, load_level, save_level, get_world_info. */
struct FSceneCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
