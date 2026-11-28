// Copyright biome-ue-mcp
#pragma once
#include "CoreMinimal.h"

/** Handles TESTING category: run_tests, get_test_run, run_tests_wait. */
struct FTestingCommands
{
    static FString Handle(const FString& Cmd, const FString& Json, const FString& Id);
};
