#if WITH_EDITOR
#include "ReferenceFixture.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Editor.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Misc/PackageName.h"
#include "ObjectTools.h"
#include "PackageTools.h"
#include "UObject/SavePackage.h"

static const TCHAR* FixturePackage = TEXT("/Game/ReferenceFixtureTarget");
static const TCHAR* FixturePath = TEXT("/Game/ReferenceFixtureTarget.ReferenceFixtureTarget");
static TWeakObjectPtr<AReferenceFixture> FixtureActor;

static FAutoConsoleCommand CreateFixture(
    TEXT("ReferenceFixture.Create"), TEXT("Create an unloaded target and its referring actor"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        UPackage* Package = CreatePackage(FixturePackage);
        UMaterial* Material = NewObject<UMaterial>(Package, TEXT("ReferenceFixtureTarget"), RF_Public | RF_Standalone);
        FAssetRegistryModule::AssetCreated(Material);
        const FString File = FPackageName::LongPackageNameToFilename(FixturePackage, FPackageName::GetAssetPackageExtension());
        FSavePackageArgs SaveArgs;
        SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
        check(UPackage::SavePackage(Package, Material, *File, SaveArgs));
        Package->SetDirtyFlag(false);
        UPackageTools::UnloadPackages({Package});
        // Publish the just-written fixture before testing an unloaded registry lookup.
        IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(
            TEXT("AssetRegistry")).Get();
        Registry.ScanFilesSynchronous({File}, true);
        check(Registry.GetAssetByObjectPath(FSoftObjectPath(FixturePath)).IsValid());

        UWorld* World = GEditor->GetEditorWorldContext().World();
        AReferenceFixture* Actor = World->SpawnActor<AReferenceFixture>();
        FixtureActor = Actor;
        Actor->SetActorLabel(TEXT("Reference Fixture"));
        Actor->Target = TSoftObjectPtr<UMaterial>(FSoftObjectPath(FixturePath));
        Actor->UnresolvedSubobject = FSoftObjectPath(FString(FixturePath) + TEXT(":NotAnExport"));
        check(!Actor->Target.Get());
        UE_LOG(LogTemp, Display, TEXT("REFERENCE_FIXTURE_CREATED loaded=%d path=%s"), Actor->Target.Get() != nullptr, *Actor->Target.ToString());
    }));

static FAutoConsoleCommand DeleteFixture(
    TEXT("ReferenceFixture.Delete"), TEXT("Delete the asset without editing the referencing actor"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        UObject* Material = FSoftObjectPath(FixturePath).TryLoad();
        check(Material);
        FixtureActor->UnresolvedSubobject.Reset();
        check(ObjectTools::ForceDeleteObjects({Material}, false) == 1);
        const FString File = FPackageName::LongPackageNameToFilename(FixturePackage, FPackageName::GetAssetPackageExtension());
        check(!IFileManager::Get().FileExists(*File));
        UE_LOG(LogTemp, Display, TEXT("REFERENCE_FIXTURE_DELETED"));
    }));

static FAutoConsoleCommand ProbeDeletedOuter(
    TEXT("ReferenceFixture.ProbeDeletedOuter"), TEXT("Add a soft subobject path into the deleted asset"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FixtureActor->UnresolvedSubobject = FSoftObjectPath(FString(FixturePath) + TEXT(":NotAnExport"));
    }));
#endif
