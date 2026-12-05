#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#include "Dom/JsonObject.h"
#include "Editor.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "NiagaraActor.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/SavePackage.h"

namespace
{
const TCHAR* Template =
    TEXT("/Niagara/DefaultAssets/Templates/Systems/FountainLightweight.FountainLightweight");
const TCHAR* PackageName = TEXT("/Game/BiomeNiagaraFixtureSystem");
const TCHAR* AssetName = TEXT("BiomeNiagaraFixtureSystem");
const TCHAR* FloatName = TEXT("User.BiomeFloat");
const TCHAR* IntName = TEXT("User.BiomeInt");
const TCHAR* BoolName = TEXT("User.BiomeBool");
const TCHAR* VectorName = TEXT("User.BiomeVec3");
const TCHAR* ColorName = TEXT("User.BiomeRGBA");
TWeakObjectPtr<UNiagaraComponent> Subject;
TWeakObjectPtr<UNiagaraComponent> NoAsset;
TWeakObjectPtr<UNiagaraComponent> Secondary;
TWeakObjectPtr<UNiagaraComponent> EmptyPrimary;

template<typename T>
void Declare(UNiagaraSystem& System, const TCHAR* Name, const T& Value)
{
    FNiagaraVariable Variable(FNiagaraTypeDefinition::Get<T>(), FName(Name));
    Variable.SetValue(Value);
    check(System.GetExposedParameters().AddParameter(Variable));
}

UNiagaraComponent* Spawn(UWorld& World, const TCHAR* Label)
{
    ANiagaraActor* Actor = World.SpawnActor<ANiagaraActor>();
    check(Actor);
    Actor->SetActorLabel(Label);
    UNiagaraComponent* Component = Actor->GetNiagaraComponent();
    check(Component);
    Component->SetAutoActivate(false);
    return Component;
}

FAutoConsoleCommand Create(
    TEXT("BiomeNiagaraFixture.Create"), TEXT("Create the isolated Niagara test actors"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        check(!Subject.IsValid());
        UNiagaraSystem* Source = LoadObject<UNiagaraSystem>(nullptr, Template);
        check(Source && !Source->GetEmitterHandles().IsEmpty());
        UPackage* Package = CreatePackage(PackageName);
        UNiagaraSystem* System = DuplicateObject<UNiagaraSystem>(Source, Package, FName(AssetName));
        check(System);
        System->SetFlags(RF_Public | RF_Standalone);

        Declare(*System, FloatName, 1.25f);
        Declare(*System, IntName, int32(7));
        FNiagaraBool DefaultBool;
        DefaultBool.SetValue(false);
        Declare(*System, BoolName, DefaultBool);
        Declare(*System, VectorName, FVector3f(1, 2, 3));
        Declare(*System, ColorName, FLinearColor(0.125f, 0.25f, 0.5f, 1.0f));
        FAssetRegistryModule::AssetCreated(System);
        const FString File = FPackageName::LongPackageNameToFilename(
            PackageName, FPackageName::GetAssetPackageExtension());
        FSavePackageArgs SaveArgs;
        SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
        check(UPackage::SavePackage(Package, System, *File, SaveArgs));

        UWorld* World = GEditor->GetEditorWorldContext().World();
        check(World);
        Subject = Spawn(*World, TEXT("Biome Niagara Fixture"));
        Subject->SetAsset(System);
        NoAsset = Spawn(*World, TEXT("Biome Niagara No Asset"));
        check(!NoAsset->GetAsset());
        EmptyPrimary = Spawn(*World, TEXT("Biome Niagara Multiple"));
        AActor* Multiple = EmptyPrimary->GetOwner();
        UNiagaraComponent* Selected = NewObject<UNiagaraComponent>(Multiple, TEXT("FixtureSelected"));
        Multiple->AddInstanceComponent(Selected);
        Selected->SetupAttachment(EmptyPrimary.Get());
        Selected->SetAutoActivate(false);
        Selected->SetAsset(System);
        Selected->RegisterComponent();
        Secondary = Selected;
    }));

TArray<TSharedPtr<FJsonValue>> Numbers(std::initializer_list<double> Values)
{
    TArray<TSharedPtr<FJsonValue>> Array;
    for (double Value : Values)
    {
        Array.Add(MakeShared<FJsonValueNumber>(Value));
    }
    return Array;
}

TArray<TSharedPtr<FJsonValue>> ParameterSignatures(UNiagaraComponent& Component)
{
    TArray<FNiagaraVariable> Overrides;
    Component.GetOverrideParameters().GetParameters(Overrides);
    TArray<FString> Types;
    for (const FNiagaraVariable& Parameter : Overrides)
    {
        Types.Add(Parameter.GetName().ToString() + TEXT(":") + Parameter.GetType().GetName());
    }
    Types.Sort();
    TArray<TSharedPtr<FJsonValue>> Signatures;
    for (const FString& Type : Types)
    {
        Signatures.Add(MakeShared<FJsonValueString>(Type));
    }
    return Signatures;
}

FAutoConsoleCommand Snapshot(
    TEXT("BiomeNiagaraFixture.Snapshot"), TEXT("Read native component values into the test receipt"),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        UNiagaraComponent* Component = Subject.Get();
        check(Component && Component->GetAsset() && NoAsset.IsValid());
        TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
        Result->SetStringField(TEXT("asset"), Component->GetAsset()->GetPathName());
        Result->SetStringField(TEXT("actor_id"), Component->GetOwner()->GetActorInstanceGuid().ToString(
            EGuidFormats::DigitsWithHyphensLower));
        Result->SetNumberField(TEXT("emitters"), Component->GetAsset()->GetEmitterHandles().Num());
        Result->SetBoolField(TEXT("active"), Component->IsActive());
        Result->SetBoolField(TEXT("no_asset"), NoAsset->GetAsset() == nullptr);

        bool Valid = false;
        Result->SetNumberField(TEXT("float"), Component->GetVariableFloat(FName(FloatName), Valid));
        check(Valid);
        Result->SetNumberField(TEXT("int"), Component->GetVariableInt(FName(IntName), Valid));
        check(Valid);
        Result->SetBoolField(TEXT("bool"), Component->GetVariableBool(FName(BoolName), Valid));
        check(Valid);
        const FVector Vector = Component->GetVariableVec3(FName(VectorName), Valid);
        check(Valid);
        Result->SetArrayField(TEXT("vec3"), Numbers({Vector.X, Vector.Y, Vector.Z}));
        const FLinearColor Color = Component->GetVariableColor(FName(ColorName), Valid);
        check(Valid);
        Result->SetArrayField(TEXT("rgba"), Numbers({Color.R, Color.G, Color.B, Color.A}));

        Result->SetArrayField(TEXT("override_signatures"), ParameterSignatures(*Component));
        Result->SetArrayField(TEXT("no_asset_overrides"), ParameterSignatures(*NoAsset.Get()));
        Result->SetBoolField(TEXT("no_asset_active"), NoAsset->IsActive());
        Result->SetStringField(TEXT("multi_id"), Secondary->GetOwner()->GetActorInstanceGuid().ToString(
            EGuidFormats::DigitsWithHyphensLower));
        Result->SetStringField(TEXT("multi_component"), Secondary->GetName());
        Result->SetStringField(TEXT("multi_empty_component"), EmptyPrimary->GetName());
        Result->SetBoolField(TEXT("multi_active"), Secondary->IsActive());
        Result->SetBoolField(TEXT("multi_empty_active"), EmptyPrimary->IsActive());
        Result->SetNumberField(TEXT("multi_int"), Secondary->GetVariableInt(FName(IntName), Valid));
        check(Valid);
        FString Json;
        const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Json);
        check(FJsonSerializer::Serialize(Result, Writer));
        check(FFileHelper::SaveStringToFile(Json, *FPaths::Combine(
            FPaths::ProjectSavedDir(), TEXT("niagara-snapshot.json"))));
    }));
}
#endif
