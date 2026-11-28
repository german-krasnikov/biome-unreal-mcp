// Copyright biome-ue-mcp
#include "JsonHelper.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

FString JsonHelper::Ok(const FString& Id, const FString& Data)
{
    // Hand-build to avoid allocation overhead on hot path
    return FString::Printf(TEXT("{\"id\":\"%s\",\"ok\":true,\"data\":\"%s\"}"),
                           *Id, *Data.Replace(TEXT("\""), TEXT("\\\""),
                                              ESearchCase::CaseSensitive));
}

FString JsonHelper::Error(const FString& Id, const FString& Message)
{
    return FString::Printf(TEXT("{\"id\":\"%s\",\"ok\":false,\"err\":\"%s\"}"),
                           *Id, *Message.Replace(TEXT("\""), TEXT("\\\""),
                                                 ESearchCase::CaseSensitive));
}

FString JsonHelper::Event(const FString& EventName, const FString& Reason)
{
    return FString::Printf(TEXT("{\"ev\":\"%s\",\"reason\":\"%s\"}"),
                           *EventName, *Reason);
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
    TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Out);
    FJsonSerializer::Serialize(Obj.ToSharedRef(), Writer);
    return Out;
}
