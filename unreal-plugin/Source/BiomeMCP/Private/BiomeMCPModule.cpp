// Copyright biome-ue-mcp
#include "BiomeMCPModule.h"
#include "ConnectionHandler.h"
#include "ProtocolConstants.h"
#include "Misc/CoreDelegates.h"
#include "Containers/Ticker.h"

DEFINE_LOG_CATEGORY(LogBiomeMCP);
IMPLEMENT_MODULE(FBiomeMCPModule, BiomeMCP)

FBiomeMCPModule& FBiomeMCPModule::Get()
{
    return FModuleManager::GetModuleChecked<FBiomeMCPModule>("BiomeMCP");
}

void FBiomeMCPModule::StartupModule()
{
    UE_LOG(LogBiomeMCP, Log, TEXT("[BiomeMCP] StartupModule — port %d"), BiomeMCP::DefaultPort);

    ConnectionHandler = MakeUnique<FConnectionHandler>();
    ConnectionHandler->Start(BiomeMCP::DefaultPort);

    TickHandle = FTSTicker::GetCoreTicker().AddTicker(
        FTickerDelegate::CreateRaw(this, &FBiomeMCPModule::Tick), 0.0f);
}

void FBiomeMCPModule::ShutdownModule()
{
    UE_LOG(LogBiomeMCP, Log, TEXT("[BiomeMCP] ShutdownModule"));

    FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);

    if (ConnectionHandler)
    {
        ConnectionHandler->Stop();
        ConnectionHandler.Reset();
    }
}

bool FBiomeMCPModule::Tick(float DeltaTime)
{
    if (ConnectionHandler)
    {
        ConnectionHandler->DrainGameThreadQueue();
    }
    return true;  // keep ticking
}
