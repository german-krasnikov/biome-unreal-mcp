// Copyright biome-ue-mcp
#include "Commands/VFXCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"

// Niagara is optional — gate the full implementation
#if WITH_NIAGARA_EDITOR
#include "Editor.h"
#include "Engine/World.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "NiagaraFunctionLibrary.h"
#endif

#if WITH_NIAGARA_EDITOR

static UNiagaraComponent* FindNiagaraComponent(AActor* Actor)
{
    TArray<UNiagaraComponent*> Comps;
    Actor->GetComponents<UNiagaraComponent>(Comps);
    return Comps.Num() > 0 ? Comps[0] : nullptr;
}

FString FVFXCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("get_niagara"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_niagara: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("get_niagara: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_niagara: actor '%s' not found"), *Label));

        UNiagaraComponent* NC = FindNiagaraComponent(Actor);
        if (!NC)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_niagara: actor '%s' has no NiagaraComponent"), *Label));

        FString SystemName = NC->GetAsset() ? NC->GetAsset()->GetName() : TEXT("none");
        FString Info = FString::Printf(TEXT("System: %s Active:%s"),
            *SystemName, NC->IsActive() ? TEXT("true") : TEXT("false"));
        return JsonHelper::Ok(Id, Info);
    }

    if (Cmd == TEXT("set_niagara_param"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_niagara_param: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString Param = Args->GetStringField(TEXT("param"));
        FString Value = Args->GetStringField(TEXT("value"));

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("set_niagara_param: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_niagara_param: actor '%s' not found"), *Label));

        UNiagaraComponent* NC = FindNiagaraComponent(Actor);
        if (!NC)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_niagara_param: actor '%s' has no NiagaraComponent"), *Label));

        // Try vec3 first (3 comma-separated values), then float
        TArray<FString> Parts;
        Value.ParseIntoArray(Parts, TEXT(","));

        if (Parts.Num() >= 3)
        {
            FVector Vec(FCString::Atof(*Parts[0]), FCString::Atof(*Parts[1]), FCString::Atof(*Parts[2]));
            // TODO(UE5.8+): migrate to UNiagaraParameterCollection / SetVariableVec3 on FNiagaraUserRedirectionParameterStore
            PRAGMA_DISABLE_DEPRECATION_WARNINGS
            NC->SetNiagaraVariableVec3(Param, Vec);
            PRAGMA_ENABLE_DEPRECATION_WARNINGS
        }
        else
        {
            // TODO(UE5.8+): migrate to UNiagaraParameterCollection / SetVariableFloat on FNiagaraUserRedirectionParameterStore
            PRAGMA_DISABLE_DEPRECATION_WARNINGS
            NC->SetNiagaraVariableFloat(Param, FCString::Atof(*Value));
            PRAGMA_ENABLE_DEPRECATION_WARNINGS
        }

        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("play_niagara"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("play_niagara: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("play_niagara: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("play_niagara: actor '%s' not found"), *Label));

        UNiagaraComponent* NC = FindNiagaraComponent(Actor);
        if (!NC)
            return JsonHelper::Error(Id, FString::Printf(TEXT("play_niagara: actor '%s' has no NiagaraComponent"), *Label));

        NC->Activate(true /* bReset */);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("stop_niagara"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("stop_niagara: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("stop_niagara: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("stop_niagara: actor '%s' not found"), *Label));

        UNiagaraComponent* NC = FindNiagaraComponent(Actor);
        if (!NC)
            return JsonHelper::Error(Id, FString::Printf(TEXT("stop_niagara: actor '%s' has no NiagaraComponent"), *Label));

        NC->Deactivate();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("VFXCommands: unknown cmd '%s'"), *Cmd));
}

#else  // !WITH_NIAGARA_EDITOR

FString FVFXCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    return JsonHelper::Error(Id, TEXT("err: niagara_not_available — Niagara plugin not enabled in this project"));
}

#endif  // WITH_NIAGARA_EDITOR
