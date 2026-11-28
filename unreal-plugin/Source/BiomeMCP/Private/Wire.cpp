// Copyright biome-ue-mcp
#include "Wire.h"
#include "Sockets.h"
#include "SocketSubsystem.h"
#include "BiomeMCPModule.h"

bool Wire::ReadExact(FSocket* Socket, uint8* Buffer, int32 Length)
{
    int32 BytesRead = 0;
    while (BytesRead < Length)
    {
        int32 Read = 0;
        if (!Socket->Recv(Buffer + BytesRead, Length - BytesRead, Read,
                          ESocketReceiveFlags::WaitAll))
        {
            UE_LOG(LogBiomeMCP, Warning, TEXT("[Wire] ReadExact failed at byte %d"), BytesRead);
            return false;
        }
        if (Read == 0)
        {
            UE_LOG(LogBiomeMCP, Log, TEXT("[Wire] Graceful close detected"));
            return false;
        }
        BytesRead += Read;
    }
    return true;
}

bool Wire::Send(FSocket* Socket, const FString& Json)
{
    FTCHARToUTF8 Converter(*Json);
    int32 Len = Converter.Length();

    uint8 Header[4];
    Header[0] = static_cast<uint8>((Len >> 24) & 0xFF);
    Header[1] = static_cast<uint8>((Len >> 16) & 0xFF);
    Header[2] = static_cast<uint8>((Len >>  8) & 0xFF);
    Header[3] = static_cast<uint8>( Len        & 0xFF);

    int32 Sent = 0;
    if (!Socket->Send(Header, 4, Sent) || Sent != 4)
    {
        UE_LOG(LogBiomeMCP, Warning, TEXT("[Wire] Send header failed"));
        return false;
    }

    if (!Socket->Send(reinterpret_cast<const uint8*>(Converter.Get()), Len, Sent)
        || Sent != Len)
    {
        UE_LOG(LogBiomeMCP, Warning, TEXT("[Wire] Send payload failed"));
        return false;
    }

    return true;
}
