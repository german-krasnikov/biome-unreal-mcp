// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

/** Shared helper: find actor by label. Returns nullptr if not found. */
AActor* FindActorByLabel(UWorld* World, const FString& Label);

/** Handles ACTORS category commands: create_actor, delete_actor, get_actor,
 *  set_actor_property, rename_actor. */
struct FActorCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
