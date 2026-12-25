// Copyright biome-ue-mcp
#pragma once

#include "CoreMinimal.h"
#include "Modules/ModuleInterface.h"
#include "Modules/ModuleManager.h"

DECLARE_LOG_CATEGORY_EXTERN(LogBiomeMCP, Log, All);

class FConnectionHandler;

class BIOMEMCP_API FBiomeMCPModule : public IModuleInterface
{
public:
    static FBiomeMCPModule& Get();

    const FConnectionHandler* GetConnectionHandler() const { return ConnectionHandler.Get(); }

    virtual void StartupModule()  override;
    virtual void ShutdownModule() override;

    // FTSTicker callback — drain GameThreadQueue every frame
    bool Tick(float DeltaTime);

private:
    TUniquePtr<FConnectionHandler> ConnectionHandler;
    FTSTicker::FDelegateHandle     TickHandle;
};
