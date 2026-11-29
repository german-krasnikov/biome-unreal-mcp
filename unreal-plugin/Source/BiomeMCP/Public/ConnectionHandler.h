// Copyright biome-ue-mcp
#pragma once

#include "CoreMinimal.h"
#include "Common/TcpListener.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "Containers/Queue.h"

struct FClientSession;

/** Pending command enqueued from worker thread to GameThread. */
struct FPendingCommand
{
    FString                    Json;
    TSharedPtr<FClientSession> Session;
};

/** TCP server: accept loop + per-client threads + GameThread dispatch via FTSTicker. */
class BIOMEMCP_API FConnectionHandler
{
public:
    FConnectionHandler();
    ~FConnectionHandler();

    void Start(int32 Port);
    void Stop();

    /** Drain commands from worker threads; called by FBiomeMCPModule::Tick on GameThread. */
    void DrainGameThreadQueue();

    bool  IsRunning()          const { return bRunning; }
    int32 GetActivePort()      const { return ActivePort; }
    bool  IsClientConnected()  const;

private:
    bool TryBind(int32 Port);
    int32 FindFallbackPort(int32 Preferred);
    void HandleClient(TSharedPtr<FClientSession> Session);

    FSocket*                 ListenSocket  = nullptr;
    TUniquePtr<FTcpListener> Listener;

    // MPSC: worker threads enqueue, GameThread dequeues in DrainGameThreadQueue
    TQueue<FPendingCommand, EQueueMode::Mpsc> GameThreadQueue;

    TArray<TSharedPtr<FClientSession>> ActiveSessions;
    FCriticalSection                   SessionsLock;

    int32 ActivePort = 0;
    std::atomic<bool> bRunning{false};
};
