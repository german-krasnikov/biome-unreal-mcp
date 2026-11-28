// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles EDITOR category: undo_last, get_selection, select_actor, describe_class, get_project_path, get_editor_mode, get_project_stats. */
struct FEditorCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
