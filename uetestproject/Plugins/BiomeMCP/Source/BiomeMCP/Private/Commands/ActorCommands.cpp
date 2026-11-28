// Copyright biome-ue-mcp
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Editor/EditorEngine.h"
#include "ScopedTransaction.h"

AActor* FindActorByLabel(UWorld* World, const FString& Label)
{
    for (TActorIterator<AActor> It(World); It; ++It)
        if (It->GetActorLabel() == Label) return *It;
    return nullptr;
}

static TSharedPtr<FJsonObject> GetArgs(const FString& Json)
{
    TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
    if (!Root.IsValid()) return nullptr;
    return Root->GetObjectField(TEXT("args"));
}

FString FActorCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    if (!World)
        return JsonHelper::Error(Id, TEXT("No editor world available"));

    TSharedPtr<FJsonObject> Args = GetArgs(Json);

    if (Cmd == TEXT("create_actor"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("create_actor: missing args"));

        FString ClassName = Args->GetStringField(TEXT("class_name"));
        FString Label     = Args->GetStringField(TEXT("label"));

        // Find the UClass by name
        UClass* ActorClass = FindObject<UClass>(nullptr, *FString::Printf(TEXT("/Script/Engine.%s"), *ClassName));
        if (!ActorClass)
        {
            for (TObjectIterator<UClass> It; It; ++It)
            {
                if (It->GetName() == ClassName && It->IsChildOf(AActor::StaticClass()))
                { ActorClass = *It; break; }
            }
        }
        if (!ActorClass || !ActorClass->IsChildOf(AActor::StaticClass()))
            ActorClass = AActor::StaticClass(); // fallback to plain AActor

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "CreateActor", "Create Actor"));
        FActorSpawnParameters Params;
        Params.Name = FName(*Label);
        AActor* Actor = World->SpawnActor<AActor>(ActorClass, FVector::ZeroVector, FRotator::ZeroRotator, Params);
        if (!Actor)
            return JsonHelper::Error(Id, TEXT("create_actor: SpawnActor returned null"));

        Actor->SetActorLabel(Label);
        return JsonHelper::Ok(Id, Label);
    }

    if (Cmd == TEXT("delete_actor"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("delete_actor: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("delete_actor: actor '%s' not found"), *Label));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "DeleteActor", "Delete Actor"));
        World->DestroyActor(Actor);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("get_actor"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_actor: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_actor: actor '%s' not found"), *Label));

        FTransform T = Actor->GetActorTransform();
        FVector Loc  = T.GetLocation();
        FRotator Rot = T.GetRotation().Rotator();
        FVector Scale = T.GetScale3D();

        FString Info = FString::Printf(
            TEXT("Label:%s Class:%s Loc:%.1f,%.1f,%.1f Rot:%.1f,%.1f,%.1f Scale:%.2f,%.2f,%.2f"),
            *Actor->GetActorLabel(), *Actor->GetClass()->GetName(),
            Loc.X, Loc.Y, Loc.Z,
            Rot.Pitch, Rot.Yaw, Rot.Roll,
            Scale.X, Scale.Y, Scale.Z);

        // Escape newlines if any
        Info = Info.Replace(TEXT("\""), TEXT("\\\""), ESearchCase::CaseSensitive);
        return JsonHelper::Ok(Id, Info);
    }

    if (Cmd == TEXT("set_actor_property"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_actor_property: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString Prop  = Args->GetStringField(TEXT("prop"));
        FString Value = Args->GetStringField(TEXT("value"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_actor_property: actor '%s' not found"), *Label));

        FProperty* Property = FindFProperty<FProperty>(Actor->GetClass(), *Prop);
        if (!Property)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_actor_property: property '%s' not found"), *Prop));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetActorProp", "Set Actor Property"));
        Actor->Modify();
        Property->ImportText_Direct(*Value, Property->ContainerPtrToValuePtr<void>(Actor), Actor, PPF_None);
        Actor->PostEditChange();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("rename_actor"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("rename_actor: missing args"));

        FString Label    = Args->GetStringField(TEXT("label"));
        FString NewLabel = Args->GetStringField(TEXT("new_label"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("rename_actor: actor '%s' not found"), *Label));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "RenameActor", "Rename Actor"));
        Actor->Modify();
        Actor->SetActorLabel(NewLabel);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("ActorCommands: unknown cmd '%s'"), *Cmd));
}
