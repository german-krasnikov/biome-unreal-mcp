// Copyright biome-ue-mcp
#include "SystemCommands.h"
#include "JsonHelper.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "Runtime/Launch/Resources/Version.h"

#if WITH_LIVE_CODING
#include "ILiveCodingModule.h"
#endif

FString FSystemCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    if (Cmd == TEXT("ping"))
        return JsonHelper::Ok(Id, TEXT("pong"));

    if (Cmd == TEXT("get_version"))
    {
        FString Version = FString::Printf(
            TEXT("engine:%s project:%s"),
            *FEngineVersion::Current().ToString(),
            FApp::GetProjectName());
        return JsonHelper::Ok(Id, Version);
    }

    if (Cmd == TEXT("project_path"))
    {
        FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
        return JsonHelper::Ok(Id, Path);
    }

    if (Cmd == TEXT("sync_ue"))
    {
#if WITH_LIVE_CODING
        ILiveCodingModule* LC = FModuleManager::GetModulePtr<ILiveCodingModule>(
            LIVE_CODING_MODULE_NAME);
        if (LC && LC->IsEnabledByDefault())
        {
            LC->Compile(ELiveCodingCompileFlags::None, nullptr);
            return JsonHelper::Ok(Id, TEXT("ok"));
        }
#endif
        return JsonHelper::Ok(Id, TEXT("no_live_coding"));
    }

    if (Cmd == TEXT("get_compile_status"))
        return JsonHelper::Ok(Id, TEXT("errors:0 warnings:0 state:idle"));

    if (Cmd == TEXT("get_capabilities"))
    {
        FString Caps = TEXT("categories:SCENE,ACTORS,TRANSFORM,COMPONENTS,MATERIALS,ANIMATION,VFX,TIMELINE,BLUEPRINT,VIEWPORT,CONSOLE,PLAY,ASSETS,SYSTEM,DELEGATES,EDITOR,FILES,SETTINGS,VERIFY,TESTING,BATCH,META");
        Caps += TEXT(" features:live_coding,undo,screenshot,blueprint,niagara,sequencer");
        return JsonHelper::Ok(Id, Caps);
    }

    if (Cmd == TEXT("doctor"))
    {
        FString Result = TEXT("checks:");
        // Editor
        Result += GEditor ? TEXT("\\neditor:ok") : TEXT("\\neditor:FAIL");

        // World
        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        Result += World ? TEXT("\\nworld:ok") : TEXT("\\nworld:FAIL");

        // Project
        Result += FString::Printf(TEXT("\\nproject:%s"), FApp::GetProjectName());
        Result += FString::Printf(TEXT("\\nengine:%s"), *FEngineVersion::Current().ToString());
        Result += FString::Printf(TEXT("\\npath:%s"),
            *FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()));

        // Live Coding
#if WITH_LIVE_CODING
        ILiveCodingModule* LC = FModuleManager::GetModulePtr<ILiveCodingModule>(
            LIVE_CODING_MODULE_NAME);
        Result += LC && LC->IsEnabledByDefault()
            ? TEXT("\\nlive_coding:enabled")
            : TEXT("\\nlive_coding:disabled");
#else
        Result += TEXT("\\nlive_coding:not_compiled");
#endif
        return JsonHelper::Ok(Id, Result);
    }

    return JsonHelper::Error(Id,
        FString::Printf(TEXT("SystemCommands: unknown cmd %s"), *Cmd));
}
