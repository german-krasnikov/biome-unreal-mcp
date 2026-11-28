// Copyright biome-ue-mcp
#include "ConsoleCommands.h"
#include "JsonHelper.h"
#include "Engine/Engine.h"

// Simple ring-buffer log capture device
class FBiomeMCPLogDevice : public FOutputDevice
{
public:
    static constexpr int32 MaxEntries = 500;
    TArray<FString> Entries;

    void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override
    {
        FString Line = FString::Printf(TEXT("[%s] %s"), *Category.ToString(), V);
        if (Entries.Num() >= MaxEntries)
            Entries.RemoveAt(0);
        Entries.Add(Line);
    }

    bool CanBeUsedOnMultipleThreads() const override { return false; }
};

static FBiomeMCPLogDevice& GetLogDevice()
{
    static FBiomeMCPLogDevice Device;
    static bool bRegistered = false;
    if (!bRegistered)
    {
        GLog->AddOutputDevice(&Device);
        bRegistered = true;
    }
    return Device;
}

FString FConsoleCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    if (Cmd == TEXT("get_log"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        int32 Count = 50;
        FString LevelFilter = TEXT("all");

        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid())
            {
                if (Args->HasField(TEXT("count")))
                    Count = static_cast<int32>(Args->GetNumberField(TEXT("count")));
                if (Args->HasField(TEXT("level")))
                    LevelFilter = Args->GetStringField(TEXT("level"));
            }
        }

        FBiomeMCPLogDevice& Dev = GetLogDevice();
        int32 Start = FMath::Max(0, Dev.Entries.Num() - Count);
        FString Out;
        for (int32 i = Start; i < Dev.Entries.Num(); ++i)
        {
            const FString& Entry = Dev.Entries[i];
            bool bInclude = LevelFilter == TEXT("all")
                || (LevelFilter == TEXT("warning") && Entry.Contains(TEXT("Warning")))
                || (LevelFilter == TEXT("error")   && Entry.Contains(TEXT("Error")));
            if (bInclude)
            {
                if (!Out.IsEmpty()) Out += TEXT("\n");
                Out += Entry;
            }
        }
        return JsonHelper::Ok(Id, Out.IsEmpty() ? TEXT("(no entries)") : *Out);
    }

    if (Cmd == TEXT("execute_console_cmd"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        FString ConsoleCmd;
        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid())
                ConsoleCmd = Args->GetStringField(TEXT("cmd"));
        }
        if (ConsoleCmd.IsEmpty())
            return JsonHelper::Error(Id, TEXT("execute_console_cmd: missing 'cmd'"));

        GEngine->Exec(nullptr, *ConsoleCmd);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("console_mark"))
    {
        FBiomeMCPLogDevice& Dev = GetLogDevice();
        int32 MarkId = Dev.Entries.Num();
        return JsonHelper::Ok(Id, FString::Printf(TEXT("mark_id:%d"), MarkId));
    }

    if (Cmd == TEXT("get_console_since"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        int32 MarkId = 0;
        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid() && Args->HasField(TEXT("mark_id")))
            {
                FString MarkStr = Args->GetStringField(TEXT("mark_id"));
                MarkId = FCString::Atoi(*MarkStr);
            }
        }

        FBiomeMCPLogDevice& Dev = GetLogDevice();
        int32 Start = FMath::Clamp(MarkId, 0, Dev.Entries.Num());
        FString Out;
        for (int32 i = Start; i < Dev.Entries.Num(); ++i)
        {
            if (!Out.IsEmpty()) Out += TEXT("\n");
            Out += Dev.Entries[i];
        }
        return JsonHelper::Ok(Id, Out.IsEmpty() ? TEXT("(no new entries)") : *Out);
    }

    if (Cmd == TEXT("console_clear"))
    {
        FBiomeMCPLogDevice& Dev = GetLogDevice();
        Dev.Entries.Empty();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("ConsoleCommands: unknown cmd %s"), *Cmd));
}
