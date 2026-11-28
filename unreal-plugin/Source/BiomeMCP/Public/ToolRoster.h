#pragma once
#include "CoreMinimal.h"

struct FBiomeMCPToolEntry
{
    const TCHAR* Name;
    const TCHAR* Category;
    const TCHAR* Effect;   // "RO" or "RW"
    const TCHAR* Tags;
};

extern const FBiomeMCPToolEntry GToolRoster[];
extern const int32 GToolRosterCount;
