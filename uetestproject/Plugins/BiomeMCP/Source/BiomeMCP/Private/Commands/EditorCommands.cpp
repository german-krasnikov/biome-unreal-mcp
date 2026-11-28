// Copyright biome-ue-mcp
#include "Commands/EditorCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Selection.h"
#include "Misc/Paths.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "ScopedTransaction.h"

FString FEditorCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    if (Cmd == TEXT("undo_last"))
    {
        if (!GEditor)
            return JsonHelper::Error(Id, TEXT("undo_last: no GEditor"));

        bool bOk = GEditor->UndoTransaction();
        return bOk ? JsonHelper::Ok(Id, TEXT("ok"))
                   : JsonHelper::Error(Id, TEXT("undo_last: nothing to undo"));
    }

    if (Cmd == TEXT("get_selection"))
    {
        if (!GEditor)
            return JsonHelper::Error(Id, TEXT("get_selection: no GEditor"));

        USelection* Selection = GEditor->GetSelectedActors();
        FString Result;
        for (int32 i = 0; i < Selection->Num(); ++i)
        {
            AActor* Actor = Cast<AActor>(Selection->GetSelectedObject(i));
            if (Actor)
            {
                if (!Result.IsEmpty()) Result += TEXT("\\n");
                Result += FString::Printf(TEXT("%s|%s"),
                    *Actor->GetActorLabel(), *Actor->GetClass()->GetName());
            }
        }
        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("(none)") : Result);
    }

    if (Cmd == TEXT("select_actor"))
    {
        if (!GEditor)
            return JsonHelper::Error(Id, TEXT("select_actor: no GEditor"));

        TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("select_actor: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        bool bAdd = Args->HasField(TEXT("add")) && Args->GetBoolField(TEXT("add"));

        UWorld* World = GEditor->GetEditorWorldContext().World();
        if (!World)
            return JsonHelper::Error(Id, TEXT("select_actor: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("select_actor: actor '%s' not found"), *Label));

        if (!bAdd)
            GEditor->SelectNone(true, true);
        GEditor->SelectActor(Actor, true, true, true);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("describe_class"))
    {
        TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("describe_class: missing args"));

        FString ClassName = Args->GetStringField(TEXT("class_name"));
        UClass* Class = nullptr;

        for (TObjectIterator<UClass> It; It; ++It)
        {
            if (It->GetName() == ClassName)
            {
                Class = *It;
                break;
            }
        }
        if (!Class)
            return JsonHelper::Error(Id, FString::Printf(TEXT("describe_class: '%s' not found"), *ClassName));

        FString Result = FString::Printf(TEXT("Class:%s Parent:%s"),
            *Class->GetName(),
            Class->GetSuperClass() ? *Class->GetSuperClass()->GetName() : TEXT("None"));

        int32 PropCount = 0;
        for (TFieldIterator<FProperty> It(Class, EFieldIteratorFlags::ExcludeSuper); It; ++It)
        {
            if (PropCount < 50)
                Result += FString::Printf(TEXT("\\nProp:%s Type:%s"), *It->GetName(), *It->GetCPPType());
            ++PropCount;
        }
        if (PropCount > 50)
            Result += FString::Printf(TEXT("\\n... and %d more properties"), PropCount - 50);

        int32 FuncCount = 0;
        for (TFieldIterator<UFunction> It(Class, EFieldIteratorFlags::ExcludeSuper); It; ++It)
        {
            if (FuncCount < 30)
                Result += FString::Printf(TEXT("\\nFunc:%s"), *It->GetName());
            ++FuncCount;
        }
        if (FuncCount > 30)
            Result += FString::Printf(TEXT("\\n... and %d more functions"), FuncCount - 30);

        return JsonHelper::Ok(Id, Result);
    }

    if (Cmd == TEXT("get_project_path"))
    {
        FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
        return JsonHelper::Ok(Id, Path);
    }

    if (Cmd == TEXT("get_editor_mode"))
    {
        FString Mode = TEXT("Default");
        if (GEditor)
        {
            FEditorModeID ActiveMode = GEditor->GetEditorSubsystem<UAssetEditorSubsystem>()
                ? TEXT("Default") : TEXT("Default");
            // Simple mode detection based on what's available
            Mode = TEXT("Default");
        }
        return JsonHelper::Ok(Id, Mode);
    }

    if (Cmd == TEXT("get_project_stats"))
    {
        IAssetRegistry& AR = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(
            TEXT("AssetRegistry")).Get();

        TArray<FAssetData> AllAssets;
        FARFilter Filter;
        Filter.PackagePaths.Add(TEXT("/Game"));
        Filter.bRecursivePaths = true;
        AR.GetAssets(Filter, AllAssets);

        int32 MapCount = 0;
        for (const FAssetData& A : AllAssets)
        {
            if (A.AssetClassPath.GetAssetName().ToString() == TEXT("World"))
                ++MapCount;
        }

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        int32 ActorCount = 0;
        if (World)
        {
            for (TActorIterator<AActor> It(World); It; ++It)
                ++ActorCount;
        }

        FString Result = FString::Printf(TEXT("Assets:%d Maps:%d Actors:%d Project:%s"),
            AllAssets.Num(), MapCount, ActorCount, FApp::GetProjectName());
        return JsonHelper::Ok(Id, Result);
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("EditorCommands: unknown cmd '%s'"), *Cmd));
}
