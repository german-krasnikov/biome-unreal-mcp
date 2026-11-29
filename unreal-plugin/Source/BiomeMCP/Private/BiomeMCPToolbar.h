// Copyright biome-unreal-mcp
#pragma once
#include "CoreMinimal.h"

class FBiomeMCPToolbar
{
public:
    static void Register();
    static void Unregister();

private:
    static void OpenSettings();
    static void PingServer();
    static FSlateColor GetStatusColor();
    static FText GetStatusLabel();
    static FText GetStatusTooltip();
};
