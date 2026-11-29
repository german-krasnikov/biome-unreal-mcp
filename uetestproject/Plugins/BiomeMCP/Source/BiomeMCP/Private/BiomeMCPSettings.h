// Copyright biome-unreal-mcp
#pragma once
#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "BiomeMCPSettings.generated.h"

UENUM(BlueprintType)
enum class EBiomeMCPSecurityLevel : uint8
{
    Standard    UMETA(DisplayName = "Standard"),
    AllowAll    UMETA(DisplayName = "Allow All"),
    Strict      UMETA(DisplayName = "Strict"),
};

UCLASS(config = BiomeMCP, defaultconfig, meta = (DisplayName = "Biome MCP"))
class UBiomeMCPSettings : public UDeveloperSettings
{
    GENERATED_BODY()

public:
    // ── Connection ───────────────────────────────────────────
    UPROPERTY(config, EditAnywhere, Category = "Connection",
        meta = (ClampMin = 1024, ClampMax = 65535))
    int32 Port = 9800;

    UPROPERTY(config, EditAnywhere, Category = "Connection")
    EBiomeMCPSecurityLevel SecurityLevel = EBiomeMCPSecurityLevel::Standard;

    UPROPERTY(config, EditAnywhere, Category = "Connection")
    bool bAutoConnect = true;

    // ── Tools ────────────────────────────────────────────────
    UPROPERTY(config, EditAnywhere, Category = "Tools")
    bool bMutationMode = false;

    // ── Tool Categories ──────────────────────────────────────
    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Scene"))
    bool bEnableScene = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Actors"))
    bool bEnableActors = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Transform"))
    bool bEnableTransform = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Components"))
    bool bEnableComponents = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Materials"))
    bool bEnableMaterials = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Animation"))
    bool bEnableAnimation = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "VFX"))
    bool bEnableVFX = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Timeline"))
    bool bEnableTimeline = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Blueprint"))
    bool bEnableBlueprint = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Viewport"))
    bool bEnableViewport = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Console"))
    bool bEnableConsole = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Play"))
    bool bEnablePlay = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Assets"))
    bool bEnableAssets = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "System"))
    bool bEnableSystem = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Delegates"))
    bool bEnableDelegates = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Editor"))
    bool bEnableEditor = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Files"))
    bool bEnableFiles = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Settings"))
    bool bEnableSettings = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Verify"))
    bool bEnableVerify = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Testing"))
    bool bEnableTesting = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Batch"))
    bool bEnableBatch = true;

    UPROPERTY(config, EditAnywhere, Category = "Tool Categories", meta = (DisplayName = "Meta"))
    bool bEnableMeta = true;

    // ── Presets ──────────────────────────────────────────────
    UFUNCTION(CallInEditor, Category = "Presets", meta = (DisplayName = "Apply: Minimal"))
    void ApplyMinimalPreset();

    UFUNCTION(CallInEditor, Category = "Presets", meta = (DisplayName = "Apply: Full"))
    void ApplyFullPreset();

    UFUNCTION(CallInEditor, Category = "Presets", meta = (DisplayName = "Apply: No Visuals"))
    void ApplyNoVisualsPreset();

    // ── Helpers ──────────────────────────────────────────────
    bool IsCategoryEnabled(const FString& Category) const;
    static UBiomeMCPSettings* Get();

    virtual FName GetContainerName() const override { return TEXT("Project"); }
    virtual FName GetCategoryName() const override { return TEXT("Plugins"); }
    virtual FName GetSectionName() const override { return TEXT("BiomeMCP"); }

#if WITH_EDITOR
    virtual FText GetSectionText() const override
    {
        return FText::FromString(TEXT("Biome MCP"));
    }
    virtual FText GetSectionDescription() const override
    {
        return FText::FromString(TEXT("Configure the Biome MCP bridge for AI-assisted editing."));
    }
#endif
};
