// Copyright biome-ue-mcp
#include "Commands/FileCommands.h"
#include "JsonHelper.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"

FString FFileCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    FString ProjectDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("read_file"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("read_file: missing args"));

        FString RelPath = Args->GetStringField(TEXT("path"));
        int32 MaxLines = 500;
        if (Args->HasField(TEXT("max_lines")))
            MaxLines = static_cast<int32>(Args->GetNumberField(TEXT("max_lines")));

        FString FullPath = FPaths::Combine(ProjectDir, RelPath);
        FPaths::NormalizeFilename(FullPath);

        if (!FullPath.StartsWith(ProjectDir))
            return JsonHelper::Error(Id, TEXT("read_file: path escapes project dir"));

        FString Content;
        if (!FFileHelper::LoadFileToString(Content, *FullPath))
            return JsonHelper::Error(Id, FString::Printf(TEXT("read_file: cannot read '%s'"), *RelPath));

        if (MaxLines > 0)
        {
            TArray<FString> Lines;
            Content.ParseIntoArrayLines(Lines);
            if (Lines.Num() > MaxLines)
            {
                Lines.SetNum(MaxLines);
                Content = FString::Join(Lines, TEXT("\n"));
                Content += FString::Printf(TEXT("\n... truncated (%d lines total)"), Lines.Num());
            }
        }

        Content = Content.Replace(TEXT("\""), TEXT("\\\""), ESearchCase::CaseSensitive);
        Content = Content.Replace(TEXT("\n"), TEXT("\\n"), ESearchCase::CaseSensitive);
        Content = Content.Replace(TEXT("\r"), TEXT(""), ESearchCase::CaseSensitive);
        return JsonHelper::Ok(Id, Content);
    }

    if (Cmd == TEXT("write_file"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("write_file: missing args"));

        FString RelPath = Args->GetStringField(TEXT("path"));
        FString Content = Args->GetStringField(TEXT("content"));

        FString FullPath = FPaths::Combine(ProjectDir, RelPath);
        FPaths::NormalizeFilename(FullPath);

        if (!FullPath.StartsWith(ProjectDir))
            return JsonHelper::Error(Id, TEXT("write_file: path escapes project dir"));

        bool bCreateDirs = !Args->HasField(TEXT("create_dirs")) || Args->GetBoolField(TEXT("create_dirs"));
        if (bCreateDirs)
        {
            FString Dir = FPaths::GetPath(FullPath);
            IFileManager::Get().MakeDirectory(*Dir, true);
        }

        if (!FFileHelper::SaveStringToFile(Content, *FullPath))
            return JsonHelper::Error(Id, FString::Printf(TEXT("write_file: failed to write '%s'"), *RelPath));

        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("list_dir"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("list_dir: missing args"));

        FString RelPath = Args->GetStringField(TEXT("path"));
        FString Pattern = TEXT("*");
        bool bRecursive = false;

        if (Args->HasField(TEXT("pattern")))
            Pattern = Args->GetStringField(TEXT("pattern"));
        if (Args->HasField(TEXT("recursive")))
            bRecursive = Args->GetBoolField(TEXT("recursive"));

        FString FullPath = FPaths::Combine(ProjectDir, RelPath);
        FPaths::NormalizeFilename(FullPath);

        TArray<FString> Files;
        if (bRecursive)
            IFileManager::Get().FindFilesRecursive(Files, *FullPath, *Pattern, true, true);
        else
            IFileManager::Get().FindFiles(Files, *FPaths::Combine(FullPath, Pattern), true, true);

        FString Result;
        for (const FString& F : Files)
        {
            if (!Result.IsEmpty()) Result += TEXT("\\n");
            Result += F;
        }
        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("(empty)") : Result);
    }

    if (Cmd == TEXT("search_files"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("search_files: missing args"));

        FString Pattern = Args->GetStringField(TEXT("pattern"));
        FString RelPath = Args->HasField(TEXT("path")) ? Args->GetStringField(TEXT("path")) : TEXT(".");
        bool bContentSearch = Args->HasField(TEXT("content_search")) && Args->GetBoolField(TEXT("content_search"));
        int32 MaxResults = 50;
        if (Args->HasField(TEXT("max_results")))
            MaxResults = static_cast<int32>(Args->GetNumberField(TEXT("max_results")));

        FString FullPath = FPaths::Combine(ProjectDir, RelPath);

        TArray<FString> AllFiles;
        if (bContentSearch)
            IFileManager::Get().FindFilesRecursive(AllFiles, *FullPath, TEXT("*"), true, false);
        else
            IFileManager::Get().FindFilesRecursive(AllFiles, *FullPath, *Pattern, true, false);

        FString Result;
        int32 Count = 0;
        for (const FString& F : AllFiles)
        {
            if (Count >= MaxResults) break;

            if (bContentSearch)
            {
                FString Content;
                if (FFileHelper::LoadFileToString(Content, *F) && Content.Contains(Pattern))
                {
                    if (!Result.IsEmpty()) Result += TEXT("\\n");
                    Result += F.RightChop(ProjectDir.Len());
                    ++Count;
                }
            }
            else
            {
                if (!Result.IsEmpty()) Result += TEXT("\\n");
                Result += F.RightChop(ProjectDir.Len());
                ++Count;
            }
        }
        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("(no matches)") : Result);
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("FileCommands: unknown cmd '%s'"), *Cmd));
}
