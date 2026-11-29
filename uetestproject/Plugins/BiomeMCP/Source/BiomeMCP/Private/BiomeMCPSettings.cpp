// Copyright biome-unreal-mcp
#include "BiomeMCPSettings.h"

UBiomeMCPSettings* UBiomeMCPSettings::Get()
{
    return GetMutableDefault<UBiomeMCPSettings>();
}
