# Architecture Diagrams

## System Overview

```mermaid
graph TB
    subgraph "User Interface Layer"
        CLI[CLI Interface]
        API[API Endpoint - Future]
        WEB[Web UI - Future]
    end
    
    subgraph "Orchestration Layer"
        CTRL[Main Controller]
        STATE[State Manager]
    end
    
    subgraph "Agent Layer"
        TC[Transaction Classifier<br/>ADK Agent]
        SA[Spending Analyzer<br/>CrewAI Agent]
        BA[Budget Advisor<br/>CrewAI Agent]
    end
    
    subgraph "Communication Layer"
        A2A[A2A Protocol Handler]
        QUEUE[Message Queue]
    end
    
    subgraph "Tool Layer - MCP"
        NLP[NLP Categorization Tool]
        VIZ[Visualization Tool]
        CALC[Calculator Tool]
    end
    
    subgraph "Data Layer"
        MODELS[Pydantic Models]
        VALID[Validation Engine]
    end
    
    subgraph "Monitoring Layer"
        CB[Callback Monitor]
        LOGS[Log Files]
    end
    
    CLI --> CTRL
    API -.-> CTRL
    WEB -.-> CTRL
    
    CTRL --> STATE
    CTRL --> TC
    CTRL --> CB
    
    TC --> NLP
    TC --> A2A
    TC --> STATE
    TC --> MODELS
    
    A2A --> QUEUE
    QUEUE --> SA
    
    SA --> VIZ
    SA --> A2A
    SA --> STATE
    SA --> MODELS
    
    QUEUE --> BA
    
    BA --> CALC
    BA --> STATE
    BA --> MODELS
    
    MODELS --> VALID
    
    TC --> CB
    SA --> CB
    BA --> CB
    CB --> LOGS
    
    style TC fill:#e1f5ff
    style SA fill:#fff4e1
    style BA fill:#fff4e1
    style A2A fill:#e8f5e9
    style STATE fill:#f3e5f5
    style CB fill:#fce4ec
```

## Data Flow Sequence

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Controller
    participant TC as Transaction Classifier
    participant NLP as NLP Tool
    participant A2A as A2A Protocol
    participant SA as Spending Analyzer
    participant VIZ as Viz Tool
    participant BA as Budget Advisor
    participant CALC as Calculator Tool
    participant State
    participant Monitor
    
    User->>CLI: Provide transaction file
    CLI->>Controller: Initialize system
    Controller->>State: Create shared state
    Controller->>Monitor: Register callbacks
    
    Controller->>TC: Start processing
    Monitor->>Monitor: Log agent_start
    
    TC->>TC: Parse CSV/JSON
    TC->>TC: Validate transactions
    
    loop For each transaction
        TC->>NLP: Categorize transaction
        NLP-->>TC: Return category + confidence
    end
    
    TC->>TC: Normalize currency
    TC->>State: Store categorized transactions
    TC->>A2A: Send TransactionMessage
    Monitor->>Monitor: Log agent_complete
    
    A2A->>SA: Deliver message
    Monitor->>Monitor: Log agent_start
    
    SA->>State: Retrieve transactions
    SA->>SA: Aggregate by category
    SA->>SA: Calculate statistics
    SA->>SA: Detect anomalies
    SA->>VIZ: Generate charts
    VIZ-->>SA: Return visualizations
    
    SA->>State: Store analysis report
    SA->>A2A: Send AnalysisMessage
    Monitor->>Monitor: Log agent_complete
    
    A2A->>BA: Deliver message
    Monitor->>Monitor: Log agent_start
    
    BA->>State: Retrieve analysis
    BA->>BA: Analyze patterns
    BA->>CALC: Calculate savings
    CALC-->>BA: Return calculations
    
    BA->>BA: Generate recommendations
    BA->>BA: Forecast expenses
    BA->>BA: Compile final report
    
    BA->>State: Store final report
    Monitor->>Monitor: Log agent_complete
    
    Controller->>State: Retrieve all results
    Controller->>Controller: Generate reports
    Controller->>CLI: Return report paths
    CLI->>User: Display results
```

## Agent Communication Flow

```mermaid
graph LR
    subgraph "Transaction Classifier Agent - ADK"
        TC1[Parse Transactions]
        TC2[Validate Data]
        TC3[Categorize with NLP]
        TC4[Normalize Currency]
        TC5[Create Message]
    end
    
    subgraph "A2A Protocol"
        A2A1[Serialize Message]
        A2A2[Validate Schema]
        A2A3[Enqueue Message]
        A2A4[Retry Logic]
    end
    
    subgraph "Spending Analyzer Agent - CrewAI"
        SA1[Receive Message]
        SA2[Aggregate Data]
        SA3[Calculate Stats]
        SA4[Detect Anomalies]
        SA5[Create Message]
    end
    
    subgraph "Budget Advisor Agent - CrewAI"
        BA1[Receive Message]
        BA2[Analyze Patterns]
        BA3[Calculate Budgets]
        BA4[Generate Advice]
        BA5[Forecast Expenses]
    end
    
    TC1 --> TC2
    TC2 --> TC3
    TC3 --> TC4
    TC4 --> TC5
    
    TC5 --> A2A1
    A2A1 --> A2A2
    A2A2 --> A2A3
    A2A3 --> A2A4
    A2A4 --> SA1
    
    SA1 --> SA2
    SA2 --> SA3
    SA3 --> SA4
    SA4 --> SA5
    
    SA5 --> A2A1
    A2A4 --> BA1
    
    BA1 --> BA2
    BA2 --> BA3
    BA3 --> BA4
    BA4 --> BA5
    
    style TC1 fill:#e1f5ff
    style TC2 fill:#e1f5ff
    style TC3 fill:#e1f5ff
    style TC4 fill:#e1f5ff
    style TC5 fill:#e1f5ff
    
    style SA1 fill:#fff4e1
    style SA2 fill:#fff4e1
    style SA3 fill:#fff4e1
    style SA4 fill:#fff4e1
    style SA5 fill:#fff4e1
    
    style BA1 fill:#e8f5e9
    style BA2 fill:#e8f5e9
    style BA3 fill:#e8f5e9
    style BA4 fill:#e8f5e9
    style BA5 fill:#e8f5e9
    
    style A2A1 fill:#f3e5f5
    style A2A2 fill:#f3e5f5
    style A2A3 fill:#f3e5f5
    style A2A4 fill:#f3e5f5
```

## State Management Flow

```mermaid
stateDiagram-v2
    [*] --> Initialized: System Start
    
    Initialized --> Processing: Transaction Classifier Starts
    
    Processing --> Categorized: Transactions Categorized
    note right of Categorized
        State: categorized_transactions
        Stored by: Transaction Classifier
    end note
    
    Categorized --> Analyzing: Spending Analyzer Starts
    
    Analyzing --> Analyzed: Analysis Complete
    note right of Analyzed
        State: analysis_report
        Stored by: Spending Analyzer
    end note
    
    Analyzed --> Advising: Budget Advisor Starts
    
    Advising --> Complete: Final Report Generated
    note right of Complete
        State: final_report
        Stored by: Budget Advisor
    end note
    
    Complete --> [*]: Reports Saved
    
    Processing --> Error: Validation Fails
    Analyzing --> Error: Processing Fails
    Advising --> Error: Generation Fails
    
    Error --> PartialReport: Generate Partial Report
    PartialReport --> [*]: Partial Results Saved
```

## Error Handling Flow

```mermaid
graph TD
    START[Error Occurs]
    
    START --> CHECK{Error Type?}
    
    CHECK -->|Validation Error| VAL[Collect Validation Errors]
    CHECK -->|Communication Error| COMM[A2A Retry Logic]
    CHECK -->|Tool Error| TOOL[MCP Tool Retry]
    CHECK -->|Processing Error| PROC[Check Severity]
    CHECK -->|System Error| SYS[State Recovery]
    
    VAL --> VALOG[Log All Errors]
    VALOG --> VAREP[Generate Error Report]
    VAREP --> STOP[Stop Processing]
    
    COMM --> RETRY1{Retry Count < 3?}
    RETRY1 -->|Yes| WAIT[Exponential Backoff]
    WAIT --> RESEND[Resend Message]
    RESEND --> SUCCESS1{Success?}
    SUCCESS1 -->|Yes| CONTINUE[Continue Processing]
    SUCCESS1 -->|No| RETRY1
    RETRY1 -->|No| FAIL[Communication Failed]
    FAIL --> STOP
    
    TOOL --> RETRY2{Retry Count < 1?}
    RETRY2 -->|Yes| RETOOL[Retry Tool Call]
    RETOOL --> SUCCESS2{Success?}
    SUCCESS2 -->|Yes| CONTINUE
    SUCCESS2 -->|No| FALLBACK[Use Fallback]
    RETRY2 -->|No| FALLBACK
    FALLBACK --> CONTINUE
    
    PROC --> SEVERITY{Critical?}
    SEVERITY -->|Yes| PARTIAL[Generate Partial Report]
    SEVERITY -->|No| LOG[Log Error]
    LOG --> CONTINUE
    PARTIAL --> STOP
    
    SYS --> BACKUP{Backup Available?}
    BACKUP -->|Yes| RESTORE[Restore from Backup]
    BACKUP -->|No| CORRUPT[State Corrupted]
    RESTORE --> CONTINUE
    CORRUPT --> STOP
    
    CONTINUE --> END[Processing Continues]
    STOP --> CLEANUP[Cleanup Resources]
    CLEANUP --> FINAL[Return Results]
    
    style START fill:#ffcdd2
    style STOP fill:#ffcdd2
    style CONTINUE fill:#c8e6c9
    style END fill:#c8e6c9
```

## MCP Tool Integration

```mermaid
graph TB
    subgraph "Agent Layer"
        TC[Transaction Classifier]
        SA[Spending Analyzer]
        BA[Budget Advisor]
    end
    
    subgraph "MCP Tool Interface"
        BASE[Base MCP Tool]
        VALIDATE[Input Validation]
        INVOKE[Tool Invocation]
        RETRY[Retry Logic]
        FALLBACK[Fallback Handler]
    end
    
    subgraph "External MCP Services"
        NLP[NLP Service<br/>Port 8001]
        VIZ[Visualization Service<br/>Port 8002]
        CALC[Calculator Service<br/>Port 8003]
    end
    
    TC --> BASE
    SA --> BASE
    BA --> BASE
    
    BASE --> VALIDATE
    VALIDATE --> INVOKE
    
    INVOKE --> NLP
    INVOKE --> VIZ
    INVOKE --> CALC
    
    NLP -.->|Success| RESULT[Return Result]
    VIZ -.->|Success| RESULT
    CALC -.->|Success| RESULT
    
    NLP -.->|Failure| RETRY
    VIZ -.->|Failure| RETRY
    CALC -.->|Failure| RETRY
    
    RETRY -->|Retry Once| INVOKE
    RETRY -->|Max Retries| FALLBACK
    
    FALLBACK --> DEFAULT[Default Behavior]
    
    RESULT --> TC
    RESULT --> SA
    RESULT --> BA
    DEFAULT --> TC
    DEFAULT --> SA
    DEFAULT --> BA
    
    style NLP fill:#e1f5ff
    style VIZ fill:#fff4e1
    style CALC fill:#e8f5e9
    style FALLBACK fill:#ffcdd2
```

## Monitoring and Logging

```mermaid
graph LR
    subgraph "Agent Events"
        START[Agent Start]
        OUTPUT[Agent Output]
        ERROR[Agent Error]
        COMPLETE[Agent Complete]
    end
    
    subgraph "Callback Monitor"
        CB[Callback Handler]
        FORMAT[Format Log Entry]
        ENRICH[Enrich with Metadata]
    end
    
    subgraph "Log Storage"
        MAIN[smart_budget_advisor.log]
        AGENT[agent_activities.log]
        ERR[errors.log]
    end
    
    subgraph "Log Analysis"
        PARSE[Parse Logs]
        METRICS[Calculate Metrics]
        ALERTS[Generate Alerts]
    end
    
    START --> CB
    OUTPUT --> CB
    ERROR --> CB
    COMPLETE --> CB
    
    CB --> FORMAT
    FORMAT --> ENRICH
    
    ENRICH --> MAIN
    ENRICH --> AGENT
    ERROR --> ERR
    
    MAIN --> PARSE
    AGENT --> PARSE
    ERR --> PARSE
    
    PARSE --> METRICS
    METRICS --> ALERTS
    
    style START fill:#c8e6c9
    style OUTPUT fill:#bbdefb
    style ERROR fill:#ffcdd2
    style COMPLETE fill:#c8e6c9
```

## Deployment Architecture (Future)

```mermaid
graph TB
    subgraph "Load Balancer"
        LB[NGINX/HAProxy]
    end
    
    subgraph "Application Tier"
        APP1[App Instance 1]
        APP2[App Instance 2]
        APP3[App Instance 3]
    end
    
    subgraph "Agent Tier"
        TC1[Transaction Classifier 1]
        TC2[Transaction Classifier 2]
        SA1[Spending Analyzer 1]
        SA2[Spending Analyzer 2]
        BA1[Budget Advisor 1]
        BA2[Budget Advisor 2]
    end
    
    subgraph "Message Broker"
        BROKER[RabbitMQ/Kafka]
    end
    
    subgraph "Data Tier"
        DB[(PostgreSQL)]
        CACHE[(Redis Cache)]
        STORAGE[(Object Storage)]
    end
    
    subgraph "MCP Services"
        NLP[NLP Service Cluster]
        VIZ[Viz Service Cluster]
        CALC[Calc Service Cluster]
    end
    
    subgraph "Monitoring"
        PROM[Prometheus]
        GRAF[Grafana]
        ELK[ELK Stack]
    end
    
    LB --> APP1
    LB --> APP2
    LB --> APP3
    
    APP1 --> BROKER
    APP2 --> BROKER
    APP3 --> BROKER
    
    BROKER --> TC1
    BROKER --> TC2
    BROKER --> SA1
    BROKER --> SA2
    BROKER --> BA1
    BROKER --> BA2
    
    TC1 --> NLP
    TC2 --> NLP
    SA1 --> VIZ
    SA2 --> VIZ
    BA1 --> CALC
    BA2 --> CALC
    
    APP1 --> DB
    APP2 --> DB
    APP3 --> DB
    
    APP1 --> CACHE
    APP2 --> CACHE
    APP3 --> CACHE
    
    APP1 --> STORAGE
    APP2 --> STORAGE
    APP3 --> STORAGE
    
    APP1 --> PROM
    APP2 --> PROM
    APP3 --> PROM
    
    PROM --> GRAF
    APP1 --> ELK
    APP2 --> ELK
    APP3 --> ELK
    
    style LB fill:#e1f5ff
    style BROKER fill:#fff4e1
    style DB fill:#e8f5e9
    style CACHE fill:#f3e5f5
```

## Notes

- **Blue boxes**: ADK-based components
- **Yellow boxes**: CrewAI-based components
- **Green boxes**: Communication/protocol components
- **Purple boxes**: State management components
- **Pink boxes**: Monitoring components
- **Dotted lines**: Future/optional connections
- **Solid lines**: Current implementation

For detailed architecture documentation, see [ARCHITECTURE.md](ARCHITECTURE.md)
