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
    UPROPERTY(config, EditAnywhere, Category = "Connection",
        meta = (ClampMin = 1024, ClampMax = 65535))
    int32 Port = 9800;

    UPROPERTY(config, EditAnywhere, Category = "Connection")
    EBiomeMCPSecurityLevel SecurityLevel = EBiomeMCPSecurityLevel::Standard;

    UPROPERTY(config, EditAnywhere, Category = "Connection")
    bool bAutoConnect = true;

    UPROPERTY(config, EditAnywhere, Category = "Tools")
    bool bMutationMode = false;

    UPROPERTY(config, EditAnywhere, Category = "Tools",
        meta = (DisplayName = "Enabled Categories"))
    TMap<FName, bool> EnabledCategories;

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
