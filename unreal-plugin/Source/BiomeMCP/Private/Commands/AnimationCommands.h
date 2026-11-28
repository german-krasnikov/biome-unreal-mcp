// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles ANIMATION category commands: list_anims, play_anim, stop_anim,
 *  get_anim, set_anim_property. */
struct FAnimationCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
