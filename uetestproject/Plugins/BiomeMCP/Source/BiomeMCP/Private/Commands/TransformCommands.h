// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles TRANSFORM category commands: get_transform, set_transform,
 *  set_position, set_rotation, set_scale. */
struct FTransformCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
