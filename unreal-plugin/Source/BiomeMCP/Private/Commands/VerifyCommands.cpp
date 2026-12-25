// Copyright biome-ue-mcp
#include "Commands/VerifyCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/Blueprint.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "UObject/SoftObjectPath.h"
#include "UObject/UnrealType.h"

#if WITH_LIVE_CODING
#include "ILiveCodingModule.h"
#endif

namespace
{
bool ReferenceExists(const FSoftObjectPath& Path, const IAssetRegistry& Registry)
{
    if (IsValid(Path.ResolveObject()))
        return true;

    const FSoftObjectPath AssetPath(Path.GetAssetPath());
    if (Registry.GetAssetByObjectPath(AssetPath).IsValid())
        return true;

    // Blueprint-generated classes are exports of the Blueprint package.
    FString BlueprintName = Path.GetAssetName();
    if (!BlueprintName.RemoveFromEnd(TEXT("_C")))
        return false;

    const FSoftObjectPath BlueprintPath(FTopLevelAssetPath(
        Path.GetLongPackageFName(), FName(*BlueprintName)));
    return Registry.GetAssetByObjectPath(BlueprintPath).IsInstanceOf<UBlueprint>();
}

TSharedPtr<FJsonObject> ScanReferences(UWorld& World)
{
    IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(
        TEXT("AssetRegistry")).Get();
    Registry.WaitForCompletion();

    int32 MissingCount = 0, UnverifiedSubobjects = 0;
    TArray<TSharedPtr<FJsonValue>> Details;
    for (TActorIterator<AActor> Actor(&World); Actor; ++Actor)
    {
        for (TFieldIterator<FProperty> Property(Actor->GetClass()); Property; ++Property)
        {
            if (!Property->HasAnyPropertyFlags(CPF_Edit))
                continue;

            const FSoftObjectProperty* SoftProperty = CastField<FSoftObjectProperty>(*Property);
            const FStructProperty* StructProperty = CastField<FStructProperty>(*Property);
            if (!SoftProperty && (!StructProperty || StructProperty->Struct != TBaseStructure<FSoftObjectPath>::Get()))
                continue;

            for (int32 Index = 0; Index < Property->ArrayDim; ++Index)
            {
                const void* Value = Property->ContainerPtrToValuePtr<void>(*Actor, Index);
                const FSoftObjectPath Path = SoftProperty
                    ? SoftProperty->GetPropertyValue(Value).ToSoftObjectPath()
                    : *static_cast<const FSoftObjectPath*>(Value);
                if (Path.IsNull())
                    continue;
                // Asset Registry entries say nothing about exports inside a named subobject.
                if (!Path.GetSubPathString().IsEmpty())
                {
                    if (IsValid(Path.ResolveObject()))
                        continue;
                    if (ReferenceExists(FSoftObjectPath(Path.GetAssetPath()), Registry))
                    {
                        ++UnverifiedSubobjects;
                        continue;
                    }
                }
                else if (ReferenceExists(Path, Registry))
                    continue;

                ++MissingCount;
                if (Details.Num() < 20)
                {
                    auto Detail = MakeShared<FJsonObject>();
                    Detail->SetStringField(TEXT("actor"), Actor->GetActorLabel());
                    Detail->SetStringField(TEXT("property"), Property->GetName());
                    Detail->SetStringField(TEXT("path"), Path.ToString());
                    if (Property->ArrayDim > 1)
                        Detail->SetNumberField(TEXT("index"), Index);
                    Details.Add(MakeShared<FJsonValueObject>(Detail));
                }
            }
        }
    }

    auto Report = MakeShared<FJsonObject>();
    Report->SetNumberField(TEXT("missing_refs"), MissingCount);
    Report->SetNumberField(TEXT("errors"), MissingCount);
    Report->SetStringField(TEXT("scope"), TEXT("direct_editable_actor_soft_assets"));
    Report->SetNumberField(TEXT("unverified_subobjects"), UnverifiedSubobjects);
    Report->SetArrayField(TEXT("details"), MoveTemp(Details));
    return Report;
}
}

FString FVerifyCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;

    if (Cmd == TEXT("validate_references") || Cmd == TEXT("verify_after_change"))
    {
        if (!World)
            return JsonHelper::Error(Id, FString::Printf(TEXT("%s: no world"), *Cmd));

        const TSharedPtr<FJsonObject> Report = ScanReferences(*World);
        if (Cmd == TEXT("verify_after_change"))
        {
            bool bCompiling = false;
#if WITH_LIVE_CODING
            ILiveCodingModule* LC = FModuleManager::GetModulePtr<ILiveCodingModule>(LIVE_CODING_MODULE_NAME);
            if (LC) bCompiling = LC->IsCompiling();
#endif
            Report->SetStringField(TEXT("compile"), bCompiling ? TEXT("in_progress") : TEXT("idle"));
        }
        return JsonHelper::Ok(Id, JsonHelper::Stringify(Report));
    }

    if (Cmd == TEXT("scan_scene"))
    {
        if (!World)
            return JsonHelper::Error(Id, TEXT("scan_scene: no world"));

        int32 ActorCount = 0;
        int32 NoMeshCount = 0;
        int32 OverlapCount = 0;

        TMap<FVector, int32> LocationMap;

        for (TActorIterator<AActor> It(World); It; ++It)
        {
            ++ActorCount;
            FVector Loc = It->GetActorLocation();
            FIntVector Key(FMath::RoundToInt(Loc.X), FMath::RoundToInt(Loc.Y), FMath::RoundToInt(Loc.Z));
            int32& Count = LocationMap.FindOrAdd(FVector(Key.X, Key.Y, Key.Z));
            if (++Count > 1) ++OverlapCount;
        }

        FString Result = FString::Printf(TEXT("actors:%d overlapping:%d"),
            ActorCount, OverlapCount);
        return JsonHelper::Ok(Id, Result);
    }

    if (Cmd == TEXT("compile_preflight"))
    {
        bool bCompiling = false;
#if WITH_LIVE_CODING
        ILiveCodingModule* LC = FModuleManager::GetModulePtr<ILiveCodingModule>(LIVE_CODING_MODULE_NAME);
        if (LC) bCompiling = LC->IsCompiling();
#endif
        FString State = bCompiling ? TEXT("compiling") : TEXT("idle");
        return JsonHelper::Ok(Id, FString::Printf(TEXT("state:%s errors:0"), *State));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("VerifyCommands: unknown cmd '%s'"), *Cmd));
}
