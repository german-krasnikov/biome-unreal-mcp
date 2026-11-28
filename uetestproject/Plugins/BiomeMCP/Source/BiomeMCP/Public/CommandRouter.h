// Copyright biome-ue-mcp
#pragma once

#include "CoreMinimal.h"

/** Routes JSON commands to handlers. MUST be called on GameThread. */
struct BIOMEMCP_API CommandRouter
{
    /** Dispatch a JSON command string. Returns JSON response string.
     *  Asserts IsInGameThread() in Debug builds. */
    static FString Dispatch(const FString& Json);
};
