// Copyright biome-ue-mcp
#include "PlayModeCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Editor/UnrealEdEngine.h"
#include "Settings/LevelEditorPlaySettings.h"

FString FPlayModeCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    if (Cmd == TEXT("start_pie"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        bool bSimulate = false;

        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid() && Args->HasField(TEXT("simulate")))
                bSimulate = Args->GetBoolField(TEXT("simulate"));
        }

        FRequestPlaySessionParams Params;
        Params.WorldType = bSimulate
            ? EPlaySessionWorldType::SimulateInEditor
            : EPlaySessionWorldType::PlayInEditor;
        GEditor->RequestPlaySession(Params);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("stop_pie"))
    {
        GEditor->RequestEndPlayMap();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("is_playing"))
    {
        FString State = TEXT("stopped");
        if (GEditor->PlayWorld)
        {
            if (GEditor->bIsSimulatingInEditor)
                State = TEXT("simulating");
            else
                State = TEXT("playing");
        }
        return JsonHelper::Ok(Id, State);
    }

    return JsonHelper::Error(Id,
        FString::Printf(TEXT("PlayModeCommands: unknown cmd %s"), *Cmd));
}
