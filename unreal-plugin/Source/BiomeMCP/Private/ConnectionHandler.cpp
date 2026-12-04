// Copyright biome-ue-mcp
#include "ConnectionHandler.h"
#include "Wire.h"
#include "JsonHelper.h"
#include "CommandRouter.h"
#include "ProtocolConstants.h"
#include "BiomeMCPModule.h"
#include "Common/TcpSocketBuilder.h"
#include "Sockets.h"
#include "SocketSubsystem.h"
#include "HAL/PlatformProcess.h"
#include "Async/Async.h"

/** Per-client state shared between worker thread (I/O) and GameThread (dispatch). */
struct FClientSession
{
    FSocket*          Socket = nullptr;
    FEvent*           ResultReady = nullptr;   // FPlatformProcess::GetSynchEventFromPool
    FEventRef         WorkerDone;
    FString           PendingResult;
    FCriticalSection  ResultLock;
    std::atomic<bool> bRunning{true};

    FClientSession()
        : ResultReady(FPlatformProcess::GetSynchEventFromPool(false))
    {}

    ~FClientSession()
    {
        if (ResultReady)
            FPlatformProcess::ReturnSynchEventToPool(ResultReady);
    }
};


FConnectionHandler::FConnectionHandler() = default;

FConnectionHandler::~FConnectionHandler()
{
    Stop();
}


bool FConnectionHandler::TryBind(int32 Port)
{
    FIPv4Address Addr = FIPv4Address::InternalLoopback;
    FIPv4Endpoint Endpoint(Addr, static_cast<uint16>(Port));

    ListenSocket = FTcpSocketBuilder(TEXT("BiomeMCP.Listen"))
        .AsReusable()
        .BoundToEndpoint(Endpoint)
        .Listening(8);

    return ListenSocket != nullptr;
}


int32 FConnectionHandler::FindFallbackPort(int32 Preferred)
{
    for (int32 P = BiomeMCP::PortScanStart; P <= BiomeMCP::PortScanEnd; ++P)
    {
        if (TryBind(P)) return P;
        if (ListenSocket)  // TryBind may leave nullptr on failure
        {
            ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)->DestroySocket(ListenSocket);
            ListenSocket = nullptr;
        }
    }
    return 0;
}


void FConnectionHandler::Start(int32 Port)
{
    bRunning = true;

    if (!TryBind(Port))
    {
        UE_LOG(LogBiomeMCP, Warning,
               TEXT("[BiomeMCP] Port %d unavailable, scanning %d–%d"),
               Port, BiomeMCP::PortScanStart, BiomeMCP::PortScanEnd);

        int32 Fallback = FindFallbackPort(Port);
        if (Fallback == 0)
        {
            UE_LOG(LogBiomeMCP, Error, TEXT("[BiomeMCP] No available port found"));
            bRunning = false;
            return;
        }
        ActivePort = Fallback;
    }
    else
    {
        ActivePort = Port;
    }

    // FTcpListener owns the accept loop on a background thread
    Listener = MakeUnique<FTcpListener>(
        *ListenSocket, FTimespan::FromMilliseconds(100));

    Listener->OnConnectionAccepted().BindLambda(
        [this](FSocket* ClientSocket, const FIPv4Endpoint& Endpoint) -> bool
        {
            if (!bRunning || !ClientSocket->SetNonBlocking(false)) return false;

            UE_LOG(LogBiomeMCP, Log, TEXT("[BiomeMCP] Client connected from %s"),
                   *Endpoint.ToString());

            TSharedPtr<FClientSession> Session = MakeShared<FClientSession>();
            Session->Socket = ClientSocket;

            {
                FScopeLock Lock(&SessionsLock);
                ActiveSessions.Add(Session);
            }

            // Per-client I/O thread
            Async(EAsyncExecution::Thread, [this, Session]()
            {
                HandleClient(Session);
                Session->WorkerDone->Trigger();
            });

            return true;
        });

    UE_LOG(LogBiomeMCP, Log,
           TEXT("[BiomeMCP] TCP server started on 127.0.0.1:%d"), ActivePort);
}


void FConnectionHandler::Stop()
{
    bRunning = false;

    if (Listener)
    {
        Listener.Reset();
    }

    TArray<TSharedPtr<FClientSession>> Closing;
    {
        FScopeLock Lock(&SessionsLock);
        Closing = ActiveSessions;
        for (const auto& Session : Closing)
        {
            Session->bRunning = false;
            Session->Socket->Shutdown(ESocketShutdownMode::ReadWrite);
            Session->ResultReady->Trigger();
        }
    }
    for (const auto& Session : Closing)
        Session->WorkerDone->Wait();

    if (ListenSocket)
    {
        ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)
            ->DestroySocket(ListenSocket);
        ListenSocket = nullptr;
    }

    UE_LOG(LogBiomeMCP, Log, TEXT("[BiomeMCP] TCP server stopped"));
}


void FConnectionHandler::HandleClient(TSharedPtr<FClientSession> Session)
{
    // Worker thread — NEVER call UObject / GEditor API here

    uint8 Header[4];

    while (Session->bRunning && bRunning)
    {
        // 1. Read 4-byte BE length header
        if (!Wire::ReadExact(Session->Socket, Header, 4)) break;

        uint32 Len = (static_cast<uint32>(Header[0]) << 24)
                   | (static_cast<uint32>(Header[1]) << 16)
                   | (static_cast<uint32>(Header[2]) <<  8)
                   |  static_cast<uint32>(Header[3]);

        if (Len == 0 || Len > static_cast<uint32>(BiomeMCP::MaxFrameBytes)) break;

        // 2. Read payload
        TArray<uint8> Payload;
        Payload.SetNumUninitialized(Len + 1);
        if (!Wire::ReadExact(Session->Socket, Payload.GetData(), Len)) break;
        Payload[Len] = 0;  // null-terminate for UTF8_TO_TCHAR

        FString Json = UTF8_TO_TCHAR(reinterpret_cast<const char*>(Payload.GetData()));

        // 3. Fast path: ping never needs GameThread
        FString Cmd = JsonHelper::ExtractString(Json, TEXT("cmd"));
        if (Cmd == TEXT("ping"))
        {
            FString Id = JsonHelper::ExtractString(Json, TEXT("id"));
            Wire::Send(Session->Socket, JsonHelper::Ok(Id, TEXT("pong")));
            continue;
        }

        // 4. All other commands → GameThread
        GameThreadQueue.Enqueue(FPendingCommand{Json, Session});
        // 30-second deadline prevents deadlock if GameThread never drains
        constexpr uint32 kResultTimeoutMs = 30 * 1000;
        bool bTimedOut = !Session->ResultReady->Wait(kResultTimeoutMs);
        if (bTimedOut)
        {
            FString Id = JsonHelper::ExtractString(Json, TEXT("id"));
            Wire::Send(Session->Socket, JsonHelper::Error(Id, TEXT("Command timed out")));
            break;
        }

        if (!bRunning || !Session->bRunning) break;

        // 5. Write response
        FString Result;
        {
            FScopeLock Lock(&Session->ResultLock);
            Result = Session->PendingResult;
        }
        if (!Wire::Send(Session->Socket, Result)) break;
    }

    // Cleanup — hold SessionsLock to avoid double-close race with Stop()
    {
        FScopeLock Lock(&SessionsLock);
        if (Session->Socket)
        {
            Session->Socket->Close();
            ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)
                ->DestroySocket(Session->Socket);
            Session->Socket = nullptr;
        }
        ActiveSessions.RemoveSingle(Session);
    }
}


bool FConnectionHandler::IsClientConnected() const
{
    FScopeLock Lock(const_cast<FCriticalSection*>(&SessionsLock));
    return ActiveSessions.Num() > 0;
}


void FConnectionHandler::DrainGameThreadQueue()
{
    // GameThread only — called by FBiomeMCPModule::Tick
    FPendingCommand Cmd;
    while (GameThreadQueue.Dequeue(Cmd))
    {
        FString Result = CommandRouter::Dispatch(Cmd.Json);
        {
            FScopeLock Lock(&Cmd.Session->ResultLock);
            Cmd.Session->PendingResult = Result;
        }
        Cmd.Session->ResultReady->Trigger();
    }
}
