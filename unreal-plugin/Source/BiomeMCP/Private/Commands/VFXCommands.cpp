// Copyright biome-ue-mcp
#include "Commands/VFXCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"

#if WITH_NIAGARA_EDITOR
#include "Containers/StringConv.h"
#include "Editor.h"
#include "Engine/World.h"
#include "Misc/App.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include <cstdlib>

namespace
{
bool ParseFloat(const FString& Input, float& Value)
{
    const FString Text = Input.TrimStartAndEnd();
    if (Text.IsEmpty())
        return false;
    const FTCHARToUTF8 Utf8(*Text, Text.Len() + 1);
    const char* Start = Utf8.Get();
    char* End = nullptr;
    Value = std::strtof(Start, &End);
    return End != Start && End == Start + Utf8.Length() && FMath::IsFinite(Value);
}

bool ParseComponents(const FString& Input, TArrayView<float> Values)
{
    TArray<FString> Parts;
    Input.ParseIntoArray(Parts, TEXT(","), false);
    if (Parts.Num() != Values.Num())
        return false;
    for (int32 Index = 0; Index < Values.Num(); ++Index)
        if (!ParseFloat(Parts[Index], Values[Index]))
            return false;
    return true;
}

FString WriteParameter(
    UNiagaraComponent& Component, const FNiagaraVariableBase& Variable, const FString& Input)
{
    const FName Name = Variable.GetName();
    const FNiagaraTypeDefinition& Type = Variable.GetType();
    if (Type == FNiagaraTypeDefinition::GetFloatDef())
    {
        float Value;
        if (!ParseFloat(Input, Value))
            return TEXT("expected a finite float");
        Component.Modify();
        Component.SetVariableFloat(Name, Value);
    }
    else if (Type == FNiagaraTypeDefinition::GetIntDef())
    {
        const FString Text = Input.TrimStartAndEnd();
        TCHAR* End = nullptr;
        const int64 Value = FCString::Strtoi64(*Text, &End, 10);
        if (End == *Text || End != *Text + Text.Len() || Value < MIN_int32 || Value > MAX_int32)
            return TEXT("expected an int32");
        Component.Modify();
        Component.SetVariableInt(Name, static_cast<int32>(Value));
    }
    else if (Type == FNiagaraTypeDefinition::GetBoolDef())
    {
        const FString Text = Input.TrimStartAndEnd();
        const bool bTrue = Text.Equals(TEXT("true"), ESearchCase::IgnoreCase);
        if (!bTrue && !Text.Equals(TEXT("false"), ESearchCase::IgnoreCase))
            return TEXT("expected true or false");
        Component.Modify();
        Component.SetVariableBool(Name, bTrue);
    }
    else if (Type == FNiagaraTypeDefinition::GetVec3Def())
    {
        float Values[3];
        if (!ParseComponents(Input, Values))
            return TEXT("expected three finite components X,Y,Z");
        Component.Modify();
        Component.SetVariableVec3(Name, FVector(Values[0], Values[1], Values[2]));
    }
    else if (Type == FNiagaraTypeDefinition::GetColorDef())
    {
        float Values[4];
        if (!ParseComponents(Input, Values))
            return TEXT("expected four finite components R,G,B,A");
        Component.Modify();
        Component.SetVariableLinearColor(Name, FLinearColor(Values[0], Values[1], Values[2], Values[3]));
    }
    else
    {
        return FString::Printf(TEXT("unsupported Niagara type '%s'"), *Type.GetName());
    }
    return {};
}

TSharedPtr<FJsonValue> ReadParameter(const UNiagaraComponent& Component, const FNiagaraVariableBase& Variable)
{
    const FName Name = Variable.GetName();
    const FNiagaraTypeDefinition& Type = Variable.GetType();
    bool bValid = false;
    if (Type == FNiagaraTypeDefinition::GetFloatDef())
    {
        const float Value = Component.GetVariableFloat(Name, bValid);
        if (bValid && FMath::IsFinite(Value))
            return MakeShared<FJsonValueNumber>(Value);
    }
    else if (Type == FNiagaraTypeDefinition::GetIntDef())
    {
        const int32 Value = Component.GetVariableInt(Name, bValid);
        if (bValid)
            return MakeShared<FJsonValueNumber>(Value);
    }
    else if (Type == FNiagaraTypeDefinition::GetBoolDef())
    {
        const bool Value = Component.GetVariableBool(Name, bValid);
        if (bValid)
            return MakeShared<FJsonValueBoolean>(Value);
    }
    else if (Type == FNiagaraTypeDefinition::GetVec3Def())
    {
        const FVector Value = Component.GetVariableVec3(Name, bValid);
        if (bValid && !Value.ContainsNaN())
            return MakeShared<FJsonValueArray>(TArray<TSharedPtr<FJsonValue>>{
                MakeShared<FJsonValueNumber>(Value.X), MakeShared<FJsonValueNumber>(Value.Y),
                MakeShared<FJsonValueNumber>(Value.Z)});
    }
    else if (Type == FNiagaraTypeDefinition::GetColorDef())
    {
        const FLinearColor Value = Component.GetVariableColor(Name, bValid);
        if (bValid && FMath::IsFinite(Value.R) && FMath::IsFinite(Value.G)
            && FMath::IsFinite(Value.B) && FMath::IsFinite(Value.A))
            return MakeShared<FJsonValueArray>(TArray<TSharedPtr<FJsonValue>>{
                MakeShared<FJsonValueNumber>(Value.R), MakeShared<FJsonValueNumber>(Value.G),
                MakeShared<FJsonValueNumber>(Value.B), MakeShared<FJsonValueNumber>(Value.A)});
    }
    return MakeShared<FJsonValueNull>();
}
}

FString FVFXCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());
    const TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);
    FString Label, ActorId;
    if (!Args.IsValid()
        || (Args->HasField(TEXT("label")) && !Args->TryGetStringField(TEXT("label"), Label))
        || (Args->HasField(TEXT("actor_id")) && !Args->TryGetStringField(TEXT("actor_id"), ActorId))
        || Label.IsEmpty() == ActorId.IsEmpty())
        return JsonHelper::Error(Id, Cmd + TEXT(": specify exactly one of label or actor_id"));

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    if (!World)
        return JsonHelper::Error(Id, Cmd + TEXT(": no editor world"));
    AActor* Actor = nullptr;
    if (!ActorId.IsEmpty())
    {
        FGuid Guid;
        if (!FGuid::Parse(ActorId, Guid))
            return JsonHelper::Error(Id, Cmd + TEXT(": actor_id must be an actor GUID"));
        Actor = FindActorByInstanceGuid(*World, Guid);
    }
    else
    {
        bool Ambiguous = false;
        Actor = FindUniqueActorByLabelOrInstanceGuid(*World, Label, Ambiguous);
        if (Ambiguous)
            return JsonHelper::Error(Id, Cmd + TEXT(": actor selector is ambiguous; use actor_id with the tree GUID"));
    }
    const FString& Target = ActorId.IsEmpty() ? Label : ActorId;
    if (!Actor)
        return JsonHelper::Error(Id, FString::Printf(TEXT("%s: actor '%s' not found"), *Cmd, *Target));
    FString Selector;
    if (Args->HasField(TEXT("component")) && !Args->TryGetStringField(TEXT("component"), Selector))
        return JsonHelper::Error(Id, Cmd + TEXT(": component must be a string"));
    TArray<UNiagaraComponent*> Components;
    Actor->GetComponents(Components);
    if (Components.IsEmpty())
        return JsonHelper::Error(Id, FString::Printf(TEXT("%s: actor '%s' has no NiagaraComponent"), *Cmd, *Target));
    UNiagaraComponent* Component = nullptr;
    if (Selector.IsEmpty() && Components.Num() == 1)
        Component = Components[0];
    else if (!Selector.IsEmpty())
    {
        UNiagaraComponent** Match = Components.FindByPredicate([&Selector](const UNiagaraComponent* Candidate)
        {
            return Candidate->GetName() == Selector;
        });
        if (Match) Component = *Match;
    }
    if (!Component)
    {
        TArray<FString> Names;
        for (const UNiagaraComponent* Candidate : Components) Names.Add(Candidate->GetName());
        Names.Sort();
        return JsonHelper::Error(Id, FString::Printf(TEXT("%s: select a Niagara component by name (%s)"),
            *Cmd, *FString::Join(Names, TEXT(", "))));
    }
    const UNiagaraSystem* System = Component->GetAsset();
    if (!System)
        return JsonHelper::Error(Id, FString::Printf(TEXT("%s: actor '%s' has no Niagara system asset"), *Cmd, *Target));

    if (Cmd == TEXT("play_niagara"))
    {
        if (!FApp::CanEverRender())
            return JsonHelper::Error(Id, TEXT("play_niagara: rendering is unavailable in this editor session"));
        Component->Activate(true);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }
    if (Cmd == TEXT("stop_niagara"))
    {
        // Deactivate cancels activation queued while Niagara is compiling.
        // An active component can keep simulating until the last particle dies.
        Component->Deactivate();
        if (IsValid(Component) && Component->IsActive())
            Component->DeactivateImmediate();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    TArray<FNiagaraVariable> Parameters;
    System->GetExposedParameters().GetUserParameters(Parameters);
    for (FNiagaraVariable& Parameter : Parameters)
        FNiagaraUserRedirectionParameterStore::MakeUserVariable(Parameter);

    if (Cmd == TEXT("get_niagara"))
    {
        const TSharedPtr<FJsonObject> Result = MakeShared<FJsonObject>();
        Result->SetStringField(TEXT("asset"), System->GetPathName());
        Result->SetStringField(TEXT("component"), Component->GetName());
        Result->SetStringField(TEXT("actor_id"), Actor->GetActorInstanceGuid().ToString(
            EGuidFormats::DigitsWithHyphensLower));
        Result->SetBoolField(TEXT("active"), Component->IsActive());
        const TSharedPtr<FJsonObject> Values = MakeShared<FJsonObject>();
        for (const FNiagaraVariable& Parameter : Parameters)
        {
            const TSharedPtr<FJsonObject> Entry = MakeShared<FJsonObject>();
            Entry->SetStringField(TEXT("type"), Parameter.GetType().GetName());
            Entry->SetField(TEXT("value"), ReadParameter(*Component, Parameter));
            Values->SetObjectField(Parameter.GetName().ToString(), Entry);
        }
        Result->SetObjectField(TEXT("parameters"), Values);
        return JsonHelper::Ok(Id, JsonHelper::Stringify(Result));
    }
    if (Cmd == TEXT("set_niagara_param"))
    {
        FString Name;
        FString Input;
        if (!Args->TryGetStringField(TEXT("param"), Name) || Name.IsEmpty()
            || !Args->TryGetStringField(TEXT("value"), Input))
            return JsonHelper::Error(Id, TEXT("set_niagara_param: param and value are required"));

        if (!Name.StartsWith(TEXT("User.")))
            Name = TEXT("User.") + Name;
        const FName ParameterName(*Name);
        const FNiagaraVariable* Parameter = Parameters.FindByPredicate(
            [ParameterName](const FNiagaraVariable& Item) { return Item.GetName() == ParameterName; });
        if (!Parameter)
            return JsonHelper::Error(Id, FString::Printf(TEXT("Unknown exposed Niagara parameter '%s'"), *Name));
        const FString Error = WriteParameter(*Component, *Parameter, Input);
        return Error.IsEmpty() ? JsonHelper::Ok(Id, TEXT("ok"))
            : JsonHelper::Error(Id, FString::Printf(TEXT("Niagara parameter '%s': %s"), *Name, *Error));
    }
    return JsonHelper::Error(Id, FString::Printf(TEXT("VFXCommands: unknown cmd '%s'"), *Cmd));
}

#else

FString FVFXCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    return JsonHelper::Error(Id, TEXT("err: niagara_not_available — Niagara plugin not enabled in this project"));
}

#endif
