// Copyright biome-ue-mcp
#include "Commands/SceneCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FileHelpers.h"

static FString EscapeForJsonString(const FString& In)
{
    // Escape chars that break compact JSON string values
    FString Out = In;
    Out = Out.Replace(TEXT("\\"), TEXT("\\\\"), ESearchCase::CaseSensitive);
    Out = Out.Replace(TEXT("\""), TEXT("\\\""), ESearchCase::CaseSensitive);
    Out = Out.Replace(TEXT("\n"), TEXT("\\n"),  ESearchCase::CaseSensitive);
    Out = Out.Replace(TEXT("\r"), TEXT(""),     ESearchCase::CaseSensitive);
    Out = Out.Replace(TEXT("\t"), TEXT("\\t"),  ESearchCase::CaseSensitive);
    return Out;
}

FString FSceneCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    if (!World)
        return JsonHelper::Error(Id, TEXT("No editor world available"));

    if (Cmd == TEXT("get_scene_tree"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        int32 Depth = 10;
        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid())
                Depth = static_cast<int32>(Args->GetNumberField(TEXT("depth")));
        }

        FString Result;
        int32 Count = 0;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            if (Depth >= 0 && Count >= Depth * 100) break; // soft cap
            FString Line = FString::Printf(TEXT("Label:%s Class:%s"),
                *It->GetActorLabel(), *It->GetClass()->GetName());
            Result += EscapeForJsonString(Line) + TEXT("\\n");
            ++Count;
        }
        return JsonHelper::Ok(Id, Result);
    }

    if (Cmd == TEXT("load_level"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        FString Path;
        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid())
                Path = Args->GetStringField(TEXT("path"));
        }
        if (Path.IsEmpty())
            return JsonHelper::Error(Id, TEXT("load_level: missing 'path'"));

        bool bOk = FEditorFileUtils::LoadMap(Path, false, false);
        return bOk ? JsonHelper::Ok(Id, TEXT("ok"))
                   : JsonHelper::Error(Id, TEXT("load_level: map load failed"));
    }

    if (Cmd == TEXT("save_level"))
    {
        bool bOk = FEditorFileUtils::SaveCurrentLevel();
        return bOk ? JsonHelper::Ok(Id, TEXT("ok"))
                   : JsonHelper::Error(Id, TEXT("save_level: save failed"));
    }

    if (Cmd == TEXT("get_world_info"))
    {
        int32 ActorCount = 0;
        for (TActorIterator<AActor> It(World); It; ++It) ++ActorCount;

        FString Info = FString::Printf(
            TEXT("World:%s Actors:%d Levels:%d"),
            *World->GetName(),
            ActorCount,
            World->GetNumLevels());
        return JsonHelper::Ok(Id, EscapeForJsonString(Info));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("SceneCommands: unknown cmd '%s'"), *Cmd));
}
