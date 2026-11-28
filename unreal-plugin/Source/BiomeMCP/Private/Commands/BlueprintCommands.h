// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles BLUEPRINT category commands: get_bp, list_bp_variables,
 *  set_bp_variable, compile_bp. */
struct FBlueprintCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
