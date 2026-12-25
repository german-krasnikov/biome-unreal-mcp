// Copyright biome-ue-mcp
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

enum class EVectorArg : uint8 { Missing, Valid, Invalid };

/** Build and parse JSON for BiomeMCP responses. Thread-safe (no UObjects). */
struct BIOMEMCP_API JsonHelper
{
    /** {"id":"...","ok":true,"data":"..."} */
    static FString Ok(const FString& Id, const FString& Data);

    /** {"id":"...","ok":false,"err":"..."} */
    static FString Error(const FString& Id, const FString& Message);

    /** {"ev":"...","reason":"..."} — server-initiated event */
    static FString Event(const FString& EventName, const FString& Reason);

    /** Fast string scan for simple string field — avoids full parse on hot path. */
    static FString ExtractString(const FString& Json, const FString& Key);

    /** Full parse → TSharedPtr<FJsonObject>; nullptr on failure. */
    static TSharedPtr<FJsonObject> Parse(const FString& Json);

    /** Serialize FJsonObject → compact JSON string. */
    static FString Stringify(const TSharedPtr<FJsonObject>& Obj);

    /** Extract the "args" object from a command JSON string. Returns invalid ptr on failure. */
    static FORCEINLINE TSharedPtr<FJsonObject> GetArgs(const FString& Json)
    {
        TSharedPtr<FJsonObject> Root = Parse(Json);
        if (!Root.IsValid()) return nullptr;
        return Root->GetObjectField(TEXT("args"));
    }

    /** A string argument, empty when missing. OldKey is the name that older scripts on the port send. */
    static FString GetString(const FJsonObject& Args, const TCHAR* Key, const TCHAR* OldKey);

    /** Three finite numbers from "X,Y,Z" or [X,Y,Z]. An empty string counts as missing. Out changes only when valid. */
    static EVectorArg GetVector(const FJsonObject& Args, const TCHAR* Key, FVector& Out);
};
