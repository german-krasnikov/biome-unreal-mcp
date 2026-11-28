// Copyright biome-ue-mcp
#include "CommandRouter.h"
#include "JsonHelper.h"
#include "ProtocolConstants.h"
#include "Misc/App.h"

FString CommandRouter::Dispatch(const FString& Json)
{
    // Safety: command handlers may access GEditor/UObjects — GameThread required
    check(IsInGameThread());

    FString Cmd = JsonHelper::ExtractString(Json, TEXT("cmd"));
    FString Id  = JsonHelper::ExtractString(Json, TEXT("id"));

    try
    {
        if (Cmd == TEXT("ping"))
            return JsonHelper::Ok(Id, TEXT("pong"));

        if (Cmd == TEXT("get_version"))
        {
            FString Version = FEngineVersion::Current().ToString();
            return JsonHelper::Ok(Id, Version);
        }

        if (Cmd == TEXT("project_path"))
        {
            FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
            return JsonHelper::Ok(Id, Path);
        }

        return JsonHelper::Error(
            Id,
            FString::Printf(TEXT("Unknown command: %s"), *Cmd));
    }
    catch (const std::exception& Ex)
    {
        return JsonHelper::Error(Id, UTF8_TO_TCHAR(Ex.what()));
    }
}
