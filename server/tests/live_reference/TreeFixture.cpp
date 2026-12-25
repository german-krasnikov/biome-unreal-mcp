#if WITH_EDITOR
#include "Editor.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Components/StaticMeshComponent.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

// Native actor IDs on disk provide an independent oracle for MCP pagination.
static FAutoConsoleCommand CreateTree(
    TEXT("TreeFixture.Create"), TEXT("Create a wide actor hierarchy in the disposable test world"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        UWorld* World = GEditor->GetEditorWorldContext().World();
        auto Spawn = [World](const FString& Label, AActor* Parent)
        {
            auto* Actor = World->SpawnActor<AStaticMeshActor>();
            Actor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
            Actor->SetActorLabel(Label);
            if (Parent) check(Actor->AttachToActor(Parent, FAttachmentTransformRules::KeepWorldTransform));
            return Actor;
        };
        AActor* Root = Spawn(TEXT("TreeFixtureRoot"), nullptr);
        TArray<FString> Rows{Root->GetActorInstanceGuid().ToString(EGuidFormats::DigitsWithHyphensLower)};
        for (int32 I = 0; I < 11; ++I)
        {
            const FString Label = I == 10 ? TEXT("TreeFixtureRename") : TEXT("Twin");
            AActor* Child = Spawn(Label, Root);
            Rows.Add(Child->GetActorInstanceGuid().ToString(EGuidFormats::DigitsWithHyphensLower));
        }
        check(FFileHelper::SaveStringArrayToFile(Rows, *(FPaths::ProjectSavedDir() / TEXT("tree-fixture-ids.txt"))));
    }));

static FAutoConsoleCommand CreateLegacyRows(
    TEXT("TreeFixture.CreateLegacyRows"), TEXT("Create more than fifty world root actors"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        UWorld* World = GEditor->GetEditorWorldContext().World();
        for (int32 I = 0; I < 55; ++I)
        {
            AActor* Actor = World->SpawnActor<AActor>();
            check(Actor);
            Actor->SetActorLabel(FString::Printf(TEXT("LegacyFixture%d"), I));
        }
    }));
#endif
