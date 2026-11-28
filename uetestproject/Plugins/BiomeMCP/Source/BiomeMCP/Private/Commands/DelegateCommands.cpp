// Copyright biome-ue-mcp
#include "Commands/DelegateCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "UObject/UnrealType.h"

FString FDelegateCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    if (!World)
        return JsonHelper::Error(Id, TEXT("No editor world available"));

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("list_delegates"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("list_delegates: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("list_delegates: actor '%s' not found"), *Label));

        FString Result;
        for (TFieldIterator<FMulticastDelegateProperty> It(Actor->GetClass()); It; ++It)
        {
            if (!Result.IsEmpty()) Result += TEXT("\\n");
            Result += FString::Printf(TEXT("%s|%s"), *It->GetName(), *It->GetClass()->GetName());
        }
        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("(none)") : Result);
    }

    if (Cmd == TEXT("get_delegate_bindings"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_delegate_bindings: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString DelegateName = Args->GetStringField(TEXT("delegate_name"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_delegate_bindings: actor '%s' not found"), *Label));

        FMulticastDelegateProperty* Prop = FindFProperty<FMulticastDelegateProperty>(Actor->GetClass(), *DelegateName);
        if (!Prop)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_delegate_bindings: delegate '%s' not found"), *DelegateName));

        const FMulticastScriptDelegate* Delegate = Prop->GetMulticastDelegate(Prop->ContainerPtrToValuePtr<void>(Actor));
        if (!Delegate)
            return JsonHelper::Ok(Id, TEXT("(no bindings)"));

        bool bIsBound = Delegate->IsBound();
        return JsonHelper::Ok(Id, bIsBound ? TEXT("bound") : TEXT("(no bindings)"));
    }

    if (Cmd == TEXT("bind_delegate"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("bind_delegate: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString DelegateName = Args->GetStringField(TEXT("delegate_name"));
        FString TargetLabel = Args->GetStringField(TEXT("target_label"));
        FString FunctionName = Args->GetStringField(TEXT("function_name"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("bind_delegate: actor '%s' not found"), *Label));

        AActor* Target = FindActorByLabel(World, TargetLabel);
        if (!Target)
            return JsonHelper::Error(Id, FString::Printf(TEXT("bind_delegate: target '%s' not found"), *TargetLabel));

        FMulticastDelegateProperty* Prop = FindFProperty<FMulticastDelegateProperty>(Actor->GetClass(), *DelegateName);
        if (!Prop)
            return JsonHelper::Error(Id, FString::Printf(TEXT("bind_delegate: delegate '%s' not found"), *DelegateName));

        FScriptDelegate NewBinding;
        NewBinding.BindUFunction(Target, FName(*FunctionName));

        FMulticastScriptDelegate* Delegate = const_cast<FMulticastScriptDelegate*>(
            Prop->GetMulticastDelegate(Prop->ContainerPtrToValuePtr<void>(Actor)));
        if (Delegate)
        {
            Delegate->AddUnique(NewBinding);
            return JsonHelper::Ok(Id, FString::Printf(TEXT("bound:%s->%s"), *TargetLabel, *FunctionName));
        }
        return JsonHelper::Error(Id, TEXT("bind_delegate: failed to access delegate"));
    }

    if (Cmd == TEXT("unbind_delegate"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("unbind_delegate: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString DelegateName = Args->GetStringField(TEXT("delegate_name"));
        FString TargetLabel = Args->GetStringField(TEXT("target_label"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("unbind_delegate: actor '%s' not found"), *Label));

        FMulticastDelegateProperty* Prop = FindFProperty<FMulticastDelegateProperty>(Actor->GetClass(), *DelegateName);
        if (!Prop)
            return JsonHelper::Error(Id, FString::Printf(TEXT("unbind_delegate: delegate '%s' not found"), *DelegateName));

        FMulticastScriptDelegate* Delegate = const_cast<FMulticastScriptDelegate*>(
            Prop->GetMulticastDelegate(Prop->ContainerPtrToValuePtr<void>(Actor)));
        if (!Delegate)
            return JsonHelper::Error(Id, TEXT("unbind_delegate: failed to access delegate"));

        if (TargetLabel.IsEmpty())
        {
            Delegate->Clear();
            return JsonHelper::Ok(Id, TEXT("unbound:all"));
        }

        AActor* Target = FindActorByLabel(World, TargetLabel);
        if (Target)
            Delegate->RemoveAll(Target);
        return JsonHelper::Ok(Id, FString::Printf(TEXT("unbound:%s"), *TargetLabel));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("DelegateCommands: unknown cmd '%s'"), *Cmd));
}
