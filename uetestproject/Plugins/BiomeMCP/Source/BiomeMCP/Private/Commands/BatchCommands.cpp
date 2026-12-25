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

    FString CommandsStr;
    if (!Args->TryGetStringField(TEXT("commands"), CommandsStr) || CommandsStr.IsEmpty())
        return JsonHelper::Error(Id, TEXT("batch: empty commands"));

    TArray<TSharedPtr<FJsonValue>> CommandArray;
    TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(CommandsStr);
    if (!FJsonSerializer::Deserialize(Reader, CommandArray))
        return JsonHelper::Error(Id, TEXT("batch: failed to parse commands JSON array"));

    FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "Batch", "Batch Commands"));
    FString Results;
    TArray<FString> Failed;
    for (int32 Idx = 0; Idx < CommandArray.Num(); ++Idx)
    {
        const FString SubId = FString::FromInt(Idx);
        const TSharedPtr<FJsonObject>* CmdObj;
        FString SubCmd, SubResult;
        if (!CommandArray[Idx]->TryGetObject(CmdObj) || !(*CmdObj)->TryGetStringField(TEXT("cmd"), SubCmd)
            || ((*CmdObj)->HasField(TEXT("args")) && !(*CmdObj)->HasTypedField<EJson::Object>(TEXT("args"))))
        {
            SubResult = JsonHelper::Error(SubId, TEXT("invalid command object"));
        }
        else
        {
            auto SubRequest = MakeShared<FJsonObject>();
            SubRequest->SetStringField(TEXT("id"), SubId);
            SubRequest->SetStringField(TEXT("cmd"), SubCmd);
            SubRequest->SetObjectField(TEXT("args"), (*CmdObj)->HasField(TEXT("args"))
                ? (*CmdObj)->GetObjectField(TEXT("args")) : MakeShared<FJsonObject>());
            SubResult = CommandRouter::DispatchGenerated(SubCmd, JsonHelper::Stringify(SubRequest), SubId);
            if (SubResult.IsEmpty())
                SubResult = JsonHelper::Error(SubId, TEXT("unknown cmd"));
        }

        const auto Reply = JsonHelper::Parse(SubResult);
        bool bOk = false;
        if (!Reply.IsValid() || !Reply->TryGetBoolField(TEXT("ok"), bOk) || !bOk)
            Failed.Add(SubId);

        if (!Results.IsEmpty()) Results += TEXT("\\n");
        Results += FString::Printf(TEXT("[%d] %s"), Idx, *SubResult);
    }

    if (!Failed.IsEmpty())
        return JsonHelper::Error(Id, FString::Printf(
            TEXT("batch: failed command indices %s (zero-based); successful edits were not rolled back\n%s"),
            *FString::Join(Failed, TEXT(", ")), *Results));
    return JsonHelper::Ok(Id, Results);
}
