// Copyright biome-ue-mcp
#include "Commands/TransformCommands.h"
#include "Commands/ActorCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "ScopedTransaction.h"

/** Older scripts send the three numbers as separate fields. All three are required. */
static bool GetAxes(const FJsonObject& Args, const TCHAR* X, const TCHAR* Y, const TCHAR* Z, FVector& Out)
{
    return Args.TryGetNumberField(X, Out.X) && Args.TryGetNumberField(Y, Out.Y) && Args.TryGetNumberField(Z, Out.Z)
        && !Out.ContainsNaN();
}

static FRotator ToRotator(const FVector& PitchYawRoll)
{
    return FRotator(PitchYawRoll.X, PitchYawRoll.Y, PitchYawRoll.Z);
}

/** Edits the given parts of an actor's world transform in one undo step. */
static FString EditTransform(UWorld* World, const FString& Cmd, const FString& Id, const FString& Label, const FText& Title,
    TFunctionRef<void(AActor&)> Edit)
{
    AActor* Actor = FindActorByLabel(World, Label);
    if (!Actor)
        return JsonHelper::Error(Id, FString::Printf(TEXT("%s: actor '%s' not found"), *Cmd, *Label));
    if (!Actor->GetRootComponent())
        return JsonHelper::Error(Id, FString::Printf(TEXT("%s: actor '%s' has no root component to move"), *Cmd, *Label));

    FScopedTransaction Tx(Title);
    Actor->Modify();
    Edit(*Actor);
    return JsonHelper::Ok(Id, TEXT("ok"));
}

FString FTransformCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    if (!World)
        return JsonHelper::Error(Id, TEXT("No editor world available"));

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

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

        FVector Location, Rotation, Scale;
        const EVectorArg HasLocation = JsonHelper::GetVector(*Args, TEXT("location"), Location);
        const EVectorArg HasRotation = JsonHelper::GetVector(*Args, TEXT("rotation"), Rotation);
        const EVectorArg HasScale = JsonHelper::GetVector(*Args, TEXT("scale"), Scale);
        if (HasLocation == EVectorArg::Invalid)
            return JsonHelper::Error(Id, TEXT("set_transform: location must be X,Y,Z, for example 100,0,50"));
        if (HasRotation == EVectorArg::Invalid)
            return JsonHelper::Error(Id, TEXT("set_transform: rotation must be Pitch,Yaw,Roll, for example 0,90,0"));
        if (HasScale == EVectorArg::Invalid)
            return JsonHelper::Error(Id, TEXT("set_transform: scale must be X,Y,Z, for example 2,2,2"));
        if (HasLocation == EVectorArg::Missing && HasRotation == EVectorArg::Missing && HasScale == EVectorArg::Missing)
            return JsonHelper::Error(Id, TEXT("set_transform: give at least one of location, rotation and scale"));

        return EditTransform(World, Cmd, Id, Args->GetStringField(TEXT("label")),
            NSLOCTEXT("BiomeMCP", "SetTransform", "Set Transform"), [&](AActor& Actor)
            {
                if (HasLocation == EVectorArg::Valid) Actor.SetActorLocation(Location);
                if (HasRotation == EVectorArg::Valid) Actor.SetActorRotation(ToRotator(Rotation));
                if (HasScale == EVectorArg::Valid) Actor.SetActorScale3D(Scale);
            });
    }

    if (Cmd == TEXT("set_position"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_position: missing args"));

        FVector Location;
        if (JsonHelper::GetVector(*Args, TEXT("location"), Location) != EVectorArg::Valid
            && !GetAxes(*Args, TEXT("x"), TEXT("y"), TEXT("z"), Location))
            return JsonHelper::Error(Id, TEXT("set_position: location must be X,Y,Z, for example 100,0,50"));

        return EditTransform(World, Cmd, Id, Args->GetStringField(TEXT("label")),
            NSLOCTEXT("BiomeMCP", "SetPosition", "Set Position"),
            [&](AActor& Actor) { Actor.SetActorLocation(Location); });
    }

    if (Cmd == TEXT("set_rotation"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_rotation: missing args"));

        FVector Rotation;
        if (JsonHelper::GetVector(*Args, TEXT("rotation"), Rotation) != EVectorArg::Valid
            && !GetAxes(*Args, TEXT("pitch"), TEXT("yaw"), TEXT("roll"), Rotation))
            return JsonHelper::Error(Id, TEXT("set_rotation: rotation must be Pitch,Yaw,Roll, for example 0,90,0"));

        return EditTransform(World, Cmd, Id, Args->GetStringField(TEXT("label")),
            NSLOCTEXT("BiomeMCP", "SetRotation", "Set Rotation"),
            [&](AActor& Actor) { Actor.SetActorRotation(ToRotator(Rotation)); });
    }

    if (Cmd == TEXT("set_scale"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_scale: missing args"));

        FVector Scale;
        if (JsonHelper::GetVector(*Args, TEXT("scale"), Scale) != EVectorArg::Valid
            && !GetAxes(*Args, TEXT("x"), TEXT("y"), TEXT("z"), Scale))
            return JsonHelper::Error(Id, TEXT("set_scale: scale must be X,Y,Z, for example 2,2,2"));

        return EditTransform(World, Cmd, Id, Args->GetStringField(TEXT("label")),
            NSLOCTEXT("BiomeMCP", "SetScale", "Set Scale"),
            [&](AActor& Actor) { Actor.SetActorScale3D(Scale); });
    }

    if (Cmd == TEXT("get_spatial_context"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_spatial_context: missing args"));

        FString Label = Args->GetStringField(TEXT("label"));
        float Radius = 1000.0f;
        if (Args->HasField(TEXT("radius")))
            Radius = static_cast<float>(Args->GetNumberField(TEXT("radius")));

        AActor* Actor = FindActorByLabel(World, Label);
        if (!Actor)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_spatial_context: actor '%s' not found"), *Label));

        FVector Origin = Actor->GetActorLocation();
        FString Result = FString::Printf(TEXT("origin:%.1f,%.1f,%.1f radius:%.0f\\nNearby:"),
            Origin.X, Origin.Y, Origin.Z, Radius);

        int32 Count = 0;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            if (*It == Actor) continue;
            float Dist = FVector::Dist(Origin, It->GetActorLocation());
            if (Dist <= Radius)
            {
                FVector Loc = It->GetActorLocation();
                Result += FString::Printf(TEXT("\\n  %s dist:%.0f loc:%.0f,%.0f,%.0f"),
                    *It->GetActorLabel(), Dist, Loc.X, Loc.Y, Loc.Z);
                if (++Count >= 50) break;
            }
        }

        if (Count == 0)
            Result += TEXT(" (none)");

        return JsonHelper::Ok(Id, Result);
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("TransformCommands: unknown cmd '%s'"), *Cmd));
}
