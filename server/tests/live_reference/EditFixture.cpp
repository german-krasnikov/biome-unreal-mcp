#if WITH_EDITOR
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/Blueprint.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/SCS_Node.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

// The test reads the scene through this file, not through the plugin it checks.
static FString Triple(double X, double Y, double Z)
{
    return FString::Printf(TEXT("[%.4f,%.4f,%.4f]"), X, Y, Z);
}

static FAutoConsoleCommand DumpEdits(
    TEXT("EditFixture.Dump"), TEXT("Write every actor whose label starts with Edit to a file"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        TArray<FString> Rows;
        for (TActorIterator<AActor> It(GEditor->GetEditorWorldContext().World()); It; ++It)
        {
            if (!It->GetActorLabel().StartsWith(TEXT("Edit"))) continue;
            const FRotator Rotation = It->GetActorRotation();
            const FVector Location = It->GetActorLocation(), Scale = It->GetActorScale3D();
            TArray<UActorComponent*> Components;
            It->GetComponents(Components);
            TArray<FString> Parts;
            for (const UActorComponent* Component : Components)
            {
                const auto* Scene = Cast<USceneComponent>(Component);
                const USceneComponent* Parent = Scene ? Scene->GetAttachParent() : nullptr;
                const FVector At = Scene ? Scene->GetComponentLocation() : FVector::ZeroVector;
                Parts.Add(FString::Printf(TEXT("{\"name\":\"%s\",\"class\":\"%s\",\"parent\":\"%s\",\"location\":%s}"),
                    *Component->GetName(), *Component->GetClass()->GetName(),
                    Parent ? *(Parent->GetOwner()->GetActorLabel() + TEXT(".") + Parent->GetName()) : TEXT(""),
                    *Triple(At.X, At.Y, At.Z)));
            }
            const AActor* Parent = It->GetAttachParentActor();
            Rows.Add(FString::Printf(
                TEXT("{\"label\":\"%s\",\"class\":\"%s\",\"parent\":\"%s\",\"location\":%s,\"rotation\":%s,\"scale\":%s,\"components\":[%s]}"),
                *It->GetActorLabel(), *It->GetClass()->GetName(), Parent ? *Parent->GetActorLabel() : TEXT(""),
                *Triple(Location.X, Location.Y, Location.Z), *Triple(Rotation.Pitch, Rotation.Yaw, Rotation.Roll),
                *Triple(Scale.X, Scale.Y, Scale.Z), *FString::Join(Parts, TEXT(","))));
        }
        check(FFileHelper::SaveStringArrayToFile(Rows, *(FPaths::ProjectSavedDir() / TEXT("edit-fixture.jsonl"))));
    }));

static FAutoConsoleCommand LockLevel(
    TEXT("EditFixture.Lock"), TEXT("Lock or unlock the level, so that Unreal refuses to copy an actor"),
    FConsoleCommandDelegate::CreateLambda([]() { GEditor->GetEditorWorldContext().World()->GetCurrentLevel()->bLocked ^= 1; }));

static FAutoConsoleCommand CreateEdits(
    TEXT("EditFixture.Create"), TEXT("Create a rotated, scaled actor with an extra component, an attached actor and a Blueprint"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        UWorld* World = GEditor->GetEditorWorldContext().World();
        auto Spawn = [World](const TCHAR* Label, const FTransform& Transform)
        {
            auto* Actor = World->SpawnActor<AStaticMeshActor>();
            Actor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
            Actor->SetActorTransform(Transform);
            Actor->SetActorLabel(Label);
            return Actor;
        };
        AActor* Source = Spawn(TEXT("Edit_Source"), FTransform(FRotator(0, 45, 0), FVector(100, 0, 0), FVector(2)));
        auto* Lamp = NewObject<UPointLightComponent>(Source, TEXT("Lamp"), RF_Transactional);
        Lamp->SetupAttachment(Source->GetRootComponent());
        Source->AddInstanceComponent(Lamp);
        Lamp->RegisterComponent();
        AActor* Parent = Spawn(TEXT("Edit_Parent"), FTransform(FRotator(0, 90, 0), FVector(0, 500, 0), FVector(3)));
        AActor* Child = Spawn(TEXT("Edit_Child"), FTransform(FRotator(0, 30, 0), FVector(50, 600, 20), FVector(1.5)));
        check(Child->AttachToActor(Parent, FAttachmentTransformRules::KeepWorldTransform));

        UBlueprint* Blueprint = FKismetEditorUtilities::CreateBlueprint(
            AActor::StaticClass(), CreatePackage(TEXT("/Game/EditFixtureBlueprint")), TEXT("EditFixtureBlueprint"),
            BPTYPE_Normal, UBlueprint::StaticClass(), UBlueprintGeneratedClass::StaticClass());
        USimpleConstructionScript* Script = Blueprint->SimpleConstructionScript;
        Script->GetDefaultSceneRootNode()->AddChildNode(Script->CreateNode(UPointLightComponent::StaticClass(), TEXT("Glow")));
        FKismetEditorUtilities::CompileBlueprint(Blueprint);
    }));
#endif
