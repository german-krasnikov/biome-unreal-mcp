#pragma once
#include "GameFramework/Actor.h"
#include "Materials/Material.h"
#include "ReferenceFixture.generated.h"

UCLASS()
class AReferenceFixture : public AActor
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere)
    TSoftObjectPtr<UMaterial> Target;
    UPROPERTY(EditAnywhere)
    FSoftObjectPath UnresolvedSubobject;
};
