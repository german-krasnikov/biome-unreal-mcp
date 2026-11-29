// Copyright biome-ue-mcp
#include "ViewportCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "EditorViewportClient.h"
#include "LevelEditorViewport.h"
#include "Modules/ModuleManager.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Misc/Base64.h"
#include "RenderingThread.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Engine.h"

FString FViewportCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    if (Cmd == TEXT("screenshot"))
    {
        FEditorViewportClient* VC = GCurrentLevelEditingViewportClient;
        if (!VC || !VC->Viewport)
            return JsonHelper::Error(Id, TEXT("No active editor viewport"));

        // Flush render commands so GPU work is complete before ReadPixels
        VC->Viewport->Draw(false);
        FlushRenderingCommands();

        TArray<FColor> Pixels;
        FIntRect Rect(0, 0, VC->Viewport->GetSizeXY().X, VC->Viewport->GetSizeXY().Y);
        if (!VC->Viewport->ReadPixels(Pixels, FReadSurfaceDataFlags(), Rect))
            return JsonHelper::Error(Id, TEXT("ReadPixels failed"));

        // Encode to PNG
        IImageWrapperModule& IWM =
            FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
        TSharedPtr<IImageWrapper> IW = IWM.CreateImageWrapper(EImageFormat::PNG);

        const int32 W = Rect.Width();
        const int32 H = Rect.Height();
        IW->SetRaw(Pixels.GetData(), Pixels.Num() * sizeof(FColor), W, H,
                   ERGBFormat::BGRA, 8);

        TArray64<uint8> PngData = IW->GetCompressed();
        FString B64 = FBase64::Encode(PngData.GetData(),
                                      static_cast<uint32>(PngData.Num()));
        TSharedPtr<FJsonObject> Result = MakeShareable(new FJsonObject());
        Result->SetStringField(TEXT("id"), Id);
        Result->SetBoolField(TEXT("ok"), true);
        Result->SetStringField(TEXT("data"), B64);
        return JsonHelper::Stringify(Result);
    }

    if (Cmd == TEXT("get_camera"))
    {
        FEditorViewportClient* VC = GCurrentLevelEditingViewportClient;
        if (!VC)
            return JsonHelper::Error(Id, TEXT("No active editor viewport"));

        FVector Loc = VC->GetViewLocation();
        FRotator Rot = VC->GetViewRotation();
        float FOV = VC->ViewFOV;

        FString Out = FString::Printf(
            TEXT("loc:%.2f,%.2f,%.2f rot:%.2f,%.2f,%.2f fov:%.1f"),
            Loc.X, Loc.Y, Loc.Z,
            Rot.Pitch, Rot.Yaw, Rot.Roll,
            FOV);
        return JsonHelper::Ok(Id, Out);
    }

    if (Cmd == TEXT("set_camera"))
    {
        FEditorViewportClient* VC = GCurrentLevelEditingViewportClient;
        if (!VC)
            return JsonHelper::Error(Id, TEXT("No active editor viewport"));

        TSharedPtr<FJsonObject> Root = JsonHelper::Parse(Json);
        if (!Root.IsValid())
            return JsonHelper::Error(Id, TEXT("set_camera: invalid JSON"));

        TSharedPtr<FJsonObject> Args = Root->GetObjectField(TEXT("args"));
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_camera: missing args"));

        FString LocationStr = Args->GetStringField(TEXT("location"));
        FString RotationStr = Args->GetStringField(TEXT("rotation"));

        if (!LocationStr.IsEmpty())
        {
            TArray<FString> Parts;
            LocationStr.ParseIntoArray(Parts, TEXT(","));
            if (Parts.Num() == 3)
            {
                FVector Loc(FCString::Atof(*Parts[0]),
                            FCString::Atof(*Parts[1]),
                            FCString::Atof(*Parts[2]));
                VC->SetViewLocation(Loc);
            }
        }

        if (!RotationStr.IsEmpty())
        {
            TArray<FString> Parts;
            RotationStr.ParseIntoArray(Parts, TEXT(","));
            if (Parts.Num() == 3)
            {
                FRotator Rot(FCString::Atof(*Parts[0]),
                             FCString::Atof(*Parts[1]),
                             FCString::Atof(*Parts[2]));
                VC->SetViewRotation(Rot);
            }
        }

        VC->Invalidate();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("screenshot_game"))
    {
        if (!GEditor || !GEditor->PlayWorld)
            return JsonHelper::Error(Id, TEXT("screenshot_game: PIE not running"));

        // Find PIE viewport
        for (const FWorldContext& Context : GEngine->GetWorldContexts())
        {
            if (Context.WorldType == EWorldType::PIE && Context.GameViewport)
            {
                FViewport* Viewport = Context.GameViewport->GetGameViewport();
                if (!Viewport)
                    return JsonHelper::Error(Id, TEXT("screenshot_game: no PIE viewport"));

                FlushRenderingCommands();

                TArray<FColor> Pixels;
                FIntRect Rect(0, 0, Viewport->GetSizeXY().X, Viewport->GetSizeXY().Y);
                if (!Viewport->ReadPixels(Pixels, FReadSurfaceDataFlags(), Rect))
                    return JsonHelper::Error(Id, TEXT("screenshot_game: ReadPixels failed"));

                IImageWrapperModule& IWM =
                    FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
                TSharedPtr<IImageWrapper> IW = IWM.CreateImageWrapper(EImageFormat::PNG);

                const int32 W = Rect.Width();
                const int32 H = Rect.Height();
                IW->SetRaw(Pixels.GetData(), Pixels.Num() * sizeof(FColor), W, H,
                           ERGBFormat::BGRA, 8);

                TArray64<uint8> PngData = IW->GetCompressed();
                FString B64 = FBase64::Encode(PngData.GetData(),
                                              static_cast<uint32>(PngData.Num()));
                TSharedPtr<FJsonObject> Result = MakeShareable(new FJsonObject());
                Result->SetStringField(TEXT("id"), Id);
                Result->SetBoolField(TEXT("ok"), true);
                Result->SetStringField(TEXT("data"), B64);
                return JsonHelper::Stringify(Result);
            }
        }

        return JsonHelper::Error(Id, TEXT("screenshot_game: no PIE world context found"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("ViewportCommands: unknown cmd %s"), *Cmd));
}
