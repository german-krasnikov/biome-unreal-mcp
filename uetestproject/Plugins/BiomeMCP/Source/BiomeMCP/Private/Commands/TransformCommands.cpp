// Copyright biome-ue-mcp
#include "Commands/TransformCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "Engine/World.h"
#include "ScopedTransaction.h"

static TSharedPtr<FJsonObject> GetArgs(const FString& Json)
{
    TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
    if (!Root.IsValid()) return nullptr;
    return Root->GetObjectField(TEXT("args"));
}

static FVector ParseVec3FromArray(const TArray<TSharedPtr<FJsonValue>>& Arr)
{
    if (Arr.Num() < 3) return FVector::ZeroVector;
    return FVector(Arr[0]->AsNumber(), Arr[1]->AsNumber(), Arr[2]->AsNumber());
}

FString FTransformCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    if (!World)
        return JsonHelper::Error(Id, TEXT("No editor world available"));

    TSharedPtr<FJsonObject> Args = GetArgs(Json);

    if (Cmd == TEXT("get_transform"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_transform: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_transform: actor '%s' not found"), *Label));

        FTransform T  = Actor->GetActorTransform();
        FVector Loc   = T.GetLocation();
        FRotator Rot  = T.GetRotation().Rotator();
        FVector Scale = T.GetScale3D();

        FString Info = FString::Printf(
            TEXT("X:%.3f Y:%.3f Z:%.3f Pitch:%.3f Yaw:%.3f Roll:%.3f SX:%.3f SY:%.3f SZ:%.3f"),
            Loc.X, Loc.Y, Loc.Z,
            Rot.Pitch, Rot.Yaw, Rot.Roll,
            Scale.X, Scale.Y, Scale.Z);
        return JsonHelper::Ok(Id, Info);
    }

    if (Cmd == TEXT("set_transform"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_transform: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_transform: actor '%s' not found"), *Label));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetTransform", "Set Transform"));
        Actor->Modify();

        const TArray<TSharedPtr<FJsonValue>>* LocArr;
        if (Args->TryGetArrayField(TEXT("location"), LocArr) && LocArr->Num() == 3)
            Actor->SetActorLocation(ParseVec3FromArray(*LocArr));

        const TArray<TSharedPtr<FJsonValue>>* RotArr;
        if (Args->TryGetArrayField(TEXT("rotation"), RotArr) && RotArr->Num() == 3)
        {
            FRotator Rot((*RotArr)[0]->AsNumber(), (*RotArr)[1]->AsNumber(), (*RotArr)[2]->AsNumber());
            Actor->SetActorRotation(Rot);
        }

        const TArray<TSharedPtr<FJsonValue>>* ScaleArr;
        if (Args->TryGetArrayField(TEXT("scale"), ScaleArr) && ScaleArr->Num() == 3)
            Actor->SetActorScale3D(ParseVec3FromArray(*ScaleArr));

        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("set_position"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_position: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_position: actor '%s' not found"), *Label));

        float X = static_cast<float>(Args->GetNumberField(TEXT("x")));
        float Y = static_cast<float>(Args->GetNumberField(TEXT("y")));
        float Z = static_cast<float>(Args->GetNumberField(TEXT("z")));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetPosition", "Set Position"));
        Actor->Modify();
        Actor->SetActorLocation(FVector(X, Y, Z));
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("set_rotation"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_rotation: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_rotation: actor '%s' not found"), *Label));

        float Pitch = static_cast<float>(Args->GetNumberField(TEXT("pitch")));
        float Yaw   = static_cast<float>(Args->GetNumberField(TEXT("yaw")));
        float Roll  = static_cast<float>(Args->GetNumberField(TEXT("roll")));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetRotation", "Set Rotation"));
        Actor->Modify();
        Actor->SetActorRotation(FRotator(Pitch, Yaw, Roll));
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("set_scale"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_scale: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_scale: actor '%s' not found"), *Label));

        float X = static_cast<float>(Args->GetNumberField(TEXT("x")));
        float Y = static_cast<float>(Args->GetNumberField(TEXT("y")));
        float Z = static_cast<float>(Args->GetNumberField(TEXT("z")));

        FScopedTransaction Tx(NSLOCTEXT("BiomeMCP", "SetScale", "Set Scale"));
        Actor->Modify();
        Actor->SetActorScale3D(FVector(X, Y, Z));
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("TransformCommands: unknown cmd '%s'"), *Cmd));
}
