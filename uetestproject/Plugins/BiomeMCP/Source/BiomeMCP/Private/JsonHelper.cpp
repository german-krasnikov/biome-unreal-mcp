// Copyright biome-ue-mcp
#include "JsonHelper.h"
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

    TArray<TSharedPtr<FJsonValue>> Numbers;
    const TArray<TSharedPtr<FJsonValue>>* List;
    if (Value->TryGetArray(List))
        Numbers = *List;
    else
    {
        // Unreal's own vector parser reads "f,f,f" as zeros and "1 0,0,0" as 10. The JSON reader takes complete numbers only.
        const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(TEXT("[") + Text + TEXT("]"));
        FJsonSerializer::Deserialize(Reader, Numbers);
    }
    if (Numbers.Num() != 3 || Numbers.ContainsByPredicate([](const TSharedPtr<FJsonValue>& Item)
        { return !Item.IsValid() || Item->Type != EJson::Number; }))
        return EVectorArg::Invalid;

    const FVector Vector(Numbers[0]->AsNumber(), Numbers[1]->AsNumber(), Numbers[2]->AsNumber());
    if (Vector.ContainsNaN())
        return EVectorArg::Invalid;
    Out = Vector;
    return EVectorArg::Valid;
}
