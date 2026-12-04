// Copyright biome-ue-mcp
#include "CommandRouter.h"
#include "JsonHelper.h"
#include "Commands/SystemCommands.h"

FString CommandRouter::Dispatch(const FString& Json)
{
    // Safety: command handlers may access GEditor/UObjects — GameThread required
    check(IsInGameThread());

    FString Cmd = JsonHelper::ExtractString(Json, TEXT("cmd"));
    FString Id  = JsonHelper::ExtractString(Json, TEXT("id"));

    try
    {
        // The bridge handshake predates the public get_project_path tool.
        if (Cmd == TEXT("project_path"))
            return FSystemCommands::Handle(Cmd, Json, Id);

        FString Result = DispatchGenerated(Cmd, Json, Id);
        if (!Result.IsEmpty()) return Result;

        return JsonHelper::Error(
            Id,
            FString::Printf(TEXT("Unknown command: %s"), *Cmd));
    }
    catch (const std::exception& Ex)
    {
        return JsonHelper::Error(Id, UTF8_TO_TCHAR(Ex.what()));
    }
}
