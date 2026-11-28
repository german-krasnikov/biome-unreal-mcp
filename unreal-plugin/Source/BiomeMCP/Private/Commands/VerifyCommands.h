// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles VERIFY category: validate_references, scan_scene, verify_after_change, compile_preflight. */
struct FVerifyCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
