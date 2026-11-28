#pragma once
#include "CoreMinimal.h"

class FConsoleCommands
{
public:
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
