// Copyright biome-ue-mcp
#include "Commands/ComponentCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "Components/ActorComponent.h"
#include "Kismet2/ComponentEditorUtils.h"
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
        FString ComponentName = JsonHelper::GetString(*Args, TEXT("comp_name"), TEXT("component_name"));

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
        FString ComponentType = JsonHelper::GetString(*Args, TEXT("component_class"), TEXT("component_type"));
        FString NewName;
        Args->TryGetStringField(TEXT("comp_name"), NewName);

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("add_component: actor '%s' not found"), *Label));

        UClass* CompClass = FindConcreteClass(ComponentType, UActorComponent::StaticClass());
        if (!CompClass)
            return JsonHelper::Error(Id, FString::Printf(
                TEXT("add_component: no component class '%s' to add; write the name without the U prefix, for example PointLightComponent"),
                *ComponentType));
        if (!Actor->IsA(CompClass->ClassWithin))
            return JsonHelper::Error(Id, FString::Printf(TEXT("add_component: '%s' only works inside a '%s' actor"),
                *ComponentType, *CompClass->ClassWithin->GetName()));
        if (!NewName.IsEmpty() && !FName::IsValidXName(NewName, INVALID_OBJECTNAME_CHARACTERS))
            return JsonHelper::Error(Id, FString::Printf(TEXT("add_component: '%s' is not a valid component name"), *NewName));
        // A new object with a name in use would overwrite the old one, even one that only Undo can still reach.
        if (!NewName.IsEmpty() && StaticFindObjectFast(nullptr, Actor, FName(*NewName)))
            return JsonHelper::Error(Id, FString::Printf(
                TEXT("add_component: the name '%s' is taken on '%s', perhaps by a component that Undo can restore; use another name"),
                *NewName, *Label));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "AddComponent", "Add Component"));
        Actor->Modify();
        UActorComponent* NewComp = NewObject<UActorComponent>(
            Actor, CompClass, NewName.IsEmpty() ? NAME_None : FName(*NewName), RF_Transactional);
        if (USceneComponent* SceneComp = Cast<USceneComponent>(NewComp))
        {
            // Without a parent the component would stay at the world origin.
            if (USceneComponent* Root = Actor->GetRootComponent())
            {
                // Unreal refuses a less mobile child. The editor adjusts it in the same way.
                if (SceneComp->Mobility < Root->Mobility)
                    SceneComp->Mobility = Root->Mobility;
                SceneComp->SetupAttachment(Root);
            }
            else
                Actor->SetRootComponent(SceneComp);
        }
        Actor->AddInstanceComponent(NewComp);
        NewComp->RegisterComponent();
        return JsonHelper::Ok(Id, NewComp->GetName());
    }

    if (Cmd == TEXT("remove_component"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("remove_component: missing args"));

        FString Label         = Args->GetStringField(TEXT("label"));
        FString ComponentName = JsonHelper::GetString(*Args, TEXT("comp_name"), TEXT("component_name"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("remove_component: actor '%s' not found"), *Label));

        TArray<UActorComponent*> Components;
        Actor->GetComponents(Components);

        for (UActorComponent* Comp : Components)
        {
            if (Comp && Comp->GetName() == ComponentName)
            {
                if (!FComponentEditorUtils::CanDeleteComponent(Comp))
                    return JsonHelper::Error(Id, FString::Printf(
                        TEXT("remove_component: '%s' belongs to the actor's class or is its default root, so it cannot be removed"),
                        *ComponentName));

                FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "RemoveComponent", "Remove Component"));
                Actor->Modify();
                Comp->Modify();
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
