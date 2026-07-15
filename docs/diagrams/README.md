# Event Flow

```mermaid
graph LR
    subgraph "Event Sourcing Flow"
        direction LR
        A[Client] -->|REST API| B(FastAPI)
        B -->|validate| C{Product Service}
        C -->|save| D[(MongoDB Products)]
        C -->|store event| E[(MongoDB Outbox)]
        E -->|background| F{Kafka Producer}
        F -->|publish| G[Kafka Topic]
        G -->|consume| H(Kafka Consumer)
        H -->|persist| I[(MongoDB Events)]
        H -->|update cache| J[(Redis)]
    end

    style A fill:#4a90d9,color:#fff
    style B fill:#42b883,color:#fff
    style G fill:#e8491d,color:#fff
    style H fill:#f9a825,color:#fff
```

# CQRS Flow

```mermaid
graph TD
    subgraph "CQRS Pattern"
        direction LR
        CMD[Command Side] -->|Write| DB[(MongoDB)]
        QRY[Query Side] -->|Read| DB
        QRY --> RC[(Redis Cache)]
        
        CMD --> EVT[Event Store]
        EVT --> REP[Replay Engine]
        REP --> RC
        REP --> SNAP[Snapshot Store]
    end

    style CMD fill:#42b883,color:#fff
    style QRY fill:#4a90d9,color:#fff
    style EVT fill:#e8491d,color:#fff
```

# Replay Flow

```mermaid
graph TD
    REQ[Replay Request] --> CHK{Cache Check}
    CHK -->|Hit| HIT[Return Cached State]
    
    CHK -->|Miss| SNAP{Snapshot Available?}
    SNAP -->|Yes| SSP[Load Snapshot]
    SNAP -->|No| FUL[Full Replay from Event 1]
    
    SSP --> RANGE[Replay Events after Snapshot]
    FUL --> RANGE
    
    RANGE --> BUILD[Build State by Applying Events]
    BUILD --> CACHE[Cache Result in Redis]
    CACHE --> RESP[Return State]
```

# Snapshot Lifecycle

```mermaid
graph LR
    EVT[Events] -->|count % N == 0| TRIG{Snapshot Trigger}
    TRIG -->|yes| SNAP[Create Snapshot]
    SNAP --> STORE[(MongoDB Snapshots)]
    STORE --> CACHE[(Redis Cache)]
    SNAP --> UPDATE[Update Metrics]
    
    subgraph "Trigger Conditions"
        TRIG -.- EVT_COUNT[Event Count Threshold]
        TRIG -.- TIME[Time-based Schedule]
        TRIG -.- MANUAL[Manual API Call]
    end
```

# Rollback Lifecycle

```mermaid
graph TD
    REQ[Rollback Request] --> VALIDATE{Validate Version}
    VALIDATE -->|Invalid| ERR[400 Bad Request]
    VALIDATE -->|Valid| PREVIEW[Preview Rollback]
    
    PREVIEW --> REPLAY[Replay State at Target Version]
    REPLAY --> DIFF{Compute Diff}
    DIFF --> SHOW[Show Changes]
    
    DIFF -->|Execute| EXEC[Save Restored State]
    EXEC --> PUBLISH[Publish Rollback Event]
    PUBLISH --> STORE[(MongoDB)]
    PUBLISH --> KAFKA[Kafka - ProductRolledBack]
```

# Cache Flow

```mermaid
graph LR
    REQ[API Request] --> Q{Query Cache}
    Q -->|Hit| HIT[Return Cached State]
    Q -->|Miss| DB[(MongoDB)]
    DB --> BUILD[Build State from Events]
    BUILD --> STORE[Store in Cache]
    STORE --> TTL[Set TTL]
    TTL --> RESP[Return Response]
    
    subgraph "Cache Types"
        REPLAY_CACHE[Replay Cache - Key: product_id:version]
        SNAPSHOT_CACHE[Snapshot Cache - Key: snapshot:aggregate_id]
    end
```

# Outbox Flow

```mermaid
graph TD
    SVC[Service Layer] -->|1. Save| OUTBOX[(MongoDB Outbox Collection)]
    OUTBOX -->|2. Poll| PUB[Outbox Publisher]
    PUB -->|3. Publish| KAFKA[Apache Kafka]
    KAFKA -->|4. Ack| PUB
    PUB -->|5. Mark Sent| OUTBOX
    
    subgraph "Failure Handling"
        PUB -->|Retry| RETRY{Max Attempts?}
        RETRY -->|No| PUB
        RETRY -->|Yes| FAIL[Mark Failed in Outbox]
        FAIL --> DLQ[Dead Letter Queue]
    end
```

# Architecture Overview

```mermaid
graph TB
    subgraph "Presentation Layer"
        FE[React Dashboard<br/>Port 3000]
        SW[Swagger UI<br/>Port 8000/docs]
    end
    
    subgraph "API Layer (FastAPI)"
        GW[API Gateway<br/>Port 8000]
        MID[Middleware Stack<br/>Auth, CORS, Logging, Metrics]
        WS[WebSocket Manager]
        
        subgraph "Business Modules"
            PS[Product Service]
            RS[Replay Service]
            SS[Snapshot Service]
            ROS[Rollback Service]
            CS[Compare Service]
        end
        
        subgraph "Infrastructure"
            AUTH[JWT + RBAC]
            OL[Rate Limiter]
            CB[Circuit Breaker]
            OP[Outbox Pattern]
        end
    end
    
    subgraph "Event Streaming"
        KF[Apache Kafka]
        KP[Kafka Producer]
        KC[Kafka Consumer]
        ZK[ZooKeeper]
    end
    
    subgraph "Data Layer"
        MG[(MongoDB<br/>Events, Products,<br/>Snapshots, Outbox)]
        RD[(Redis<br/>Cache, Sessions)]
    end
    
    subgraph "Observability"
        PM[Prometheus<br/>Port 9090]
        GF[Grafana<br/>Port 3001]
        JG[Jaeger<br/>Port 16686]
        LOG[JSON Logs]
    end
    
    FE -->|API Calls| GW
    SW --> GW
    GW --> MID
    MID --> PS
    MID --> RS
    MID --> SS
    MID --> ROS
    MID --> CS
    
    PS --> OP
    OP --> KP
    KP --> KF
    KF --> KC
    KC --> MG
    
    PS --> MG
    RS --> MG
    RS --> RD
    SS --> MG
    SS --> RD
    WS --> KF
    
    GW --> AUTH
    GW --> OL
    GW --> CB
    
    MG --> PM
    RD --> PM
    GW --> PM
    PM --> GF
    GW --> JG

    ZK -.-> KF
```

```mermaid
graph LR
    subgraph "Event States"
        direction LR
        CR[Created] --> PU[Published]
        PU --> CO[Consumed]
        CO --> ST[Stored]
        ST --> RE[Replayable]
    end
    
    subgraph "Outbox States"
        PD[Pending] --> SN[Sent]
        PD --> FL[Failed]
        FL --> PD
    end
    
    subgraph "Circuit Breaker States"
        CL[Closed] --> OP[Open]
        OP --> HO[Half-Open]
        HO --> CL
        HO --> OP
    end
```
