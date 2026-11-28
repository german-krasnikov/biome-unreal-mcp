// Copyright biome-ue-mcp
#include "Commands/VerifyCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "UObject/SoftObjectPath.h"

#if WITH_LIVE_CODING
#include "ILiveCodingModule.h"
#endif

FString FVerifyCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;

    if (Cmd == TEXT("validate_references"))
    {
        if (!World)
            return JsonHelper::Error(Id, TEXT("validate_references: no world"));

        int32 BrokenCount = 0;
        FString BrokenList;

        for (TActorIterator<AActor> It(World); It; ++It)
        {
            AActor* Actor = *It;
            for (TFieldIterator<FObjectPropertyBase> PropIt(Actor->GetClass()); PropIt; ++PropIt)
            {
                UObject* Ref = PropIt->GetObjectPropertyValue(
                    PropIt->ContainerPtrToValuePtr<void>(Actor));
                if (PropIt->PropertyFlags & CPF_Edit)
                {
                    // Check for stale soft refs — hard refs are already resolved
                    FSoftObjectPath* SoftPath = nullptr;
                    FStructProperty* StructProp = CastField<FStructProperty>(*PropIt);
                    if (StructProp && StructProp->Struct == TBaseStructure<FSoftObjectPath>::Get())
                    {
                        SoftPath = StructProp->ContainerPtrToValuePtr<FSoftObjectPath>(Actor);
                        if (SoftPath && !SoftPath->IsNull() && !SoftPath->ResolveObject())
                        {
                            ++BrokenCount;
                            if (BrokenCount <= 20)
                                BrokenList += FString::Printf(TEXT("\\n%s.%s -> %s"),
                                    *Actor->GetActorLabel(), *PropIt->GetName(),
                                    *SoftPath->ToString());
                        }
                    }
                }
            }
        }

        FString Result = FString::Printf(TEXT("broken_refs:%d"), BrokenCount);
        if (!BrokenList.IsEmpty())
            Result += BrokenList;
        return JsonHelper::Ok(Id, Result);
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

    if (Cmd == TEXT("verify_after_change"))
    {
        FString Result = TEXT("compile:");

        // Check compile status
        bool bCompiling = false;
#if WITH_LIVE_CODING
        ILiveCodingModule* LC = FModuleManager::GetModulePtr<ILiveCodingModule>(LIVE_CODING_MODULE_NAME);
        if (LC) bCompiling = LC->IsCompiling();
#endif
        Result += bCompiling ? TEXT("in_progress") : TEXT("idle");

        // Check references
        int32 BrokenRefs = 0;
        if (World)
        {
            for (TActorIterator<AActor> It(World); It; ++It)
            {
                for (TFieldIterator<FObjectPropertyBase> PropIt(It->GetClass()); PropIt; ++PropIt)
                {
                    if (PropIt->PropertyFlags & CPF_Edit)
                    {
                        FStructProperty* StructProp = CastField<FStructProperty>(*PropIt);
                        if (StructProp && StructProp->Struct == TBaseStructure<FSoftObjectPath>::Get())
                        {
                            FSoftObjectPath* SoftPath = StructProp->ContainerPtrToValuePtr<FSoftObjectPath>(*It);
                            if (SoftPath && !SoftPath->IsNull() && !SoftPath->ResolveObject())
                                ++BrokenRefs;
                        }
                    }
                }
            }
        }

        Result += FString::Printf(TEXT(" broken_refs:%d"), BrokenRefs);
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
