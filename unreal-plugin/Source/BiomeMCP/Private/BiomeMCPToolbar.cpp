// Copyright biome-unreal-mcp
#include "BiomeMCPToolbar.h"
#include "BiomeMCPModule.h"
#include "BiomeMCPSettings.h"
#include "ConnectionHandler.h"
#include "ToolMenus.h"
#include "Widgets/Notifications/SNotificationList.h"
#include "Framework/Notifications/NotificationManager.h"
#include "ISettingsModule.h"

bool GBiomeMCPConnected = false;

void FBiomeMCPToolbar::Register()
{
    UToolMenus::RegisterStartupCallback(FSimpleMulticastDelegate::FDelegate::CreateLambda([]()
    {
        UToolMenu* Menu = UToolMenus::Get()->ExtendMenu(
            "LevelEditor.LevelEditorToolBar.User");

        FToolMenuSection& Section = Menu->FindOrAddSection("BiomeMCP");

        Section.AddMenuEntry("BiomeMCPStatus",
            TAttribute<FText>::Create(&FBiomeMCPToolbar::GetStatusLabel),
            TAttribute<FText>::Create(&FBiomeMCPToolbar::GetStatusTooltip),
            FSlateIcon(FAppStyle::GetAppStyleSetName(), "LevelEditor.Tabs.Outliner"),
            FUIAction(FExecuteAction::CreateStatic(&FBiomeMCPToolbar::OpenSettings))
        );
    }));
}

void FBiomeMCPToolbar::Unregister()
{
    UToolMenus::UnRegisterStartupCallback("BiomeMCP");
}

void FBiomeMCPToolbar::OpenSettings()
{
    if (ISettingsModule* SettingsModule = FModuleManager::GetModulePtr<ISettingsModule>("Settings"))
    {
        SettingsModule->ShowViewer("Project", "Plugins", "BiomeMCP");
    }
}

void FBiomeMCPToolbar::PingServer()
{
    FNotificationInfo Info(FText::FromString(
        GBiomeMCPConnected ? TEXT("Biome: Connected") : TEXT("Biome: Not connected")));
    Info.ExpireDuration = 3.0f;
    FSlateNotificationManager::Get().AddNotification(Info);
}

FSlateColor FBiomeMCPToolbar::GetStatusColor()
{
    return GBiomeMCPConnected ? FSlateColor(FLinearColor::Green) : FSlateColor(FLinearColor::Red);
}

FText FBiomeMCPToolbar::GetStatusLabel()
{
    return FText::FromString(GBiomeMCPConnected ? TEXT("MCP: On") : TEXT("MCP: Off"));
}

FText FBiomeMCPToolbar::GetStatusTooltip()
{
    return FText::FromString(
        GBiomeMCPConnected
            ? TEXT("Biome MCP: Connected — click to open settings")
            : TEXT("Biome MCP: Waiting for connection — click to open settings"));
}
