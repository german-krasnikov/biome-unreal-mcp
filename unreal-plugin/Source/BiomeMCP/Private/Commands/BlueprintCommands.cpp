// Copyright biome-ue-mcp
#include "Commands/BlueprintCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/Blueprint.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Kismet2/CompilerResultsLog.h"
#include "ScopedTransaction.h"

static UBlueprint* LoadBlueprint(const FString& Path, FString& OutErr)
{
    UBlueprint* BP = Cast<UBlueprint>(
        StaticLoadObject(UBlueprint::StaticClass(), nullptr, *Path));
    if (!BP)
        OutErr = FString::Printf(TEXT("blueprint '%s' not found"), *Path);
    return BP;
}

FString FBlueprintCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("get_bp"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_bp: missing args"));

        FString Path = Args->GetStringField(TEXT("path"));
        FString Err;
        UBlueprint* BP = LoadBlueprint(Path, Err);
        if (!BP)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_bp: %s"), *Err));

        FString ParentName = BP->ParentClass ? BP->ParentClass->GetName() : TEXT("none");

        // Count variables
        int32 VarCount = 0;
        if (UClass* GenClass = BP->GeneratedClass)
            for (TFieldIterator<FProperty> It(GenClass, EFieldIterationFlags::None); It; ++It)
                if (It->HasAnyPropertyFlags(CPF_BlueprintVisible))
                    ++VarCount;

        FString Info = FString::Printf(TEXT("Parent: %s Variables: %d Status: %s"),
            *ParentName, VarCount,
            BP->Status == BS_UpToDate ? TEXT("UpToDate") : TEXT("Dirty"));
        return JsonHelper::Ok(Id, Info);
    }

    if (Cmd == TEXT("list_bp_variables"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("list_bp_variables: missing args"));

        FString Path = Args->GetStringField(TEXT("path"));
        FString Err;
        UBlueprint* BP = LoadBlueprint(Path, Err);
        if (!BP)
            return JsonHelper::Error(Id, FString::Printf(TEXT("list_bp_variables: %s"), *Err));

        FString Result;
        for (const FBPVariableDescription& Var : BP->NewVariables)
            Result += FString::Printf(TEXT("%s|%s\n"),
                *Var.VarName.ToString(), *Var.VarType.PinCategory.ToString());

        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("no_variables") : Result.TrimEnd());
    }

    if (Cmd == TEXT("set_bp_variable"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_bp_variable: missing args"));

        FString Path     = Args->GetStringField(TEXT("path"));
        FString Variable = Args->GetStringField(TEXT("variable"));
        FString Value    = Args->GetStringField(TEXT("value"));

        FString Err;
        UBlueprint* BP = LoadBlueprint(Path, Err);
        if (!BP)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_bp_variable: %s"), *Err));

        UClass* GenClass = BP->GeneratedClass;
        if (!GenClass)
            return JsonHelper::Error(Id, TEXT("set_bp_variable: blueprint has no generated class"));

        FProperty* Property = FindFProperty<FProperty>(GenClass, *Variable);
        if (!Property)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_bp_variable: variable '%s' not found"), *Variable));

        // Modify the CDO
        UObject* CDO = GenClass->GetDefaultObject();
        if (!CDO)
            return JsonHelper::Error(Id, TEXT("set_bp_variable: no CDO"));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetBPVar", "Set Blueprint Variable"));
        CDO->Modify();
        Property->ImportText_Direct(*Value, Property->ContainerPtrToValuePtr<void>(CDO), CDO, PPF_None);
        FBlueprintEditorUtils::MarkBlueprintAsModified(BP);

        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("compile_bp"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("compile_bp: missing args"));

        FString Path = Args->GetStringField(TEXT("path"));
        FString Err;
        UBlueprint* BP = LoadBlueprint(Path, Err);
        if (!BP)
            return JsonHelper::Error(Id, FString::Printf(TEXT("compile_bp: %s"), *Err));

        FCompilerResultsLog Results;
        Results.bSilentMode = true;
        EBlueprintCompileOptions Options = EBlueprintCompileOptions::SkipGarbageCollection;
        FKismetEditorUtilities::CompileBlueprint(BP, Options, &Results);

        int32 Errors   = Results.NumErrors;
        int32 Warnings = Results.NumWarnings;
        FString Status = Errors == 0 ? TEXT("ok") : TEXT("errors");
        return JsonHelper::Ok(Id, FString::Printf(TEXT("%s errors:%d warnings:%d"), *Status, Errors, Warnings));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("BlueprintCommands: unknown cmd '%s'"), *Cmd));
}
