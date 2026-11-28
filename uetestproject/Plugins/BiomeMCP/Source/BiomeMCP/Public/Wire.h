// Copyright biome-ue-mcp
#pragma once

#include "CoreMinimal.h"

class FSocket;

/** Stateless 4-byte BE framing helpers. Called from worker thread only. */
struct BIOMEMCP_API Wire
{
    /** Read exactly Length bytes into Buffer. Returns false on disconnect/error. */
    static bool ReadExact(FSocket* Socket, uint8* Buffer, int32 Length);

    /** Write 4-byte BE length prefix + UTF-8 JSON payload. */
    static bool Send(FSocket* Socket, const FString& Json);
};
