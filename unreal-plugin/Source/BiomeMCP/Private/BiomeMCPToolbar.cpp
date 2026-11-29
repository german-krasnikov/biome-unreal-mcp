// Copyright biome-unreal-mcp
#include "BiomeMCPToolbar.h"
#include "BiomeMCPModule.h"
#include "BiomeMCPSettings.h"
#include "ConnectionHandler.h"
#include "ToolMenus.h"
#include "Widgets/Notifications/SNotificationList.h"
#include "Framework/Notifications/NotificationManager.h"
#include "ISettingsModule.h"

static bool GBiomeMCPConnected = false;

void FBiomeMCPToolbar::Register()
{
    UToolMenus::RegisterStartupCallback(FSimpleMulticastDelegate::FDelegate::CreateLambda([]()
    {
        UToolMenu* Menu = UToolMenus::Get()->ExtendMenu(
            "LevelEditor.StatusBar.ToolBar");

        FToolMenuSection& Section = Menu->FindOrAddSection("BiomeMCP");
        Section.AddMenuEntry("BiomeMCPSettings",
            FText::FromString(TEXT("Biome MCP")),
            TAttribute<FText>::Create(&FBiomeMCPToolbar::GetStatusTooltip),
            FSlateIcon(FAppStyle::GetAppStyleSetName(), "LevelEditor.Tabs.StatsViewer"),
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
        GBiomeMCPConnected ? TEXT("BiomeMCP: Connected") : TEXT("BiomeMCP: Not connected")));
    Info.ExpireDuration = 3.0f;
    FSlateNotificationManager::Get().AddNotification(Info);
}

FSlateColor FBiomeMCPToolbar::GetStatusColor()
{
    return GBiomeMCPConnected ? FSlateColor(FLinearColor::Green) : FSlateColor(FLinearColor::Red);
}

FText FBiomeMCPToolbar::GetStatusTooltip()
{
    return FText::FromString(
        GBiomeMCPConnected ? TEXT("BiomeMCP: Connected") : TEXT("BiomeMCP: Not connected"));
}
