// Copyright biome-unreal-mcp
#include "BiomeMCPModule.h"
#include "BiomeMCPSettings.h"
#include "BiomeMCPToolbar.h"
#include "ConnectionHandler.h"
#include "ProtocolConstants.h"
#include "Misc/CoreDelegates.h"
#include "Containers/Ticker.h"
#include "ISettingsModule.h"

DEFINE_LOG_CATEGORY(LogBiomeMCP);
IMPLEMENT_MODULE(FBiomeMCPModule, BiomeMCP)

FBiomeMCPModule& FBiomeMCPModule::Get()
{
    return FModuleManager::GetModuleChecked<FBiomeMCPModule>("BiomeMCP");
}

void FBiomeMCPModule::StartupModule()
{
    const UBiomeMCPSettings* Settings = UBiomeMCPSettings::Get();
    int32 Port = Settings ? Settings->Port : BiomeMCP::DefaultPort;

    UE_LOG(LogBiomeMCP, Log, TEXT("[BiomeMCP] StartupModule — port %d"), Port);

    // Explicit settings registration for Project Settings panel
    if (ISettingsModule* SettingsModule = FModuleManager::GetModulePtr<ISettingsModule>("Settings"))
    {
        SettingsModule->RegisterSettings(
            "Project", "Plugins", "BiomeMCP",
            FText::FromString(TEXT("Biome MCP")),
            FText::FromString(TEXT("Configure the Biome MCP bridge for AI-assisted editing.")),
            UBiomeMCPSettings::Get()
        );
    }

    ConnectionHandler = MakeUnique<FConnectionHandler>();
    ConnectionHandler->Start(Port);

    TickHandle = FTSTicker::GetCoreTicker().AddTicker(
        FTickerDelegate::CreateRaw(this, &FBiomeMCPModule::Tick), 0.0f);

    FBiomeMCPToolbar::Register();
}

void FBiomeMCPModule::ShutdownModule()
{
    UE_LOG(LogBiomeMCP, Log, TEXT("[BiomeMCP] ShutdownModule"));

    if (ISettingsModule* SettingsModule = FModuleManager::GetModulePtr<ISettingsModule>("Settings"))
    {
        SettingsModule->UnregisterSettings("Project", "Plugins", "BiomeMCP");
    }

    FBiomeMCPToolbar::Unregister();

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
        extern bool GBiomeMCPConnected;
        GBiomeMCPConnected = ConnectionHandler->IsClientConnected();
    }
    return true;
}
