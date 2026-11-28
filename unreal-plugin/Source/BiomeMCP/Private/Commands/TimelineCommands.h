// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles TIMELINE category commands: get_sequence, add_track, set_key,
 *  get_keys, play_sequence, stop_sequence.
 *  Scope: ULevelSequence asset mutation only. ISequencer playback deferred to Phase 5. */
struct FTimelineCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
