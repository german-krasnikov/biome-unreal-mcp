// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles FILES category: read_file, write_file, list_dir, search_files. */
struct FFileCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
