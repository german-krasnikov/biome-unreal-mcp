// Copyright biome-ue-mcp
#include "Commands/AnimationCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimInstance.h"
#include "Animation/Skeleton.h"
#include "Components/SkeletalMeshComponent.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/ARFilter.h"

FString FAnimationCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("list_anims"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("list_anims: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("list_anims: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("list_anims: actor '%s' not found"), *Label));

        USkeletalMeshComponent* Skel = Actor->FindComponentByClass<USkeletalMeshComponent>();
        if (!Skel || !Skel->GetSkinnedAsset())
            return JsonHelper::Error(Id, FString::Printf(TEXT("list_anims: actor '%s' has no SkeletalMeshComponent"), *Label));

        USkeleton* Skeleton = Skel->GetSkinnedAsset()->GetSkeleton();
        if (!Skeleton)
            return JsonHelper::Error(Id, TEXT("list_anims: skeleton not found"));

        IAssetRegistry& AR = FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry").Get();
        FARFilter Filter;
        Filter.ClassPaths.Add(UAnimSequence::StaticClass()->GetClassPathName());
        Filter.bRecursiveClasses = true;
        Filter.bRecursivePaths   = true;
        Filter.PackagePaths.Add(TEXT("/Game"));

        TArray<FAssetData> Assets;
        AR.GetAssets(Filter, Assets);

        FString Result;
        for (const FAssetData& Data : Assets)
        {
            UAnimSequence* Anim = Cast<UAnimSequence>(Data.GetAsset());
            if (Anim && Anim->GetSkeleton() == Skeleton)
                Result += Data.PackageName.ToString() + TEXT("\n");
        }

        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("no_anims_found") : Result.TrimEnd());
    }

    if (Cmd == TEXT("play_anim"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("play_anim: missing args"));

        FString Label    = Args->GetStringField(TEXT("label"));
        FString AnimPath = Args->GetStringField(TEXT("anim_path"));
        bool    bLoop    = false;
        float   Speed    = 1.0f;
        Args->TryGetBoolField(TEXT("loop"), bLoop);
        Args->TryGetNumberField(TEXT("speed"), Speed);

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("play_anim: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("play_anim: actor '%s' not found"), *Label));

        USkeletalMeshComponent* Skel = Actor->FindComponentByClass<USkeletalMeshComponent>();
        if (!Skel)
            return JsonHelper::Error(Id, FString::Printf(TEXT("play_anim: actor '%s' has no SkeletalMeshComponent"), *Label));

        UAnimSequence* Anim = Cast<UAnimSequence>(
            StaticLoadObject(UAnimSequence::StaticClass(), nullptr, *AnimPath));
        if (!Anim)
            return JsonHelper::Error(Id, FString::Printf(TEXT("play_anim: anim '%s' not found"), *AnimPath));

        Skel->PlayAnimation(Anim, bLoop);
        Skel->GlobalAnimRateScale = Speed;
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("stop_anim"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("stop_anim: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("stop_anim: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("stop_anim: actor '%s' not found"), *Label));

        USkeletalMeshComponent* Skel = Actor->FindComponentByClass<USkeletalMeshComponent>();
        if (!Skel)
            return JsonHelper::Error(Id, FString::Printf(TEXT("stop_anim: actor '%s' has no SkeletalMeshComponent"), *Label));

        Skel->Stop();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("get_anim"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_anim: missing args"));

        FString AnimPath = Args->GetStringField(TEXT("anim_path"));
        UAnimSequence* Anim = Cast<UAnimSequence>(
            StaticLoadObject(UAnimSequence::StaticClass(), nullptr, *AnimPath));
        if (!Anim)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_anim: '%s' not found"), *AnimPath));

        FString Info = FString::Printf(
            TEXT("Duration:%.3f FrameRate:%.1f NumFrames:%d Skeleton:%s"),
            Anim->GetPlayLength(),
            Anim->GetSamplingFrameRate().AsDecimal(),
            Anim->GetNumberOfSampledKeys(),
            Anim->GetSkeleton() ? *Anim->GetSkeleton()->GetName() : TEXT("none"));
        return JsonHelper::Ok(Id, Info);
    }

    if (Cmd == TEXT("set_anim_property"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_anim_property: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        FString Prop  = Args->GetStringField(TEXT("prop"));
        FString Value = Args->GetStringField(TEXT("value"));

        UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
        if (!World)
            return JsonHelper::Error(Id, TEXT("set_anim_property: no world"));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_anim_property: actor '%s' not found"), *Label));

        USkeletalMeshComponent* Skel = Actor->FindComponentByClass<USkeletalMeshComponent>();
        if (!Skel || !Skel->GetAnimInstance())
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_anim_property: actor '%s' has no anim instance"), *Label));

        UAnimInstance* AnimInst = Skel->GetAnimInstance();
        FProperty* Property = FindFProperty<FProperty>(AnimInst->GetClass(), *Prop);
        if (!Property)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_anim_property: property '%s' not found"), *Prop));

        Property->ImportText_Direct(*Value, Property->ContainerPtrToValuePtr<void>(AnimInst), AnimInst, PPF_None);
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("AnimationCommands: unknown cmd '%s'"), *Cmd));
}
