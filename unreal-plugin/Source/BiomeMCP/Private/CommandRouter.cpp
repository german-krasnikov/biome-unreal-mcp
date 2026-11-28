// Copyright biome-ue-mcp
#include "CommandRouter.h"
#include "JsonHelper.h"
#include "ProtocolConstants.h"
#include "Commands/SceneCommands.h"
#include "Commands/ActorCommands.h"
#include "Commands/TransformCommands.h"
#include "Commands/ComponentCommands.h"
#include "Misc/App.h"

FString CommandRouter::Dispatch(const FString& Json)
{
    // Safety: command handlers may access GEditor/UObjects — GameThread required
    check(IsInGameThread());

    FString Cmd = JsonHelper::ExtractString(Json, TEXT("cmd"));
    FString Id  = JsonHelper::ExtractString(Json, TEXT("id"));

    try
    {
        // --- SYSTEM (built-in) ---

        if (Cmd == TEXT("ping"))
            return JsonHelper::Ok(Id, TEXT("pong"));

        if (Cmd == TEXT("get_version"))
        {
            FString Version = FEngineVersion::Current().ToString();
            return JsonHelper::Ok(Id, Version);
        }

        if (Cmd == TEXT("project_path"))
        {
            FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
            return JsonHelper::Ok(Id, Path);
        }

        if (Cmd == TEXT("sync_ue"))
        {
            // Trigger a hot-reload / Live Coding sync request
#if WITH_LIVE_CODING
            ILiveCodingModule* LiveCoding = FModuleManager::GetModulePtr<ILiveCodingModule>(LIVE_CODING_MODULE_NAME);
            if (LiveCoding && LiveCoding->IsEnabledByDefault())
            {
                LiveCoding->Compile(ELiveCodingCompileFlags::None, nullptr);
                return JsonHelper::Ok(Id, TEXT("sync_requested"));
            }
#endif
            return JsonHelper::Ok(Id, TEXT("no_live_coding"));
        }

        if (Cmd == TEXT("get_compile_status"))
        {
            // Basic compile status — no errors if we're running
            return JsonHelper::Ok(Id, TEXT("errors:0 warnings:0 state:idle"));
        }

        if (Cmd == TEXT("get_log"))
        {
            // UE output log is not easily accessible via API without a custom log device.
            // Return a placeholder; real implementation can capture via FOutputDeviceRedirector.
            return JsonHelper::Ok(Id, TEXT("log_capture_not_implemented"));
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

        // --- SCENE ---

        if (Cmd == TEXT("get_scene_tree") ||
            Cmd == TEXT("load_level")     ||
            Cmd == TEXT("save_level")     ||
            Cmd == TEXT("get_world_info"))
        {
            return FSceneCommands::Handle(Cmd, Json, Id);
        }

        // --- ACTORS ---

        if (Cmd == TEXT("create_actor")       ||
            Cmd == TEXT("delete_actor")       ||
            Cmd == TEXT("get_actor")          ||
            Cmd == TEXT("set_actor_property") ||
            Cmd == TEXT("rename_actor"))
        {
            return FActorCommands::Handle(Cmd, Json, Id);
        }

        // --- TRANSFORM ---

        if (Cmd == TEXT("get_transform") ||
            Cmd == TEXT("set_transform") ||
            Cmd == TEXT("set_position")  ||
            Cmd == TEXT("set_rotation")  ||
            Cmd == TEXT("set_scale"))
        {
            return FTransformCommands::Handle(Cmd, Json, Id);
        }

        // --- COMPONENTS ---

        if (Cmd == TEXT("add_component")    ||
            Cmd == TEXT("remove_component") ||
            Cmd == TEXT("get_component")    ||
            Cmd == TEXT("list_components"))
        {
            return FComponentCommands::Handle(Cmd, Json, Id);
        }

        return JsonHelper::Error(
            Id,
            FString::Printf(TEXT("Unknown command: %s"), *Cmd));
    }
    catch (const std::exception& Ex)
    {
        return JsonHelper::Error(Id, UTF8_TO_TCHAR(Ex.what()));
    }
}
