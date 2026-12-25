#pragma once

#include "CoreMinimal.h"

class FJsonObject;
class UWorld;

// Read actors in attachment order, or page a single actor's direct children.
FString ReadActorTree(UWorld* World, const TSharedPtr<FJsonObject>& Args, const FString& Id);

// Escaping used by the original text protocol.
FString EscapeSceneText(const FString& In);
