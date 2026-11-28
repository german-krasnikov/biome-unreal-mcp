#pragma once
#include "CoreMinimal.h"

class FViewportCommands
{
public:
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
