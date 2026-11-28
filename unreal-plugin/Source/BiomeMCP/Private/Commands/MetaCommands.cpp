// Copyright biome-ue-mcp
#include "Commands/MetaCommands.h"
#include "JsonHelper.h"

static int32 GCurrentEffortLevel = 3;

FString FMetaCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    if (Cmd == TEXT("set_effort"))
    {
        TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_effort: missing args"));

        int32 Level = static_cast<int32>(Args->GetNumberField(TEXT("level")));
        Level = FMath::Clamp(Level, 1, 5);
        GCurrentEffortLevel = Level;
        return JsonHelper::Ok(Id, FString::Printf(TEXT("effort:%d"), GCurrentEffortLevel));
    }

    if (Cmd == TEXT("get_effort"))
    {
        return JsonHelper::Ok(Id, FString::Printf(TEXT("effort:%d"), GCurrentEffortLevel));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("MetaCommands: unknown cmd '%s'"), *Cmd));
}
