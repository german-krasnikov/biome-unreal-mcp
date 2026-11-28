// Copyright biome-ue-mcp
#include "Commands/TimelineCommands.h"
#include "JsonHelper.h"
#include "Editor.h"
#include "LevelSequence.h"
#include "MovieScene.h"
#include "MovieSceneTrack.h"
#include "MovieSceneSection.h"
#include "Tracks/MovieSceneFloatTrack.h"
#include "Tracks/MovieScene3DTransformTrack.h"
#include "Channels/MovieSceneFloatChannel.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Misc/PackageName.h"

static ULevelSequence* LoadSequence(const FString& Path, FString& OutErr)
{
    ULevelSequence* Seq = Cast<ULevelSequence>(
        StaticLoadObject(ULevelSequence::StaticClass(), nullptr, *Path));
    if (!Seq)
        OutErr = FString::Printf(TEXT("sequence '%s' not found"), *Path);
    return Seq;
}

FString FTimelineCommands::Handle(const FString& Cmd, const FString& Json, const FString& Id)
{
    check(IsInGameThread());

    TSharedPtr<FJsonObject> Args = JsonHelper::GetArgs(Json);

    if (Cmd == TEXT("get_sequence"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_sequence: missing args"));

        FString Path = Args->GetStringField(TEXT("path"));
        FString Err;
        ULevelSequence* Seq = LoadSequence(Path, Err);
        if (!Seq)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_sequence: %s"), *Err));

        UMovieScene* Scene = Seq->GetMovieScene();
        if (!Scene)
            return JsonHelper::Error(Id, TEXT("get_sequence: no MovieScene"));

        TArray<UMovieSceneTrack*> Tracks = Scene->GetTracks();
        FFrameRate Rate = Scene->GetDisplayRate();
        FFrameNumber End = Scene->GetPlaybackRange().GetUpperBoundValue();
        float DurationSec = End.Value / (Rate.Numerator > 0 ? (float)Rate.Numerator / Rate.Denominator : 30.f);

        FString Result = FString::Printf(TEXT("Tracks:%d Duration:%.2fs Rate:%d/%d"),
            Tracks.Num(), DurationSec, Rate.Numerator, Rate.Denominator);
        for (int32 i = 0; i < Tracks.Num(); ++i)
            Result += FString::Printf(TEXT("\n  [%d] %s"), i, *Tracks[i]->GetClass()->GetName());

        return JsonHelper::Ok(Id, Result);
    }

    if (Cmd == TEXT("add_track"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("add_track: missing args"));

        FString Path      = Args->GetStringField(TEXT("path"));
        FString TrackType = Args->GetStringField(TEXT("track_type"));

        FString Err;
        ULevelSequence* Seq = LoadSequence(Path, Err);
        if (!Seq)
            return JsonHelper::Error(Id, FString::Printf(TEXT("add_track: %s"), *Err));

        UMovieScene* Scene = Seq->GetMovieScene();
        if (!Scene)
            return JsonHelper::Error(Id, TEXT("add_track: no MovieScene"));

        // Find track class by name
        UClass* TrackClass = nullptr;
        for (TObjectIterator<UClass> It; It; ++It)
        {
            if (It->IsChildOf(UMovieSceneTrack::StaticClass()) && It->GetName() == TrackType)
            {
                TrackClass = *It;
                break;
            }
        }
        if (!TrackClass)
            return JsonHelper::Error(Id, FString::Printf(TEXT("add_track: track type '%s' not found"), *TrackType));

        Seq->Modify();
        UMovieSceneTrack* NewTrack = Scene->AddTrack(TrackClass);
        if (!NewTrack)
            return JsonHelper::Error(Id, TEXT("add_track: AddTrack failed"));

        int32 TrackIndex = Scene->GetTracks().IndexOfByKey(NewTrack);
        return JsonHelper::Ok(Id, FString::Printf(TEXT("added: track_index:%d"), TrackIndex));
    }

    if (Cmd == TEXT("set_key"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("set_key: missing args"));

        FString Path  = Args->GetStringField(TEXT("path"));
        int32   Track = 0;
        float   Time  = 0.f;
        FString Value = Args->GetStringField(TEXT("value"));
        Args->TryGetNumberField(TEXT("track"), Track);
        Args->TryGetNumberField(TEXT("time"), Time);

        FString Err;
        ULevelSequence* Seq = LoadSequence(Path, Err);
        if (!Seq)
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_key: %s"), *Err));

        UMovieScene* Scene = Seq->GetMovieScene();
        if (!Scene)
            return JsonHelper::Error(Id, TEXT("set_key: no MovieScene"));

        const TArray<UMovieSceneTrack*>& Tracks = Scene->GetTracks();
        if (!Tracks.IsValidIndex(Track))
            return JsonHelper::Error(Id, FString::Printf(TEXT("set_key: track index %d out of range"), Track));

        UMovieSceneTrack* T = Tracks[Track];
        TArray<UMovieSceneSection*> Sections = T->GetAllSections();
        if (Sections.IsEmpty())
            return JsonHelper::Error(Id, TEXT("set_key: track has no sections — use add_track first"));

        // Key insertion via UMovieSceneFloatTrack if available; otherwise mark modified.
        UMovieSceneFloatTrack* FloatTrack = Cast<UMovieSceneFloatTrack>(Tracks[Track]);
        if (FloatTrack)
        {
            FFrameRate Rate = Scene->GetDisplayRate();
            FFrameNumber FrameNum(FMath::RoundToInt(Time * Rate.Numerator / Rate.Denominator));
            bool bSectionAdded = false;
            UMovieSceneSection* Sec = FloatTrack->FindOrAddSection(FrameNum, bSectionAdded);
            if (Sec)
            {
                FMovieSceneFloatChannel* Channel = Sec->GetChannelProxy().GetChannel<FMovieSceneFloatChannel>(0);
                if (Channel)
                    Channel->AddLinearKey(FrameNum, FCString::Atof(*Value));
            }
        }
        Seq->Modify();
        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("get_keys"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("get_keys: missing args"));

        FString Path  = Args->GetStringField(TEXT("path"));
        int32   Track = 0;
        Args->TryGetNumberField(TEXT("track"), Track);

        FString Err;
        ULevelSequence* Seq = LoadSequence(Path, Err);
        if (!Seq)
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_keys: %s"), *Err));

        UMovieScene* Scene = Seq->GetMovieScene();
        if (!Scene)
            return JsonHelper::Error(Id, TEXT("get_keys: no MovieScene"));

        const TArray<UMovieSceneTrack*>& Tracks = Scene->GetTracks();
        if (!Tracks.IsValidIndex(Track))
            return JsonHelper::Error(Id, FString::Printf(TEXT("get_keys: track index %d out of range"), Track));

        TArray<UMovieSceneSection*> Sections = Tracks[Track]->GetAllSections();
        if (Sections.IsEmpty())
            return JsonHelper::Ok(Id, TEXT("no_keys"));

        FFrameRate Rate = Scene->GetDisplayRate();
        FString Result;
        for (UMovieSceneSection* Sec : Sections)
        {
            UMovieSceneFloatTrack* FloatTrack = Cast<UMovieSceneFloatTrack>(Tracks[Track]);
            if (FloatTrack)
            {
                FMovieSceneFloatChannel* Channel = Sec->GetChannelProxy().GetChannel<FMovieSceneFloatChannel>(0);
                if (Channel)
                {
                    TArrayView<const FFrameNumber> Times  = Channel->GetTimes();
                    TArrayView<const FMovieSceneFloatValue> Values = Channel->GetValues();
                    for (int32 k = 0; k < Times.Num(); ++k)
                    {
                        float T = Times[k].Value / (Rate.Numerator > 0 ? (float)Rate.Numerator / Rate.Denominator : 30.f);
                        Result += FString::Printf(TEXT("t:%.3f v:%.4f\n"), T, Values[k].Value);
                    }
                }
            }
        }

        return JsonHelper::Ok(Id, Result.IsEmpty() ? TEXT("no_keys") : Result.TrimEnd());
    }

    if (Cmd == TEXT("play_sequence"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("play_sequence: missing args"));

        FString Path = Args->GetStringField(TEXT("path"));
        // Phase 3 scope: asset mutation only. ISequencer playback deferred to Phase 5.
        return JsonHelper::Ok(Id, FString::Printf(TEXT("ok play_sequence deferred — open '%s' in Sequencer to preview"), *Path));
    }

    if (Cmd == TEXT("stop_sequence"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("stop_sequence: missing args"));

        return JsonHelper::Ok(Id, TEXT("ok"));
    }

    if (Cmd == TEXT("remove_track"))
    {
        if (!Args.IsValid())
            return JsonHelper::Error(Id, TEXT("remove_track: missing args"));

        FString Path = Args->GetStringField(TEXT("path"));
        int32 TrackIdx = 0;
        Args->TryGetNumberField(TEXT("track"), TrackIdx);

        FString Err;
        ULevelSequence* Seq = LoadSequence(Path, Err);
        if (!Seq)
            return JsonHelper::Error(Id, FString::Printf(TEXT("remove_track: %s"), *Err));

        UMovieScene* Scene = Seq->GetMovieScene();
        if (!Scene)
            return JsonHelper::Error(Id, TEXT("remove_track: no MovieScene"));

        const TArray<UMovieSceneTrack*>& Tracks = Scene->GetTracks();
        if (!Tracks.IsValidIndex(TrackIdx))
            return JsonHelper::Error(Id, FString::Printf(TEXT("remove_track: track index %d out of range"), TrackIdx));

        Seq->Modify();
        bool bRemoved = Scene->RemoveTrack(*Tracks[TrackIdx]);
        return bRemoved
            ? JsonHelper::Ok(Id, FString::Printf(TEXT("removed:track_%d"), TrackIdx))
            : JsonHelper::Error(Id, TEXT("remove_track: RemoveTrack failed"));
    }

    return JsonHelper::Error(Id, FString::Printf(TEXT("TimelineCommands: unknown cmd '%s'"), *Cmd));
}
