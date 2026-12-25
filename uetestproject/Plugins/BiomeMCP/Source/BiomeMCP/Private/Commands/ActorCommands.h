// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

/** Shared helper: find actor by label. Returns nullptr if not found. */
AActor* FindActorByLabel(UWorld* World, const FString& Label);
AActor* FindActorByInstanceGuid(UWorld& World, const FGuid& ActorId);
AActor* FindUniqueActorByLabel(UWorld& World, const FString& Label, bool& Ambiguous);
AActor* FindUniqueActorByLabelOrInstanceGuid(UWorld& World, const FString& LabelOrId, bool& Ambiguous);

/** Shared helper: find a class that can be instantiated by its name without the A or U prefix. */
UClass* FindConcreteClass(const FString& Name, const UClass* Base);

/** Handles ACTORS category commands: create_actor, delete_actor, get_actor,
 *  set_actor_property, rename_actor. */
struct FActorCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
