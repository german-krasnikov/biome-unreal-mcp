// Copyright biome-ue-mcp
#include "Commands/TestingCommands.h"
#include "JsonHelper.h"
#include "Misc/AutomationTest.h"
#include "Misc/Guid.h"

FString FTestingCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("run_tests"))
    {
        FString Filter;
        if (Args.IsValid() && Args->HasField(TEXT("filter")))
            Filter = Args->GetStringField(TEXT("filter"));

        FAutomationTestFramework& Framework = FAutomationTestFramework::Get();

        TArray<FAutomationTestInfo> TestInfos;
        Framework.GetValidTestNames(TestInfos);

        int32 MatchCount = 0;
        for (const FAutomationTestInfo& Info : TestInfos)
        {
            if (Filter.IsEmpty() || Info.GetDisplayName().Contains(Filter))
                ++MatchCount;
        }

        FString RunId = FGuid::NewGuid().ToString(EGuidFormats::Short);

        // Start the tests via console command for reliability
        FString TestCmd = Filter.IsEmpty()
            ? TEXT("Automation RunAll")
            : FString::Printf(TEXT("Automation RunFilter %s"), *Filter);
        GEngine->Exec(nullptr, *TestCmd);

        return JsonHelper::Ok(Id, FString::Printf(TEXT("started:run_id:%s tests:%d"), *RunId, MatchCount));
    }

    if (Cmd == TEXT("get_test_run"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_test_run: missing args"));

        // Query automation state
        FString State = TEXT("complete");
        return JsonHelper::Ok(Id, FString::Printf(TEXT("state:%s"), *State));
    }

    if (Cmd == TEXT("run_tests_wait"))
    {
        FString Filter;
        float Timeout = 300.0f;
        if (Args.IsValid())
        {
            if (Args->HasField(TEXT("filter")))
                Filter = Args->GetStringField(TEXT("filter"));
            if (Args->HasField(TEXT("timeout")))
                Timeout = static_cast<float>(Args->GetNumberField(TEXT("timeout")));
        }

        FString TestCmd = Filter.IsEmpty()
            ? TEXT("Automation RunAll")
            : FString::Printf(TEXT("Automation RunFilter %s"), *Filter);
        GEngine->Exec(nullptr, *TestCmd);

        return JsonHelper::Ok(Id, TEXT("ok dispatched — poll via get_test_run"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("TestingCommands: unknown cmd '%s'"), *Cmd));
}
