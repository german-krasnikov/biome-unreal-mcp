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

    // Single send: 4-byte BE header + payload (avoids Nagle/split-write issues)
    TArray<uint8> Buffer;
    Buffer.SetNumUninitialized(4 + Len);
    Buffer[0] = static_cast<uint8>((Len >> 24) & 0xFF);
    Buffer[1] = static_cast<uint8>((Len >> 16) & 0xFF);
    Buffer[2] = static_cast<uint8>((Len >>  8) & 0xFF);
    Buffer[3] = static_cast<uint8>( Len        & 0xFF);
    FMemory::Memcpy(Buffer.GetData() + 4, Converter.Get(), Len);

    int32 Sent = 0;
    if (!Socket->Send(Buffer.GetData(), Buffer.Num(), Sent) || Sent != Buffer.Num())
    {
        UE_LOG(LogBiomeMCP, Warning, TEXT("[Wire] Send failed (sent %d of %d)"), Sent, Buffer.Num());
        return false;
    }

    return true;
}
