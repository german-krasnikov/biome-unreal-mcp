// Copyright biome-ue-mcp
#include "Commands/MaterialCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetToolsModule.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Factories/MaterialInstanceConstantFactoryNew.h"
#include "Components/MeshComponent.h"
#include "ScopedTransaction.h"

FString FMaterialCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("create_material"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("create_material: missing args"));

        FString Path   = Args->GetStringField(TEXT("path"));
        FString Parent = Args->GetStringField(TEXT("parent"));

        // Load parent material
        UMaterialInterface* ParentMat = Cast<UMaterialInterface>(
            StaticLoadObject(UMaterialInterface::StaticClass(), nullptr, *Parent));
        if (!ParentMat)
            return JsonHelper::Error(Id, FString::Printf(TEXT("create_material: parent '%s' not found"), *Parent));

        // Create instance via IAssetTools
        IAssetTools& AssetTools = FModuleManager::LoadModuleChecked<FAssetToolsModule>("AssetTools").Get();
        FString PackagePath = FPackageName::GetLongPackagePath(Path);
        FString AssetName   = FPackageName::GetLongPackageAssetName(Path);

        UMaterialInstanceConstantFactoryNew* Factory = NewObject<UMaterialInstanceConstantFactoryNew>();
        Factory->InitialParent = ParentMat;

        UObject* NewAsset = AssetTools.CreateAsset(AssetName, PackagePath,
            UMaterialInstanceConstant::StaticClass(), Factory);
        if (!NewAsset)
            return JsonHelper::Error(Id, TEXT("create_material: CreateAsset failed"));

        return JsonHelper::Ok(Id, FString::Printf(TEXT("created: %s"), *Path));
    }

    if (Cmd == TEXT("get_material"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_material: missing args"));

        FString Path = Args->GetStringField(TEXT("path"));
        UMaterialInterface* Mat = Cast<UMaterialInterface>(
            StaticLoadObject(UMaterialInterface::StaticClass(), nullptr, *Path));
        if (!Mat)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_material: '%s' not found"), *Path));

        // Gather scalar parameters
        TArray<FMaterialParameterInfo> ScalarInfos;
        TArray<FGuid> ScalarGuids;
        Mat->GetAllScalarParameterInfo(ScalarInfos, ScalarGuids);

        TArray<FMaterialParameterInfo> VectorInfos;
        TArray<FGuid> VectorGuids;
        Mat->GetAllVectorParameterInfo(VectorInfos, VectorGuids);

        FString Result;
        for (const FMaterialParameterInfo& Info : ScalarInfos)
        {
            float Val = 0.f;
            Mat->GetScalarParameterValue(Info, Val);
            Result += FString::Printf(TEXT("scalar:%s=%.4f\n"), *Info.Name.ToString(), Val);
        }
        for (const FMaterialParameterInfo& Info : VectorInfos)
        {
            FLinearColor Val;
            Mat->GetVectorParameterValue(Info, Val);
            Result += FString::Printf(TEXT("vector:%s=%.3f,%.3f,%.3f,%.3f\n"),
                *Info.Name.ToString(), Val.R, Val.G, Val.B, Val.A);
        }

        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("no_params") : Result.TrimEnd());
    }

    if (Cmd == TEXT("set_material_param"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_material_param: missing args"));

        FString Path  = Args->GetStringField(TEXT("path"));
        FString Param = Args->GetStringField(TEXT("param"));
        FString Value = Args->GetStringField(TEXT("value"));

        UMaterialInstanceConstant* MIC = Cast<UMaterialInstanceConstant>(
            StaticLoadObject(UMaterialInstanceConstant::StaticClass(), nullptr, *Path));
        if (!MIC)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_material_param: '%s' not found or not an instance"), *Path));

        // Try scalar (single float)
        TArray<FString> Parts;
        Value.ParseIntoArray(Parts, TEXT(","));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetMatParam", "Set Material Parameter"));
        MIC->Modify();

        if (Parts.Num() >= 4)
        {
            // Vector parameter
            FLinearColor Color(FCString::Atof(*Parts[0]), FCString::Atof(*Parts[1]),
                               FCString::Atof(*Parts[2]), FCString::Atof(*Parts[3]));
            MIC->SetVectorParameterValueEditorOnly(FMaterialParameterInfo(*Param), Color);
        }
        else
        {
            // Scalar parameter
            MIC->SetScalarParameterValueEditorOnly(FMaterialParameterInfo(*Param),
                FCString::Atof(*Value));
        }

        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("assign_material"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("assign_material: missing args"));

        FString Label    = Args->GetStringField(TEXT("label"));
        FString MatPath  = Args->GetStringField(TEXT("material"));
        int32   Slot     = 0;
        Args->TryGetNumberField(TEXT("slot"), Slot);

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("assign_material: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("assign_material: actor '%s' not found"), *Label));

        UMaterialInterface* Mat = Cast<UMaterialInterface>(
            StaticLoadObject(UMaterialInterface::StaticClass(), nullptr, *MatPath));
        if (!Mat)
            return JsonHelper::Error(Id, FString::Printf(TEXT("assign_material: material '%s' not found"), *MatPath));

        UMeshComponent* Mesh = Actor->FindComponentByClass<UMeshComponent>();
        if (!Mesh)
            return JsonHelper::Error(Id, FString::Printf(TEXT("assign_material: actor '%s' has no mesh component"), *Label));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "AssignMat", "Assign Material"));
        Actor->Modify();
        Mesh->Modify();
        Mesh->SetMaterial(Slot, Mat);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("list_material_params"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("list_material_params: missing args"));

        FString Path = Args->GetStringField(TEXT("path"));
        UMaterialInterface* Mat = Cast<UMaterialInterface>(
            StaticLoadObject(UMaterialInterface::StaticClass(), nullptr, *Path));
        if (!Mat)
            return JsonHelper::Error(Id, FString::Printf(TEXT("list_material_params: '%s' not found"), *Path));

        TArray<FMaterialParameterInfo> ScalarInfos, VectorInfos, TextureInfos;
        TArray<FGuid> Guids;
        Mat->GetAllScalarParameterInfo(ScalarInfos, Guids);
        Mat->GetAllVectorParameterInfo(VectorInfos, Guids);
        Mat->GetAllTextureParameterInfo(TextureInfos, Guids);

        FString Result;
        for (const auto& Info : ScalarInfos)
            Result += FString::Printf(TEXT("%s|scalar\n"), *Info.Name.ToString());
        for (const auto& Info : VectorInfos)
            Result += FString::Printf(TEXT("%s|vector\n"), *Info.Name.ToString());
        for (const auto& Info : TextureInfos)
            Result += FString::Printf(TEXT("%s|texture\n"), *Info.Name.ToString());

        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("no_params") : Result.TrimEnd());
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("MaterialCommands: unknown cmd '%s'"), *Cmd));
}
