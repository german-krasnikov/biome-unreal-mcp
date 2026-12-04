// Copyright biome-unreal-mcp
#include "BiomeMCPToolbar.h"
#include "BiomeMCPModule.h"
#include "ConnectionHandler.h"
#include "Generated/BiomeMCPSettingsSchema.g.h"
#include "ISettingsModule.h"
#include "ToolMenus.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
    FDelegateHandle StartupHandle;

    const FConnectionHandler* Listener()
    {
        auto* Module = FModuleManager::GetModulePtr<FBiomeMCPModule>("BiomeMCP");
        return Module ? Module->GetConnectionHandler() : nullptr;
    }

    const BiomeMCPSettings::FStatus& Status()
    {
        const auto* Handler = Listener();
        if (!Handler || !Handler->IsRunning()) return BiomeMCPSettings::Down;
        return Handler->IsClientConnected() ? BiomeMCPSettings::Up : BiomeMCPSettings::Listen;
    }

    FText Label()
    {
        const auto* Handler = Listener();
        if (Handler && Handler->IsRunning())
            return FText::FromString(FString::Printf(TEXT("Biome MCP: %s :%d"), Status().Label, Handler->GetActivePort()));
        return FText::FromString(FString::Printf(TEXT("Biome MCP: %s"), Status().Label));
    }

    FText Tooltip() { return FText::FromString(Status().Description); }

    void OpenSettings()
    {
        if (auto* Settings = FModuleManager::GetModulePtr<ISettingsModule>("Settings"))
            Settings->ShowViewer("Project", "Plugins", "BiomeMCP");
    }

    void RegisterMenus()
    {
        FToolMenuOwnerScoped Owner("BiomeMCP");
        auto* Menus = UToolMenus::Get();
        auto& Tools = Menus->ExtendMenu("LevelEditor.MainMenu.Tools")->FindOrAddSection("BiomeMCP");
        Tools.AddMenuEntry("BiomeMCPStatus", TAttribute<FText>::CreateStatic(&Label),
            TAttribute<FText>::CreateStatic(&Tooltip), FSlateIcon(), FUIAction(FExecuteAction::CreateStatic(&OpenSettings)));

        auto& Bar = Menus->ExtendMenu("LevelEditor.StatusBar.ToolBar")->FindOrAddSection("BiomeMCP");
        Bar.AddDynamicEntry("BiomeMCPIndicator", FNewToolMenuSectionDelegate::CreateLambda([](FToolMenuSection& Section)
        {
            Section.AddEntry(FToolMenuEntry::InitWidget("BiomeMCPStatus",
                SNew(SButton).ButtonStyle(FAppStyle::Get(), "SimpleButton")
                .ToolTipText_Static(&Tooltip)
                .OnClicked_Lambda([] { OpenSettings(); return FReply::Handled(); })
                [
                    SNew(STextBlock).Text_Static(&Label)
                    .ColorAndOpacity_Lambda([] { return FSlateColor(Status().Color); })
                ], FText::FromString(TEXT("Biome MCP"))));
        }));
    }
}

void FBiomeMCPToolbar::Register()
{
    StartupHandle = UToolMenus::RegisterStartupCallback(FSimpleMulticastDelegate::FDelegate::CreateStatic(&RegisterMenus));
}

void FBiomeMCPToolbar::Unregister()
{
    UToolMenus::UnRegisterStartupCallback(StartupHandle);
    UToolMenus::UnregisterOwner("BiomeMCP");
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "SocketSubsystem.h"
#include "Sockets.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FBiomeMCPStatusControlsTest, "BiomeMCP.Editor.StatusControls",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FBiomeMCPStatusControlsTest::RunTest(const FString& Parameters)
{
    auto* Menus = UToolMenus::Get();
    for (const FName Name : {FName("LevelEditor.StatusBar.ToolBar"), FName("LevelEditor.MainMenu.Tools")})
    {
        auto* Menu = Menus->GenerateMenu(Name, FToolMenuContext());
        if (!TestNotNull(*Name.ToString(), Menu)) return false;
        const auto* Section = Menu->FindSection("BiomeMCP");
        if (!TestNotNull(*Name.ToString(), Section)) return false;
        if (!TestNotNull(*Name.ToString(), Section->FindEntry("BiomeMCPStatus"))) return false;
    }
    const auto* Handler = Listener();
    if (!TestTrue(TEXT("Listener is running"), Handler && Handler->IsRunning())) return false;

    auto* Tools = Menus->GenerateMenu("LevelEditor.MainMenu.Tools", FToolMenuContext());
    const auto& MenuLabel = Tools->FindSection("BiomeMCP")->FindEntry("BiomeMCPStatus")->Label;
    auto WaitForLabel = [&](const BiomeMCPSettings::FStatus& Expected)
    {
        const FString Text = FString::Printf(TEXT("Biome MCP: %s :%d"), Expected.Label, Handler->GetActivePort());
        const double Deadline = FPlatformTime::Seconds() + 2.0;
        while (MenuLabel.Get().ToString() != Text && FPlatformTime::Seconds() < Deadline)
            FPlatformProcess::Sleep(0.01f);
        return TestEqual(TEXT("Live menu label"), MenuLabel.Get().ToString(), Text);
    };

    // A user can run this test with another MCP client already attached.
    const bool HadClient = Handler->IsClientConnected();
    if (!HadClient && !WaitForLabel(BiomeMCPSettings::Listen)) return false;
    auto* Sockets = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
    auto Client = Sockets->CreateUniqueSocket(NAME_Stream, TEXT("BiomeMCP.StatusTest"), FNetworkProtocolTypes::IPv4);
    auto Address = Sockets->CreateInternetAddr();
    Address->SetLoopbackAddress();
    Address->SetPort(Handler->GetActivePort());
    if (!TestTrue(TEXT("Connect to editor"), Client && Client->Connect(*Address))) return false;
    if (!WaitForLabel(BiomeMCPSettings::Up)) return false;
    Client->Close();
    return HadClient || WaitForLabel(BiomeMCPSettings::Listen);
}
#endif
