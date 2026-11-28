// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles VFX category commands: get_niagara, set_niagara_param,
 *  play_niagara, stop_niagara.
 *  Requires Niagara plugin; returns structured error if not available. */
struct FVFXCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
