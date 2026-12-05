#include "Commands/SceneTreeRead.h"
#include "Commands/ActorCommands.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "JsonHelper.h"
#include "Misc/SecureHash.h"

FString EscapeSceneText(const FString& In)
{
    // Escape chars that break compact JSON string values
    FString Out = In;
    Out = Out.Replace(TEXT("\\"), TEXT("\\\\"), ESearchCase::CaseSensitive);
    Out = Out.Replace(TEXT("\""), TEXT("\\\""), ESearchCase::CaseSensitive);
    Out = Out.Replace(TEXT("\n"), TEXT("\\n"),  ESearchCase::CaseSensitive);
    Out = Out.Replace(TEXT("\r"), TEXT(""),     ESearchCase::CaseSensitive);
    Out = Out.Replace(TEXT("\t"), TEXT("\\t"),  ESearchCase::CaseSensitive);
    return Out;
}

namespace
{
using FRows = TArray<TSharedPtr<FJsonValue>>;

FString ActorId(const AActor& Actor)
{
    return Actor.GetActorInstanceGuid().ToString(EGuidFormats::DigitsWithHyphensLower);
}

void SortActors(TArray<AActor*>& Actors)
{
    Actors.Sort([](const AActor& A, const AActor& B) { return A.GetActorInstanceGuid() < B.GetActorInstanceGuid(); });
}

TSharedPtr<FJsonValue> Row(const AActor& Actor, int32 Depth)
{
    auto Out = MakeShared<FJsonObject>();
    Out->SetStringField(TEXT("id"), ActorId(Actor));
    Out->SetStringField(TEXT("name"), Actor.GetActorLabel());
    Out->SetStringField(TEXT("class"), Actor.GetClass()->GetName());
    Out->SetNumberField(TEXT("depth"), Depth);
    return MakeShared<FJsonValueObject>(Out);
}

FString PageRevision(const FString& WorldPath, const FString& RootId, const TArray<AActor*>& Actors)
{
    FSHA1 Hash;
    auto Add = [&Hash](const FString& Value)
    {
        FTCHARToUTF8 Bytes(*Value);
        const uint32 Length = Bytes.Length();
        Hash.Update(reinterpret_cast<const uint8*>(&Length), sizeof(Length));
        Hash.Update(reinterpret_cast<const uint8*>(Bytes.Get()), Length);
    };
    Add(WorldPath);
    Add(RootId);
    for (const AActor* Actor : Actors)
    {
        Add(ActorId(*Actor));
        Add(Actor->GetActorLabel());
    }
    Hash.Final();
    FSHAHash Digest;
    Hash.GetHash(Digest.Hash);
    return Digest.ToString();
}

FString ChildPage(const FString& Id, const FString& WorldPath, const FString& RootId,
                  const TArray<AActor*>& Actors, int32 Limit, const FString& Cursor)
{
    const FString Revision = PageRevision(WorldPath, RootId, Actors);
    int32 Start = 0;
    if (!Cursor.IsEmpty())
    {
        FString Offset, SavedRevision;
        if (!Cursor.Split(TEXT("."), &Offset, &SavedRevision) || !LexTryParseString(Start, *Offset)
            || FString::FromInt(Start) != Offset || Start < 0 || Start >= Actors.Num() || SavedRevision != Revision)
            return JsonHelper::Error(Id, TEXT("stale_cursor: restart this branch without a cursor"));
    }
    const int32 End = Start + FMath::Min(Limit, Actors.Num() - Start);
    FRows Rows;
    for (int32 I = Start; I < End; ++I) Rows.Add(Row(*Actors[I], 0));
    auto Result = MakeShared<FJsonObject>();
    Result->SetArrayField(TEXT("nodes"), Rows);
    Result->SetBoolField(TEXT("truncated"), End < Actors.Num());
    if (End < Actors.Num()) Result->SetStringField(TEXT("next_cursor"), FString::FromInt(End) + TEXT(".") + Revision);
    return JsonHelper::Ok(Id, JsonHelper::Stringify(Result));
}

struct FTreeRead
{
    int32 MaxDepth, Limit;
    FString Format;
    bool IncludeIds;
    int32 Count = 0;
    bool DepthLimited = false, NodeLimited = false, MoreRoots = false;
    FRows Rows, Roots;
    FString Text;

    void Resume(const FString& Root)
    {
        if (Roots.Num() < 32) Roots.Add(MakeShared<FJsonValueString>(Root));
        else MoreRoots = true;
    }

    void Visit(AActor& Actor, int32 Depth)
    {
        ++Count;
        if (Format == TEXT("json")) Rows.Add(Row(Actor, Depth));
        else if (Format == TEXT("text"))
        {
            if (!Text.IsEmpty()) Text += TEXT("\n");
            Text += FString::ChrN(Depth * 2, TEXT(' ')) + Actor.GetActorLabel() + TEXT(" [") + Actor.GetClass()->GetName() + TEXT("]");
            if (IncludeIds) Text += TEXT(" id=") + ActorId(Actor);
        }
        TArray<AActor*> Children;
        Actor.GetAttachedActors(Children);
        if (Children.IsEmpty()) return;
        if (MaxDepth >= 0 && Depth >= MaxDepth)
        {
            DepthLimited = true;
            Resume(ActorId(Actor));
            return;
        }
        SortActors(Children);
        VisitChildren(Children, Depth + 1, ActorId(Actor));
    }

    void VisitChildren(const TArray<AActor*>& Children, int32 Depth, const FString& ParentId)
    {
        for (AActor* Child : Children)
        {
            if (Count >= Limit)
            {
                NodeLimited = true;
                Resume(ParentId);
                break;
            }
            Visit(*Child, Depth);
        }
    }

    TSharedPtr<FJsonObject> Result(const FString& RootId) const
    {
        auto Out = MakeShared<FJsonObject>();
        Out->SetBoolField(TEXT("truncated"), DepthLimited || NodeLimited);
        Out->SetNumberField(TEXT("count"), Count);
        if (Format == TEXT("json")) Out->SetArrayField(TEXT("objects"), Rows);
        else
        {
            Out->SetStringField(TEXT("format"), Format);
            if (Format == TEXT("text")) Out->SetStringField(TEXT("text"), Text);
            else Out->SetStringField(TEXT("root_id"), RootId);
        }
        if (DepthLimited || NodeLimited)
        {
            auto Bounds = MakeShared<FJsonObject>();
            FRows Reasons;
            if (DepthLimited) Reasons.Add(MakeShared<FJsonValueString>(TEXT("depth")));
            if (NodeLimited) Reasons.Add(MakeShared<FJsonValueString>(TEXT("max_nodes")));
            Bounds->SetArrayField(TEXT("reasons"), Reasons);
            Bounds->SetStringField(TEXT("root_id"), RootId);
            Bounds->SetNumberField(TEXT("depth"), MaxDepth);
            Bounds->SetNumberField(TEXT("max_nodes"), Limit);
            Bounds->SetArrayField(TEXT("resume_roots"), Roots);
            Bounds->SetBoolField(TEXT("resume_roots_truncated"), MoreRoots);
            Out->SetObjectField(TEXT("tree_limits"), Bounds);
        }
        return Out;
    }
};
}

FString ReadActorTree(UWorld* World, const TSharedPtr<FJsonObject>& Args, const FString& Id)
{
    FString Format, RootId, Cursor;
    int32 Depth = 3, Limit = -1;
    bool IncludeIds = false, ChildrenOnly = false;
    if (Args.IsValid())
    {
        for (const TCHAR* Key : {TEXT("format"), TEXT("root_id"), TEXT("cursor")})
            if (Args->HasField(Key) && !Args->HasTypedField<EJson::String>(Key))
                return JsonHelper::Error(Id, FString(Key) + TEXT(" must be a string"));
        for (const TCHAR* Key : {TEXT("children_only"), TEXT("include_ids")})
            if (Args->HasField(Key) && !Args->HasTypedField<EJson::Boolean>(Key))
                return JsonHelper::Error(Id, FString(Key) + TEXT(" must be a boolean"));
        for (const TCHAR* Key : {TEXT("max_nodes"), TEXT("depth")})
        {
            double Number;
            if (Args->HasField(Key) && (!Args->HasTypedField<EJson::Number>(Key) || !Args->TryGetNumberField(Key, Number)
                || Number < MIN_int32 || Number > MAX_int32 || static_cast<int32>(Number) != Number))
                return JsonHelper::Error(Id, FString(Key) + TEXT(" must be an integer"));
        }
        Args->TryGetStringField(TEXT("format"), Format);
        Args->TryGetStringField(TEXT("root_id"), RootId);
        Args->TryGetStringField(TEXT("cursor"), Cursor);
        Args->TryGetNumberField(TEXT("max_nodes"), Limit);
        Args->TryGetNumberField(TEXT("depth"), Depth);
        Args->TryGetBoolField(TEXT("include_ids"), IncludeIds);
        Args->TryGetBoolField(TEXT("children_only"), ChildrenOnly);
    }
    if ((Format.IsEmpty() || Format == TEXT("legacy")) && RootId.IsEmpty() && Cursor.IsEmpty()
        && !ChildrenOnly && !IncludeIds && Limit == -1)
    {
        if (!Args.IsValid() || !Args->HasField(TEXT("depth"))) Depth = 10;
        FString Result;
        int32 Count = 0;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            if (Depth >= 0 && Count >= static_cast<int64>(Depth) * 100) break; // soft cap
            FString Line = FString::Printf(TEXT("Label:%s Class:%s"),
                *It->GetActorLabel(), *It->GetClass()->GetName());
            Result += EscapeSceneText(Line) + TEXT("\\n");
            ++Count;
        }
        return JsonHelper::Ok(Id, Result);
    }
    if (Format.IsEmpty() || Format == TEXT("legacy")) Format = TEXT("text");
    if (Limit == -1) Limit = 50;
    if (Format != TEXT("text") && Format != TEXT("summary") && Format != TEXT("json"))
        return JsonHelper::Error(Id, TEXT("format must be legacy, text, summary or json"));
    if (Limit < 1 || Limit > 1000 || Depth < -1 || (!Cursor.IsEmpty() && !ChildrenOnly))
        return JsonHelper::Error(Id, TEXT("Use max_nodes 1..1000, depth >= -1 and cursor only with children_only"));

    FGuid TargetId;
    if (!RootId.IsEmpty() && !FGuid::Parse(RootId, TargetId)) return JsonHelper::Error(Id, TEXT("root_id must be an actor GUID"));
    AActor* Target = RootId.IsEmpty() ? nullptr : FindActorByInstanceGuid(*World, TargetId);
    TArray<AActor*> Roots;
    if (RootId.IsEmpty())
        for (TActorIterator<AActor> It(World); It; ++It)
            if (!It->GetAttachParentActor()) Roots.Add(*It);
    if (!RootId.IsEmpty() && !Target) return JsonHelper::Error(Id, TEXT("root actor not found"));
    if (Target) RootId = ActorId(*Target);
    if (Target && ChildrenOnly) Target->GetAttachedActors(Roots);
    SortActors(Roots);
    if (ChildrenOnly) return ChildPage(Id, World->GetPathName(), RootId, Roots, Limit, Cursor);
    FTreeRead Read{Depth, Limit, Format, IncludeIds};
    if (Target) Read.Visit(*Target, 0);
    else Read.VisitChildren(Roots, 0, RootId);
    return JsonHelper::Ok(Id, JsonHelper::Stringify(Read.Result(RootId)));
}
