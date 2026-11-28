// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles COMPONENTS category commands: add_component, remove_component,
 *  get_component, list_components. */
struct FComponentCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
