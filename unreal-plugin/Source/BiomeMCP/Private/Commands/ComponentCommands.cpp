// Copyright biome-ue-mcp
#include "Commands/ComponentCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "Components/ActorComponent.h"
#include "ScopedTransaction.h"

FString FComponentCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    if (!World)
        return JsonHelper::Error(Id, TEXT("No editor world available"));

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("list_components"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("list_components: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("list_components: actor '%s' not found"), *Label));

        TArray<UActorComponent*> Components;
        Actor->GetComponents(Components);

        FString Result;
        for (UActorComponent* Comp : Components)
        {
            if (Comp)
                Result += FString::Printf(TEXT("%s|%s\\n"), *Comp->GetName(), *Comp->GetClass()->GetName());
        }
        return JsonHelper::Ok(Id, Result);
    }

    if (Cmd == TEXT("get_component"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_component: missing args"));

        FString Label         = Args->GetStringField(TEXT("label"));
        FString ComponentName = Args->GetStringField(TEXT("component_name"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_component: actor '%s' not found"), *Label));

        TArray<UActorComponent*> Components;
        Actor->GetComponents(Components);

        UActorComponent* Found = nullptr;
        for (UActorComponent* Comp : Components)
        {
            if (Comp && Comp->GetName() == ComponentName)
            {
                Found = Comp;
                break;
            }
        }
        if (!Found)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_component: '%s' not found on '%s'"), *ComponentName, *Label));

        // List all float/int/bool properties for quick inspection
        FString Result;
        for (TFieldIterator<FProperty> It(Found->GetClass()); It; ++It)
        {
            FProperty* Prop = *It;
            if (!Prop->HasAnyPropertyFlags(CPF_Edit)) continue;
            FString ValStr;
            Prop->ExportTextItem_Direct(ValStr, Prop->ContainerPtrToValuePtr<void>(Found), nullptr, Found, PPF_None);
            Result += FString::Printf(TEXT("%s:%s\\n"), *Prop->GetName(), *ValStr);
        }
        return JsonHelper::Ok(Id, Result);
    }

    if (Cmd == TEXT("add_component"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("add_component: missing args"));

        FString Label         = Args->GetStringField(TEXT("label"));
        FString ComponentType = Args->GetStringField(TEXT("component_type"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("add_component: actor '%s' not found"), *Label));

        UClass* CompClass = FindObject<UClass>(nullptr, *FString::Printf(TEXT("/Script/Engine.%s"), *ComponentType));
        if (!CompClass)
        {
            for (TObjectIterator<UClass> It; It; ++It)
            {
                if (It->GetName() == ComponentType && It->IsChildOf(UActorComponent::StaticClass()))
                { CompClass = *It; break; }
            }
        }
        if (!CompClass || !CompClass->IsChildOf(UActorComponent::StaticClass()))
            return JsonHelper::Error(Id, FString::Printf(TEXT("add_component: class '%s' not found"), *ComponentType));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "AddComponent", "Add Component"));
        Actor->Modify();
        UActorComponent* NewComp = NewObject<UActorComponent>(Actor, CompClass, NAME_None, RF_Transactional);
        Actor->AddInstanceComponent(NewComp);
        NewComp->RegisterComponent();
        return JsonHelper::Ok(Id, NewComp->GetName());
    }

    if (Cmd == TEXT("remove_component"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("remove_component: missing args"));

        FString Label         = Args->GetStringField(TEXT("label"));
        FString ComponentName = Args->GetStringField(TEXT("component_name"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("remove_component: actor '%s' not found"), *Label));

        TArray<UActorComponent*> Components;
        Actor->GetComponents(Components);

        for (UActorComponent* Comp : Components)
        {
            if (Comp && Comp->GetName() == ComponentName)
            {
                if (Comp->CreationMethod == EComponentCreationMethod::Native)
                    return JsonHelper::Error(Id, FString::Printf(TEXT("remove_component: '%s' is a native component and cannot be removed"), *ComponentName));

                FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "RemoveComponent", "Remove Component"));
                Actor->Modify();
                Comp->DestroyComponent();
                return JsonHelper::Ok(Id, TEXT("ok"));
            }
        }
        return JsonHelper::Error(Id, FString::Printf(TEXT("remove_component: '%s' not found"), *ComponentName));
    }

    if (Cmd == TEXT("set_component_property"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_component_property: missing args"));

        FString Label         = Args->GetStringField(TEXT("label"));
        FString ComponentName = Args->GetStringField(TEXT("comp_name"));
        FString PropName      = Args->GetStringField(TEXT("prop"));
        FString Value         = Args->GetStringField(TEXT("value"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_component_property: actor '%s' not found"), *Label));

        TArray<UActorComponent*> Components;
        Actor->GetComponents(Components);

        UActorComponent* Found = nullptr;
        for (UActorComponent* Comp : Components)
        {
            if (Comp && Comp->GetName() == ComponentName)
            {
                Found = Comp;
                break;
            }
        }
        if (!Found)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_component_property: component '%s' not found"), *ComponentName));

        FProperty* Property = FindFProperty<FProperty>(Found->GetClass(), *PropName);
        if (!Property)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_component_property: property '%s' not found"), *PropName));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetCompProp", "Set Component Property"));
        Found->Modify();
        Property->ImportText_Direct(*Value, Property->ContainerPtrToValuePtr<void>(Found), Found, PPF_None);
        Found->MarkRenderStateDirty();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("ComponentCommands: unknown cmd '%s'"), *Cmd));
}
