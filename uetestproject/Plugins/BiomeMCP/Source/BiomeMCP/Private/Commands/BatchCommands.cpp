// Copyright biome-ue-mcp
#include "Commands/BatchCommands.h"
#include "CommandRouter.h"
#include "JsonHelper.h"
#include "ScopedTransaction.h"
#include "Serialization/JsonSerializer.h"

FString FBatchCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);
    if (!Args.IsValid())
        return JsonHelper::Error(Id, TEXT("batch: missing args"));

    FString CommandsStr = Args->GetStringField(TEXT("commands"));
    if (CommandsStr.IsEmpty())
        return JsonHelper::Error(Id, TEXT("batch: empty commands"));

    // Parse the commands JSON array
    TArray<TSharedPtr<FJsonValue>> CommandArray;
    TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(CommandsStr);
    if (!FJsonSerializer::Deserialize(Reader, CommandArray))
        return JsonHelper::Error(Id, TEXT("batch: failed to parse commands JSON array"));

    FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "Batch", "Batch Commands"));

    FString Results;
    int32 Idx = 0;
    for (const TSharedPtr<FJsonValue>& CmdVal : CommandArray)
    {
        const TSharedPtr<FJsonObject>* CmdObj;
        if (!CmdVal->TryGetObject(CmdObj) || !(*CmdObj)->HasField(TEXT("cmd")))
        {
            Results += FString::Printf(TEXT("[%d] error: invalid command object\\n"), Idx);
            ++Idx;
            continue;
        }

        FString SubCmd = (*CmdObj)->GetStringField(TEXT("cmd"));
        FString SubArgs;
        if ((*CmdObj)->HasField(TEXT("args")))
        {
            TSharedPtr<FJsonObject> ArgsObj = (*CmdObj)->GetObjectField(TEXT("args"));
            SubArgs = JsonHelper::Stringify(ArgsObj);
        }

        // Build a full command JSON for the sub-dispatch
        FString SubJson = FString::Printf(TEXT("{\"id\":\"%d\",\"cmd\":\"%s\",\"args\":%s}"),
            Idx, *SubCmd, SubArgs.IsEmpty() ? TEXT("{}") : *SubArgs);

        FString SubResult = CommandRouter::DispatchGenerated(SubCmd, SubJson, FString::FromInt(Idx));
        if (SubResult.IsEmpty())
            SubResult = FString::Printf(TEXT("{\"id\":\"%d\",\"ok\":false,\"err\":\"unknown cmd\"}"), Idx);

        if (!Results.IsEmpty()) Results += TEXT("\\n");
        Results += FString::Printf(TEXT("[%d] %s"), Idx, *SubResult);
        ++Idx;
    }

    return JsonHelper::Ok(Id, Results);
}
