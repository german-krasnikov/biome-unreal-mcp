// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles META category: set_effort, get_effort. */
struct FMetaCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
