// Copyright biome-ue-mcp
#include "AssetCommands.h"
#include "JsonHelper.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/ARFilter.h"
#include "AssetToolsModule.h"
#include "AssetImportTask.h"
#include "Factories/Factory.h"
#include "Misc/Paths.h"
#include "Misc/PackageName.h"
#include "ObjectTools.h"

FString FAssetCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    if (Cmd == TEXT("list_assets"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        FString Path = TEXT("/Game/");
        FString ClassFilter;
        bool bRecursive = true;

        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid())
            {
                if (Args->HasField(TEXT("path")))
                    Path = Args->GetStringField(TEXT("path"));
                if (Args->HasField(TEXT("class_filter")))
                    ClassFilter = Args->GetStringField(TEXT("class_filter"));
                if (Args->HasField(TEXT("recursive")))
                    bRecursive = Args->GetBoolField(TEXT("recursive"));
            }
        }

        IAssetRegistry& AR = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(
            TEXT("AssetRegistry")).Get();

        FARFilter Filter;
        Filter.PackagePaths.Add(*Path);
        Filter.bRecursivePaths = bRecursive;
        if (!ClassFilter.IsEmpty())
        {
            Filter.ClassPaths.Add(FTopLevelAssetPath(TEXT("/Script/Engine"), *ClassFilter));
        }

        TArray<FAssetData> Assets;
        AR.GetAssets(Filter, Assets);

        FString Out;
        for (const FAssetData& A : Assets)
        {
            if (!Out.IsEmpty()) Out += TEXT("\n");
            Out += FString::Printf(TEXT("%s|%s|%s"),
                *A.AssetName.ToString(),
                *A.AssetClassPath.GetAssetName().ToString(),
                *A.PackagePath.ToString());
        }
        return JsonHelper::Ok(Id, Out.IsEmpty() ? TEXT("(empty)") : *Out);
    }

    if (Cmd == TEXT("import_asset"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        FString SourcePath;
        FString DestPath;

        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid())
            {
                SourcePath = Args->GetStringField(TEXT("source_path"));
                DestPath = Args->GetStringField(TEXT("dest_path"));
            }
        }

        if (SourcePath.IsEmpty() || DestPath.IsEmpty())
            return JsonHelper::Error(Id, TEXT("import_asset: missing source_path or dest_path"));

        IAssetTools& AT = FModuleManager::LoadModuleChecked<FAssetToolsModule>(
            TEXT("AssetTools")).Get();

        UAssetImportTask* Task = NewObject<UAssetImportTask>();
        Task->Filename = SourcePath;
        Task->DestinationPath = DestPath;
        Task->bAutomated = true;
        Task->bSave = true;

        AT.ImportAssetTasks({Task});

        bool bOk = Task->ImportedObjectPaths.Num() > 0;
        if (bOk)
            return JsonHelper::Ok(Id, FString::Printf(TEXT("ok imported:%s"),
                *Task->ImportedObjectPaths[0]));
        return JsonHelper::Error(Id, TEXT("import_asset: import failed"));
    }

    if (Cmd == TEXT("get_asset_info"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        FString AssetPath;

        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
            if (Args.IsValid())
                AssetPath = Args->GetStringField(TEXT("path"));
        }

        if (AssetPath.IsEmpty())
            return JsonHelper::Error(Id, TEXT("get_asset_info: missing 'path'"));

        IAssetRegistry& AR = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(
            TEXT("AssetRegistry")).Get();

        FAssetData Data = AR.GetAssetByObjectPath(FSoftObjectPath(AssetPath));
        if (!Data.IsValid())
            return JsonHelper::Error(Id, FString::Printf(
                TEXT("get_asset_info: asset not found: %s"), *AssetPath));

        FString Out = FString::Printf(
            TEXT("Class:%s Package:%s Name:%s"),
            *Data.AssetClassPath.GetAssetName().ToString(),
            *Data.PackageName.ToString(),
            *Data.AssetName.ToString());
        return JsonHelper::Ok(Id, Out);
    }

    if (Cmd == TEXT("create_asset"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        FString AssetPath, AssetClass;
        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> CArgs = Root->GetObjectField(TEXT("args"));
            if (CArgs.IsValid())
            {
                AssetPath = CArgs->GetStringField(TEXT("path"));
                AssetClass = CArgs->GetStringField(TEXT("asset_class"));
            }
        }
        if (AssetPath.IsEmpty() || AssetClass.IsEmpty())
            return JsonHelper::Error(Id, TEXT("create_asset: missing path or asset_class"));

        FString PackagePath = FPackageName::GetLongPackagePath(AssetPath);
        FString AssetName = FPackageName::GetShortName(AssetPath);

        IAssetTools& AT = FModuleManager::LoadModuleChecked<FAssetToolsModule>(
            TEXT("AssetTools")).Get();

        // Find the appropriate factory
        UFactory* Factory = nullptr;
        for (TObjectIterator<UClass> It; It; ++It)
        {
            if (It->IsChildOf(UFactory::StaticClass()) && !It->HasAnyClassFlags(CLASS_Abstract))
            {
                UFactory* TestFactory = Cast<UFactory>(It->GetDefaultObject());
                if (TestFactory && TestFactory->SupportedClass &&
                    TestFactory->SupportedClass->GetName() == AssetClass)
                {
                    Factory = TestFactory;
                    break;
                }
            }
        }

        UObject* NewAsset = AT.CreateAsset(AssetName, PackagePath, nullptr, Factory);
        if (!NewAsset)
            return JsonHelper::Error(Id, FString::Printf(TEXT("create_asset: failed to create '%s'"), *AssetPath));

        return JsonHelper::Ok(Id, FString::Printf(TEXT("created:%s"), *NewAsset->GetPathName()));
    }

    if (Cmd == TEXT("delete_asset"))
    {
        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        FString AssetPath;
        bool bForce = false;
        if (Root.IsValid())
        {
            TSharedPtr<FJsonObject> DArgs = Root->GetObjectField(TEXT("args"));
            if (DArgs.IsValid())
            {
                AssetPath = DArgs->GetStringField(TEXT("path"));
                bForce = DArgs->HasField(TEXT("force")) && DArgs->GetBoolField(TEXT("force"));
            }
        }
        if (AssetPath.IsEmpty())
            return JsonHelper::Error(Id, TEXT("delete_asset: missing path"));

        IAssetRegistry& AR = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(
            TEXT("AssetRegistry")).Get();
        FAssetData Data = AR.GetAssetByObjectPath(FSoftObjectPath(AssetPath));
        if (!Data.IsValid())
            return JsonHelper::Error(Id, FString::Printf(TEXT("delete_asset: '%s' not found"), *AssetPath));

        TArray<FAssetData> AssetsToDelete = { Data };
        int32 Deleted = ObjectTools::DeleteAssets(AssetsToDelete, !bForce);
        return Deleted > 0
            ? JsonHelper::Ok(Id, TEXT("deleted:1"))
            : JsonHelper::Error(Id, TEXT("delete_asset: could not delete (may have references)"));
    }

    if (Cmd == TEXT("rescan_assets"))
    {
        IAssetRegistry& AR = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(
            TEXT("AssetRegistry")).Get();
        AR.SearchAllAssets(true);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    return JsonHelper::Error(Id,
        FString::Printf(TEXT("AssetCommands: unknown cmd %s"), *Cmd));
}
