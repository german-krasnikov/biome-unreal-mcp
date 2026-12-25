// Copyright biome-ue-mcp
#include "Commands/ActorCommands.h"
#include "ActorEditorUtils.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Editor/EditorEngine.h"
#include "ScopedTransaction.h"
#include "Subsystems/EditorActorSubsystem.h"

AActor* FindActorByLabel(UWorld* World, const FString& Label)
{
    for (TActorIterator<AActor> It(World); It; ++It)
        if (It->GetActorLabel() == Label) return *It;
    return nullptr;
}

AActor* FindActorByInstanceGuid(UWorld& World, const FGuid& ActorId)
{
    for (TActorIterator<AActor> It(&World); It; ++It)
        if (It->GetActorInstanceGuid() == ActorId) return *It;
    return nullptr;
}

AActor* FindUniqueActorByLabel(UWorld& World, const FString& Label, bool& Ambiguous)
{
    Ambiguous = false;
    AActor* Match = nullptr;
    for (TActorIterator<AActor> It(&World); It; ++It)
    {
        if (It->GetActorLabel() != Label) continue;
        if (Match)
        {
            Ambiguous = true;
            return nullptr;
        }
        Match = *It;
    }
    return Match;
}

AActor* FindUniqueActorByLabelOrInstanceGuid(UWorld& World, const FString& LabelOrId, bool& Ambiguous)
{
    AActor* LabelMatch = FindUniqueActorByLabel(World, LabelOrId, Ambiguous);
    if (Ambiguous) return nullptr;
    FGuid ActorId;
    if (FGuid::Parse(LabelOrId, ActorId))
    {
        AActor* Actor = FindActorByInstanceGuid(World, ActorId);
        Ambiguous = LabelMatch && Actor && LabelMatch != Actor;
        return Ambiguous ? nullptr : (Actor ? Actor : LabelMatch);
    }
    return LabelMatch;
}

UClass* FindConcreteClass(const FString& Name, const UClass* Base)
{
    auto IsUsable = [Base](const UClass* Class)
    {
        return Class && Class->IsChildOf(Base) && !Class->HasAnyClassFlags(CLASS_Abstract | CLASS_Deprecated | CLASS_NewerVersionExists);
    };
    UClass* EngineClass = FindObject<UClass>(nullptr, *FString::Printf(TEXT("/Script/Engine.%s"), *Name));
    if (IsUsable(EngineClass)) return EngineClass;
    for (TObjectIterator<UClass> It; It; ++It)
        if (It->GetName() == Name && IsUsable(*It)) return *It;
    return nullptr;
}

/** Why Unreal would not store this label, or an empty text. Trims the label, as SetActorLabel does. */
static FString FindLabelProblem(FString& Label)
{
    Label.TrimStartAndEndInline();
    FText Reason;
    return FActorEditorUtils::ValidateActorName(FText::FromString(Label), Reason) ? FString() : Reason.ToString();
}

/** The same for a label that a new actor gets. Most commands find an actor by its label, so it has to be free. */
static FString FindNewLabelProblem(UWorld* World, FString& Label)
{
    const FString Problem = FindLabelProblem(Label);
    if (!Problem.IsEmpty()) return Problem;
    return FindActorByLabel(World, Label) ? FString::Printf(TEXT("label '%s' is already in use"), *Label) : FString();
}

FString FActorCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    if (!World)
        return JsonHelper::Error(Id, TEXT("No editor world available"));

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("create_actor"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("create_actor: missing args"));

        const FString ClassName = JsonHelper::GetString(*Args, TEXT("actor_class"), TEXT("class_name"));
        FString Label;
        Args->TryGetStringField(TEXT("label"), Label);
        FVector Location = FVector::ZeroVector;
        if (JsonHelper::GetVector(*Args, TEXT("location"), Location) == EVectorArg::Invalid)
            return JsonHelper::Error(Id, TEXT("create_actor: location must be X,Y,Z, for example 100,0,50"));
        if (!Label.IsEmpty())
        {
            const FString Problem = FindNewLabelProblem(World, Label);
            if (!Problem.IsEmpty())
                return JsonHelper::Error(Id, TEXT("create_actor: cannot use this label: ") + Problem);
        }
        UClass* ActorClass = FindConcreteClass(ClassName, AActor::StaticClass());
        if (!ActorClass)
            return JsonHelper::Error(Id, FString::Printf(
                TEXT("create_actor: no actor class '%s' to place; write the name without the A prefix, for example PointLight"), *ClassName));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "CreateActor", "Create Actor"));
        // Unreal chooses the object name. Asking for one that is in use stops the editor.
        FActorSpawnParameters Params;
        Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        AActor* Actor = World->SpawnActor<AActor>(ActorClass, Location, FRotator::ZeroRotator, Params);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("create_actor: Unreal did not create a '%s'"), *ClassName));

        // A plain Actor has no root component and so no position. The editor adds one when you place it by hand.
        if (!Actor->GetRootComponent())
        {
            USceneComponent* Root = NewObject<USceneComponent>(
                Actor, USceneComponent::GetDefaultSceneRootVariableName(), RF_Transactional);
            Root->bVisualizeComponent = true;
            Actor->SetRootComponent(Root);
            Actor->AddInstanceComponent(Root);
            Root->RegisterComponent();
        }
        Actor->SetActorLocation(Location);
        if (Label.IsEmpty())
            FActorLabelUtilities::SetActorLabelUnique(Actor, Actor->GetDefaultActorLabel());
        else
            Actor->SetActorLabel(Label);
        return JsonHelper::Ok(Id, Actor->GetActorLabel());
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

        FString Label, ActorId;
        if ((Args->HasField(TEXT("label")) && !Args->TryGetStringField(TEXT("label"), Label))
            || (Args->HasField(TEXT("actor_id")) && !Args->TryGetStringField(TEXT("actor_id"), ActorId))
            || Label.IsEmpty() == ActorId.IsEmpty())
            return JsonHelper::Error(Id, TEXT("rename_actor: specify exactly one of label or actor_id"));
        FString NewLabel = Args->GetStringField(TEXT("new_label"));
        const FString Problem = FindLabelProblem(NewLabel);
        if (!Problem.IsEmpty())
            return JsonHelper::Error(Id, TEXT("rename_actor: cannot use this label: ") + Problem);

        AActor* Actor;
        if (!ActorId.IsEmpty())
        {
            FGuid Guid;
            if (!FGuid::Parse(ActorId, Guid))
                return JsonHelper::Error(Id, TEXT("rename_actor: actor_id must be an actor GUID"));
            Actor = FindActorByInstanceGuid(*World, Guid);
        }
        else
        {
            bool Ambiguous = false;
            Actor = FindUniqueActorByLabel(*World, Label, Ambiguous);
            if (Ambiguous)
                return JsonHelper::Error(Id, TEXT("rename_actor: actor label is ambiguous; use actor_id with the tree GUID"));
        }
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("rename_actor: actor '%s' not found"),
                *(ActorId.IsEmpty() ? Label : ActorId)));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "RenameActor", "Rename Actor"));
        Actor->Modify();
        Actor->SetActorLabel(NewLabel);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("duplicate_actor"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("duplicate_actor: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString NewLabel = Args->HasField(TEXT("new_label")) ? Args->GetStringField(TEXT("new_label")) : TEXT("");
        FVector Offset(0, 0, 100);
        if (JsonHelper::GetVector(*Args, TEXT("offset"), Offset) == EVectorArg::Invalid)
            return JsonHelper::Error(Id, TEXT("duplicate_actor: offset must be X,Y,Z, for example 0,0,100"));
        if (!NewLabel.IsEmpty())
        {
            const FString Problem = FindNewLabelProblem(World, NewLabel);
            if (!Problem.IsEmpty())
                return JsonHelper::Error(Id, TEXT("duplicate_actor: cannot use this label: ") + Problem);
        }

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("duplicate_actor: actor '%s' not found"), *Label));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "DuplicateActor", "Duplicate Actor"));
        AActor* Dupe = GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->DuplicateActor(Actor, World, Offset);
        if (!Dupe)
            return JsonHelper::Error(Id, FString::Printf(TEXT("duplicate_actor: Unreal did not copy '%s'"), *Label));
        if (NewLabel.IsEmpty())
            FActorLabelUtilities::SetActorLabelUnique(Dupe, Label + TEXT("_Copy"));
        else
            Dupe->SetActorLabel(NewLabel);

        return JsonHelper::Ok(Id, FString::Printf(TEXT("duplicated:%s"), *Dupe->GetActorLabel()));
    }

    if (Cmd == TEXT("reparent_actor"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("reparent_actor: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString ParentLabel = Args->GetStringField(TEXT("parent_label"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("reparent_actor: actor '%s' not found"), *Label));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "ReparentActor", "Reparent Actor"));
        Actor->Modify();

        if (ParentLabel.IsEmpty())
        {
            Actor->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
        }
        else
        {
            AActor* Parent = FindActorByLabel(World, ParentLabel);
            if (!Parent)
                return JsonHelper::Error(Id, FString::Printf(TEXT("reparent_actor: parent '%s' not found"), *ParentLabel));
            Actor->AttachToActor(Parent, FAttachmentTransformRules::KeepWorldTransform);
        }
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("describe_actor"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("describe_actor: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("describe_actor: actor '%s' not found"), *Label));

        FTransform T = Actor->GetActorTransform();
        FVector Loc = T.GetLocation();
        FRotator Rot = T.GetRotation().Rotator();
        FVector Scale = T.GetScale3D();
        FBox Bounds = Actor->GetComponentsBoundingBox();

        FString Info = FString::Printf(
            TEXT("Label:%s Class:%s Loc:%.1f,%.1f,%.1f Rot:%.1f,%.1f,%.1f Scale:%.2f,%.2f,%.2f Hidden:%s"),
            *Actor->GetActorLabel(), *Actor->GetClass()->GetName(),
            Loc.X, Loc.Y, Loc.Z, Rot.Pitch, Rot.Yaw, Rot.Roll,
            Scale.X, Scale.Y, Scale.Z,
            Actor->IsHidden() ? TEXT("true") : TEXT("false"));

        // Bounds
        if (Bounds.IsValid)
        {
            FVector Extent = Bounds.GetExtent();
            Info += FString::Printf(TEXT("\\nBounds:%.1f,%.1f,%.1f"), Extent.X, Extent.Y, Extent.Z);
        }

        // Components
        TArray<UActorComponent*> Components;
        Actor->GetComponents(Components);
        for (UActorComponent* Comp : Components)
        {
            if (Comp)
                Info += FString::Printf(TEXT("\\nComp:%s|%s"), *Comp->GetName(), *Comp->GetClass()->GetName());
        }

        // Tags
        for (const FName& Tag : Actor->Tags)
            Info += FString::Printf(TEXT("\\nTag:%s"), *Tag.ToString());

        Info = Info.Replace(TEXT("\""), TEXT("\\\""), ESearchCase::CaseSensitive);
        return JsonHelper::Ok(Id, Info);
    }

    if (Cmd == TEXT("set_actor_hidden"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_actor_hidden: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        bool bHidden = Args->GetBoolField(TEXT("hidden"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_actor_hidden: actor '%s' not found"), *Label));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetActorHidden", "Set Actor Hidden"));
        Actor->Modify();
        Actor->SetIsTemporarilyHiddenInEditor(!bHidden ? false : true);
        Actor->SetActorHiddenInGame(bHidden);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("get_actor_properties"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_actor_properties: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString Category = Args->HasField(TEXT("category")) ? Args->GetStringField(TEXT("category")) : TEXT("");

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_actor_properties: actor '%s' not found"), *Label));

        FString Result;
        for (TFieldIterator<FProperty> It(Actor->GetClass()); It; ++It)
        {
            FProperty* Prop = *It;
            if (!Prop->HasAnyPropertyFlags(CPF_Edit)) continue;
            if (!Category.IsEmpty())
            {
                FString PropCategory = Prop->GetMetaData(TEXT("Category"));
                if (!PropCategory.Contains(Category)) continue;
            }
            FString ValStr;
            Prop->ExportTextItem_Direct(ValStr, Prop->ContainerPtrToValuePtr<void>(Actor), nullptr, Actor, PPF_None);
            if (!Result.IsEmpty()) Result += TEXT("\\n");
            Result += FString::Printf(TEXT("%s:%s"), *Prop->GetName(), *ValStr);
        }
        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("(no properties)") : Result);
    }

    if (Cmd == TEXT("inspect"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("inspect: missing args"));

        FString LabelsStr = Args->GetStringField(TEXT("labels"));
        if (LabelsStr.IsEmpty())
            return JsonHelper::Error(Id, TEXT("inspect: labels parameter is required"));

        bool bCompress = Args->HasField(TEXT("compress")) && Args->GetBoolField(TEXT("compress"));

        TArray<FString> Labels;
        LabelsStr.ParseIntoArray(Labels, TEXT(","));

        FString Result;
        for (const FString& Label : Labels)
        {
            FString Trimmed = Label.TrimStartAndEnd();
            if (Trimmed.IsEmpty()) continue;

            AActor* Actor = FindActorByLabel(World, Trimmed);
            if (!Actor)
            {
                Result += FString::Printf(TEXT("--- %s: NOT FOUND\\n"), *Trimmed);
                continue;
            }

            Result += FString::Printf(TEXT("--- %s [%s]\\n"),
                *Actor->GetActorLabel(), *Actor->GetClass()->GetName());

            TArray<UActorComponent*> Components;
            Actor->GetComponents(Components);
            for (UActorComponent* Comp : Components)
            {
                if (!Comp) continue;
                Result += FString::Printf(TEXT("  %s|%s\\n"), *Comp->GetName(), *Comp->GetClass()->GetName());

                if (!bCompress)
                {
                    for (TFieldIterator<FProperty> It(Comp->GetClass()); It; ++It)
                    {
                        if (!It->HasAnyPropertyFlags(CPF_Edit)) continue;
                        FString ValStr;
                        It->ExportTextItem_Direct(ValStr, It->ContainerPtrToValuePtr<void>(Comp), nullptr, Comp, PPF_None);
                        Result += FString::Printf(TEXT("    %s:%s\\n"), *It->GetName(), *ValStr);
                    }
                }
            }
        }

        // Use FJsonObject for large responses to avoid Printf truncation
        TSharedPtr<FJsonObject> ResultObj = MakeShareable(new FJsonObject());
        ResultObj->SetStringField(TEXT("id"), Id);
        ResultObj->SetBoolField(TEXT("ok"), true);
        ResultObj->SetStringField(TEXT("data"), Result);
        return JsonHelper::Stringify(ResultObj);
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("ActorCommands: unknown cmd '%s'"), *Cmd));
}
