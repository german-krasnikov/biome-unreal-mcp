// Copyright biome-ue-mcp
#include "JsonHelper.h"
#include "Misc/DefaultValueHelper.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

FString JsonHelper::Ok(const FString& Id, const FString& Data)
{
    auto Response = MakeShared<FJsonObject>();
    Response->SetStringField(TEXT("id"), Id);
    Response->SetBoolField(TEXT("ok"), true);
    Response->SetStringField(TEXT("data"), Data);
    return Stringify(Response);
}

FString JsonHelper::Error(const FString& Id, const FString& Message)
{
    auto Response = MakeShared<FJsonObject>();
    Response->SetStringField(TEXT("id"), Id);
    Response->SetBoolField(TEXT("ok"), false);
    Response->SetStringField(TEXT("err"), Message);
    return Stringify(Response);
}

FString JsonHelper::Event(const FString& EventName, const FString& Reason)
{
    auto Event = MakeShared<FJsonObject>();
    Event->SetStringField(TEXT("ev"), EventName);
    Event->SetStringField(TEXT("reason"), Reason);
    return Stringify(Event);
}

FString JsonHelper::ExtractString(const FString& Json, const FString& Key)
{
    // Try without space first ("key":"val"), then with space ("key": "val")
    FString Pattern = FString::Printf(TEXT("\"%s\":\""), *Key);
    int32 Start = Json.Find(Pattern, ESearchCase::CaseSensitive);
    if (Start == INDEX_NONE)
    {
        Pattern = FString::Printf(TEXT("\"%s\": \""), *Key);
        Start = Json.Find(Pattern, ESearchCase::CaseSensitive);
    }
    if (Start == INDEX_NONE) return TEXT("");
    Start += Pattern.Len();
    int32 End = Json.Find(TEXT("\""), ESearchCase::CaseSensitive,
                          ESearchDir::FromStart, Start);
    if (End == INDEX_NONE) return TEXT("");
    return Json.Mid(Start, End - Start);
}

TSharedPtr<FJsonObject> JsonHelper::Parse(const FString& Json)
{
    TSharedPtr<FJsonObject> Obj;
    TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Json);
    if (!FJsonSerializer::Deserialize(Reader, Obj))
        return nullptr;
    return Obj;
}

FString JsonHelper::Stringify(const TSharedPtr<FJsonObject>& Obj)
{
    FString Out;
    auto Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
    FJsonSerializer::Serialize(Obj.ToSharedRef(), Writer);
    return Out;
}

FString JsonHelper::GetString(const FJsonObject& Args, const TCHAR* Key, const TCHAR* OldKey)
{
    FString Value;
    if (!Args.TryGetStringField(Key, Value))
        Args.TryGetStringField(OldKey, Value);
    return Value;
}

EVectorArg JsonHelper::GetVector(const FJsonObject& Args, const TCHAR* Key, FVector& Out)
{
    const TSharedPtr<FJsonValue> Value = Args.TryGetField(Key);
    FString Text;
    if (!Value.IsValid() || Value->IsNull() || (Value->TryGetString(Text) && Text.TrimStartAndEnd().IsEmpty()))
        return EVectorArg::Missing;

    FVector Vector;
    const TArray<TSharedPtr<FJsonValue>>* Items;
    const bool bRead = Value->TryGetArray(Items)
        ? Items->Num() == 3 && (*Items)[0]->TryGetNumber(Vector.X) && (*Items)[1]->TryGetNumber(Vector.Y)
            && (*Items)[2]->TryGetNumber(Vector.Z)
        : FDefaultValueHelper::ParseVector(Text, Vector);
    if (!bRead || Vector.ContainsNaN())
        return EVectorArg::Invalid;
    Out = Vector;
    return EVectorArg::Valid;
}
