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
        UPackage* Pkg = World->GetOutermost();
        FString PackageFilename;
        if (!FPackageName::DoesPackageExist(Pkg->GetName(), &PackageFilename))
        {
            return JsonHelper::Error(Id, TEXT("save_level: map not yet saved — use Save As in editor first"));
        }
        bool bOk = FEditorFileUtils::SaveCurrentLevel();
        return bOk ? JsonHelper::Ok(Id, TEXT("saved"))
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

    if (Cmd == TEXT("find_actors"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        FString Pattern = TEXT("*");
        FString ClassFilter;
        FString TagFilter;
        int32 MaxResults = 100;

        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid())
            {
                if (Args->HasField(TEXT("pattern")))
                    Pattern = Args->GetStringField(TEXT("pattern"));
                if (Args->HasField(TEXT("class_filter")))
                    ClassFilter = Args->GetStringField(TEXT("class_filter"));
                if (Args->HasField(TEXT("tag")))
                    TagFilter = Args->GetStringField(TEXT("tag"));
                if (Args->HasField(TEXT("max_results")))
                    MaxResults = static_cast<int32>(Args->GetNumberField(TEXT("max_results")));
            }
        }

        FString Result;
        int32 Count = 0;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            if (Count >= MaxResults) break;
            AActor* Actor = *It;

            if (Pattern != TEXT("*") && !Actor->GetActorLabel().MatchesWildcard(Pattern))
                continue;
            if (!ClassFilter.IsEmpty() && Actor->GetClass()->GetName() != ClassFilter)
                continue;
            if (!TagFilter.IsEmpty() && !Actor->Tags.Contains(FName(*TagFilter)))
                continue;

            if (!Result.IsEmpty()) Result += TEXT("\\n");
            FVector Loc = Actor->GetActorLocation();
            Result += FString::Printf(TEXT("%s|%s|%.0f,%.0f,%.0f"),
                *Actor->GetActorLabel(), *Actor->GetClass()->GetName(),
                Loc.X, Loc.Y, Loc.Z);
            ++Count;
        }
        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("(none)") : Result);
    }

    if (Cmd == TEXT("scene_diff"))
    {
        // Lightweight diff: list all actors with their modified-since-load state
        FString Result;
        int32 Count = 0;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            UPackage* Pkg = It->GetPackage();
            if (Pkg && Pkg->IsDirty())
            {
                if (!Result.IsEmpty()) Result += TEXT("\\n");
                Result += FString::Printf(TEXT("modified:%s"), *It->GetActorLabel());
                ++Count;
            }
        }
        return JsonHelper::Ok(Id, Count > 0
            ? FString::Printf(TEXT("modified_actors:%d\\n%s"), Count, *Result)
            : TEXT("no_changes"));
    }

    if (Cmd == TEXT("fingerprint"))
    {
        uint32 Hash = 0;
        int32 ActorCount = 0;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            FVector Loc = It->GetActorLocation();
            Hash = HashCombine(Hash, GetTypeHash(It->GetActorLabel()));
            Hash = HashCombine(Hash, GetTypeHash(It->GetClass()->GetName()));
            Hash = HashCombine(Hash, GetTypeHash(FMath::RoundToInt(Loc.X)));
            Hash = HashCombine(Hash, GetTypeHash(FMath::RoundToInt(Loc.Y)));
            Hash = HashCombine(Hash, GetTypeHash(FMath::RoundToInt(Loc.Z)));
            ++ActorCount;
        }
        return JsonHelper::Ok(Id, FString::Printf(TEXT("hash:%08X actors:%d"), Hash, ActorCount));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("SceneCommands: unknown cmd '%s'"), *Cmd));
}
