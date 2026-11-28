// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles DELEGATES category: list_delegates, bind_delegate, unbind_delegate, get_delegate_bindings. */
struct FDelegateCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
