// Copyright biome-ue-mcp
#include "CommandRouter.h"
#include "JsonHelper.h"
#include "ProtocolConstants.h"
#include "Commands/SceneCommands.h"
#include "Commands/ActorCommands.h"
#include "Commands/TransformCommands.h"
#include "Commands/ComponentCommands.h"
#include "Commands/MaterialCommands.h"
#include "Commands/AnimationCommands.h"
#include "Commands/VFXCommands.h"
#include "Commands/TimelineCommands.h"
#include "Commands/BlueprintCommands.h"
#include "Commands/ViewportCommands.h"
#include "Commands/ConsoleCommands.h"
#include "Commands/PlayModeCommands.h"
#include "Commands/AssetCommands.h"
#include "Commands/SystemCommands.h"
#include "Commands/VerifyCommands.h"
#include "Misc/App.h"

FString CommandRouter::Dispatch(const FString& Json)
{
    // Safety: command handlers may access GEditor/UObjects — GameThread required
    check(IsInGameThread());

    FString Cmd = JsonHelper::ExtractString(Json, TEXT("cmd"));
    FString Id  = JsonHelper::ExtractString(Json, TEXT("id"));

    try
    {
        // --- SYSTEM ---

        if (Cmd == TEXT("ping")            ||
            Cmd == TEXT("get_version")     ||
            Cmd == TEXT("project_path")    ||
            Cmd == TEXT("sync_ue")         ||
            Cmd == TEXT("get_compile_status"))
        {
            return FSystemCommands::Handle(Cmd, Json, Id);
        }

        // --- CONSOLE ---

        if (Cmd == TEXT("get_log") ||
            Cmd == TEXT("execute_console_cmd"))
        {
            return FConsoleCommands::Handle(Cmd, Json, Id);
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

        // --- MATERIALS ---

        if (Cmd == TEXT("create_material")      ||
            Cmd == TEXT("get_material")         ||
            Cmd == TEXT("set_material_param")   ||
            Cmd == TEXT("assign_material")      ||
            Cmd == TEXT("list_material_params"))
        {
            return FMaterialCommands::Handle(Cmd, Json, Id);
        }

        // --- ANIMATION ---

        if (Cmd == TEXT("list_anims")        ||
            Cmd == TEXT("play_anim")         ||
            Cmd == TEXT("stop_anim")         ||
            Cmd == TEXT("get_anim")          ||
            Cmd == TEXT("set_anim_property"))
        {
            return FAnimationCommands::Handle(Cmd, Json, Id);
        }

        // --- VFX ---

        if (Cmd == TEXT("get_niagara")       ||
            Cmd == TEXT("set_niagara_param") ||
            Cmd == TEXT("play_niagara")      ||
            Cmd == TEXT("stop_niagara"))
        {
            return FVFXCommands::Handle(Cmd, Json, Id);
        }

        // --- TIMELINE ---

        if (Cmd == TEXT("get_sequence")  ||
            Cmd == TEXT("add_track")     ||
            Cmd == TEXT("set_key")       ||
            Cmd == TEXT("get_keys")      ||
            Cmd == TEXT("play_sequence") ||
            Cmd == TEXT("stop_sequence"))
        {
            return FTimelineCommands::Handle(Cmd, Json, Id);
        }

        // --- BLUEPRINT ---

        if (Cmd == TEXT("get_bp")            ||
            Cmd == TEXT("list_bp_variables") ||
            Cmd == TEXT("set_bp_variable")   ||
            Cmd == TEXT("compile_bp"))
        {
            return FBlueprintCommands::Handle(Cmd, Json, Id);
        }

        // --- VIEWPORT ---

        if (Cmd == TEXT("screenshot") ||
            Cmd == TEXT("get_camera") ||
            Cmd == TEXT("set_camera"))
        {
            return FViewportCommands::Handle(Cmd, Json, Id);
        }

        // --- PLAY ---

        if (Cmd == TEXT("start_pie") ||
            Cmd == TEXT("stop_pie")  ||
            Cmd == TEXT("is_playing"))
        {
            return FPlayModeCommands::Handle(Cmd, Json, Id);
        }

        // --- ASSETS ---

        if (Cmd == TEXT("list_assets")    ||
            Cmd == TEXT("import_asset")   ||
            Cmd == TEXT("get_asset_info"))
        {
            return FAssetCommands::Handle(Cmd, Json, Id);
        }

        if (Cmd == TEXT("validate_references") ||
            Cmd == TEXT("verify_after_change") ||
            Cmd == TEXT("scan_scene") ||
            Cmd == TEXT("compile_preflight"))
        {
            return FVerifyCommands::Handle(Cmd, Json, Id);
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
