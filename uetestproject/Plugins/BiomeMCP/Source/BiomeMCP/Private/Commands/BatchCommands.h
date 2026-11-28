// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles BATCH category: batch (execute multiple commands atomically). */
struct FBatchCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
