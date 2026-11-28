// Copyright biome-ue-mcp
#include "Commands/SettingsCommands.h"
#include "JsonHelper.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"

static FConfigFile* GetConfigFile(const FString& ConfigName)
{
    if (ConfigName == TEXT("Engine"))  return GConfig->FindConfigFile(GEngineIni);
    if (ConfigName == TEXT("Game"))    return GConfig->FindConfigFile(GGameIni);
    if (ConfigName == TEXT("Editor"))  return GConfig->FindConfigFile(GEditorIni);
    if (ConfigName == TEXT("Input"))   return GConfig->FindConfigFile(GInputIni);
    return nullptr;
}

FString FSettingsCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("get_project_setting"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_project_setting: missing args"));

        FString Section = Args->GetStringField(TEXT("section"));
        FString Key = Args->GetStringField(TEXT("key"));
        FString ConfigFile = Args->HasField(TEXT("config_file"))
            ? Args->GetStringField(TEXT("config_file")) : TEXT("Engine");

        FString Value;
        if (ConfigFile == TEXT("Engine"))
            GConfig->GetString(*Section, *Key, Value, GEngineIni);
        else if (ConfigFile == TEXT("Game"))
            GConfig->GetString(*Section, *Key, Value, GGameIni);
        else if (ConfigFile == TEXT("Editor"))
            GConfig->GetString(*Section, *Key, Value, GEditorIni);
        else if (ConfigFile == TEXT("Input"))
            GConfig->GetString(*Section, *Key, Value, GInputIni);
        else
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_project_setting: unknown config '%s'"), *ConfigFile));

        return JsonHelper::Ok(Id, Value.IsEmpty() ? TEXT("(not set)") : Value);
    }

    if (Cmd == TEXT("set_project_setting"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_project_setting: missing args"));

        FString Section = Args->GetStringField(TEXT("section"));
        FString Key = Args->GetStringField(TEXT("key"));
        FString Value = Args->GetStringField(TEXT("value"));
        FString ConfigFile = Args->HasField(TEXT("config_file"))
            ? Args->GetStringField(TEXT("config_file")) : TEXT("Engine");

        FString IniPath;
        if (ConfigFile == TEXT("Engine"))       IniPath = GEngineIni;
        else if (ConfigFile == TEXT("Game"))    IniPath = GGameIni;
        else if (ConfigFile == TEXT("Editor"))  IniPath = GEditorIni;
        else if (ConfigFile == TEXT("Input"))   IniPath = GInputIni;
        else
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_project_setting: unknown config '%s'"), *ConfigFile));

        GConfig->SetString(*Section, *Key, *Value, *IniPath);
        GConfig->Flush(false, *IniPath);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("get_editor_pref"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_editor_pref: missing args"));

        FString Section = Args->GetStringField(TEXT("section"));
        FString Key = Args->GetStringField(TEXT("key"));

        FString Value;
        GConfig->GetString(*Section, *Key, Value, GEditorPerProjectIni);
        return JsonHelper::Ok(Id, Value.IsEmpty() ? TEXT("(not set)") : Value);
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("SettingsCommands: unknown cmd '%s'"), *Cmd));
}
