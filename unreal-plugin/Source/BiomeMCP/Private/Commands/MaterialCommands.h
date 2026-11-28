// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles MATERIALS category commands: create_material, get_material,
 *  set_material_param, assign_material, list_material_params. */
struct FMaterialCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
