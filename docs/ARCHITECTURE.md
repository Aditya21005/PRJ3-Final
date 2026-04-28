# Smart Budget Advisor - Architecture Documentation

## System Overview

The Smart Budget and Expense Advisor is a multi-agent AI system designed to provide intelligent personal finance management through automated transaction processing, spending analysis, and personalized budgeting recommendations.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER INTERFACE                                 │
│                         (CLI / API / Web Interface)                         │
└────────────────────────────────┬────────────────────────────────────────────┘
                                 │
                                 │ Input: Transaction Data (CSV/JSON)
                                 │ Output: Financial Reports (JSON/MD/CSV)
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ORCHESTRATION LAYER                                 │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      Main Controller                                  │  │
│  │  - Coordinates agent execution                                        │  │
│  │  - Manages workflow sequencing                                        │  │
│  │  - Handles error recovery                                             │  │
│  │  - Generates final reports                                            │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      State Manager                                    │  │
│  │  - Thread-safe shared state                                           │  │
│  │  - Context propagation                                                │  │
│  │  - State backup/recovery                                              │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                 │
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            AGENT LAYER                                      │
│                                                                             │
│  ┌─────────────────────┐         ┌─────────────────────┐                   │
│  │  Transaction        │   A2A   │  Spending           │                   │
│  │  Classifier Agent   │ ──────▶ │  Analyzer Agent     │                   │
│  │     (ADK)           │         │    (CrewAI)         │                   │
│  │                     │         │                     │                   │
│  │ • Parse CSV/JSON    │         │ • Aggregate data    │                   │
│  │ • Validate data     │         │ • Calculate stats   │                   │
│  │ • Categorize txns   │         │ • Detect anomalies  │                   │
│  │ • Normalize currency│         │ • Generate trends   │                   │
│  └─────────────────────┘         └─────────────────────┘                   │
│                                            │                                │
│                                            │ A2A                            │
│                                            ▼                                │
│                                   ┌─────────────────────┐                   │
│                                   │  Budget             │                   │
│                                   │  Advisor Agent      │                   │
│                                   │    (CrewAI)         │                   │
│                                   │                     │                   │
│                                   │ • Analyze patterns  │                   │
│                                   │ • Calculate budgets │                   │
│                                   │ • Generate advice   │                   │
│                                   │ • Forecast expenses │                   │
│                                   └─────────────────────┘                   │
└─────────────────────────────────────────────────────────────────────────────┘
                                 │
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         COMMUNICATION LAYER                                 │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    A2A Protocol Handler                               │  │
│  │  - Message serialization/deserialization                              │  │
│  │  - Schema validation                                                  │  │
│  │  - Retry logic with exponential backoff                               │  │
│  │  - Cross-framework communication (ADK ↔ CrewAI)                       │  │
│  │  - Message queue management                                           │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                 │
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            TOOL LAYER (MCP)                                 │
│                                                                             │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────────┐  │
│  │ NLP              │  │ Visualization    │  │ Financial                │  │
│  │ Categorization   │  │ Tool             │  │ Calculator               │  │
│  │ Tool             │  │                  │  │ Tool                     │  │
│  │                  │  │                  │  │                          │  │
│  │ • Analyze text   │  │ • Generate charts│  │ • Compute savings        │  │
│  │ • Assign category│  │ • Create graphs  │  │ • Calculate budgets      │  │
│  │ • Confidence     │  │ • Export images  │  │ • Project forecasts      │  │
│  │   scoring        │  │                  │  │                          │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                 │
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DATA & VALIDATION LAYER                             │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      Pydantic Models                                  │  │
│  │  - Transaction, CategorizedTransaction                                │  │
│  │  - SpendingStats, Anomaly, AnalysisReport                             │  │
│  │  - Recommendation, ForecastReport, FinalReport                        │  │
│  │  - A2AMessage, TransactionMessage, AnalysisMessage                    │  │
│  │  - ErrorDetail, ValidationErrorReport, PartialReport                  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                 │
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                      MONITORING & LOGGING LAYER                             │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      Callback Monitor                                 │  │
│  │  - on_agent_start: Log agent initialization                           │  │
│  │  - on_agent_output: Capture intermediate results                      │  │
│  │  - on_agent_error: Track errors and exceptions                        │  │
│  │  - on_agent_complete: Record completion and duration                  │  │
│  │  - Structured logging to persistent files                             │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. User Interface Layer

**Responsibilities**:
- Accept user input (transaction files)
- Display progress and status
- Present final reports
- Handle user interrupts

**Interfaces**:
- CLI: Command-line interface with argument parsing
- API: RESTful endpoints (future)
- Web: Browser-based interface (future)

### 2. Orchestration Layer

#### Main Controller

**Responsibilities**:
- Initialize all agents and utilities
- Coordinate sequential agent execution
- Manage error handling and recovery
- Generate and save final reports

**Key Methods**:
```python
def initialize_system()
def execute_workflow(input_file)
def handle_errors(error)
def generate_final_report()
def save_reports(report, formats)
```

#### State Manager

**Responsibilities**:
- Maintain shared state across agents
- Provide thread-safe access
- Support state backup and recovery
- Enable context propagation

**Key Methods**:
```python
def set(key, value)
def get(key)
def update(key, value)
def clear()
def backup()
def restore()
```

### 3. Agent Layer

#### Transaction Classifier Agent (ADK)

**Framework**: Agent Development Kit (ADK)

**Responsibilities**:
- Parse transaction data from CSV/JSON
- Validate against Pydantic schemas
- Categorize using NLP MCP tool
- Normalize currency values
- Store results in shared state

**Input**: CSV/JSON file path
**Output**: List of CategorizedTransaction objects
**MCP Tools**: NLP Categorization Tool

#### Spending Analyzer Agent (CrewAI)

**Framework**: CrewAI

**Responsibilities**:
- Aggregate spending by category
- Calculate statistics (totals, averages, counts)
- Detect spending anomalies
- Generate visualizations
- Store analysis in shared state

**Input**: List of CategorizedTransaction (via A2A)
**Output**: AnalysisReport object
**MCP Tools**: Visualization Tool

#### Budget Advisor Agent (CrewAI)

**Framework**: CrewAI

**Responsibilities**:
- Analyze spending patterns
- Calculate budget limits
- Generate recommendations
- Forecast future expenses
- Compile final Markdown report

**Input**: AnalysisReport (via A2A)
**Output**: FinalReport with recommendations and forecast
**MCP Tools**: Financial Calculator Tool

### 4. Communication Layer

#### A2A Protocol Handler

**Responsibilities**:
- Serialize/deserialize messages
- Validate message schemas
- Manage message queue
- Implement retry logic
- Enable cross-framework communication

**Message Types**:
- TransactionMessage: Classifier → Analyzer
- AnalysisMessage: Analyzer → Advisor

**Features**:
- Automatic retry (up to 3 attempts)
- Exponential backoff
- Schema validation
- Idempotency support

### 5. Tool Layer (MCP)

#### NLP Categorization Tool

**Purpose**: Analyze transaction descriptions and assign categories

**Input**: Transaction description, merchant, amount
**Output**: Category, confidence score
**Fallback**: Rule-based categorization

#### Visualization Tool

**Purpose**: Generate charts and graphs for spending data

**Input**: Chart type, data, labels, title
**Output**: Chart image (PNG/SVG/HTML)
**Fallback**: Skip visualization, continue processing

#### Financial Calculator Tool

**Purpose**: Perform complex financial calculations

**Input**: Operation type, parameters
**Output**: Calculation result, breakdown
**Fallback**: Simple built-in calculations

### 6. Data & Validation Layer

#### Pydantic Models

**Purpose**: Ensure data integrity and type safety

**Core Models**:
- Transaction: Base transaction with validation
- CategorizedTransaction: Transaction with category
- SpendingStats: Aggregated statistics
- Anomaly: Detected spending anomaly
- AnalysisReport: Complete analysis
- Recommendation: Budget advice
- ForecastReport: Future projections
- FinalReport: Complete output

**Validation Features**:
- Type checking
- Range validation (e.g., confidence 0.0-1.0)
- Required field enforcement
- Custom validators

### 7. Monitoring & Logging Layer

#### Callback Monitor

**Purpose**: Track agent execution and capture events

**Callbacks**:
- `on_agent_start`: Log initialization
- `on_agent_output`: Capture results
- `on_agent_error`: Track errors
- `on_agent_complete`: Record completion

**Log Files**:
- `smart_budget_advisor.log`: Main application log
- `agent_activities.log`: Agent execution tracking
- `errors.log`: Error details

## Data Flow

### End-to-End Workflow

```
1. User Input
   └─▶ CSV/JSON file with transactions

2. Transaction Classifier Agent (ADK)
   ├─▶ Parse file
   ├─▶ Validate transactions
   ├─▶ Categorize using NLP tool
   ├─▶ Normalize currency
   └─▶ Store in state + Send via A2A

3. Spending Analyzer Agent (CrewAI)
   ├─▶ Receive transactions via A2A
   ├─▶ Aggregate by category
   ├─▶ Calculate statistics
   ├─▶ Detect anomalies
   ├─▶ Generate visualizations
   └─▶ Store in state + Send via A2A

4. Budget Advisor Agent (CrewAI)
   ├─▶ Receive analysis via A2A
   ├─▶ Analyze patterns
   ├─▶ Calculate budget limits
   ├─▶ Generate recommendations
   ├─▶ Forecast expenses
   └─▶ Compile final report

5. Main Controller
   ├─▶ Collect all results
   ├─▶ Generate final report
   ├─▶ Save in multiple formats
   └─▶ Return to user
```

## Error Handling Strategy

### Error Categories

1. **Validation Errors**: Invalid data, schema violations
2. **Communication Errors**: A2A failures, timeouts
3. **Tool Errors**: MCP tool unavailable, failures
4. **Processing Errors**: Calculation failures, insufficient data
5. **System Errors**: State corruption, file I/O failures

### Recovery Mechanisms

- **Retry Logic**: Automatic retry with exponential backoff
- **Fallback Strategies**: Default behavior when tools fail
- **Partial Reports**: Return available data on critical errors
- **Error Aggregation**: Collect and report all validation errors
- **State Backup**: Restore from backup on corruption

## Scalability Considerations

### Current Architecture

- Single-node execution
- In-memory state management
- Sequential agent execution
- Synchronous communication

### Future Enhancements

- **Distributed Agents**: Deploy agents on separate nodes
- **Async Processing**: Non-blocking agent execution
- **Persistent State**: Database-backed state management
- **Message Broker**: RabbitMQ/Kafka for A2A communication
- **Horizontal Scaling**: Multiple agent instances
- **Caching Layer**: Redis for frequently accessed data

## Security Considerations

### Current Implementation

- Input validation via Pydantic
- No external network access (local MCP tools)
- File system access restricted to data/output directories
- Logging excludes sensitive financial details

### Recommended Enhancements

- **Encryption**: Encrypt sensitive data at rest
- **Authentication**: API key management for MCP tools
- **Authorization**: Role-based access control
- **Audit Logging**: Track all data access
- **Data Anonymization**: Remove PII from logs
- **Secure Communication**: TLS for A2A messages

## Performance Characteristics

### Typical Performance

- **Transaction Processing**: ~100 transactions/second
- **Categorization**: ~50 transactions/second (with NLP tool)
- **Analysis**: ~1000 transactions in <5 seconds
- **Report Generation**: <2 seconds for typical dataset

### Bottlenecks

1. NLP categorization (external API calls)
2. Visualization generation (image rendering)
3. File I/O for large datasets
4. Sequential agent execution

### Optimization Strategies

- Batch processing for categorization
- Async MCP tool invocation
- Parallel agent execution where possible
- Caching of categorization results
- Streaming file parsing for large datasets

## Testing Strategy

### Test Pyramid

```
                    ┌─────────────┐
                    │ Integration │  (10%)
                    │   Tests     │
                    └─────────────┘
                  ┌─────────────────┐
                  │  Property-Based │  (40%)
                  │     Tests       │
                  └─────────────────┘
              ┌───────────────────────┐
              │     Unit Tests        │  (50%)
              └───────────────────────┘
```

### Test Coverage

- **Unit Tests**: Individual components, specific examples
- **Property Tests**: Universal properties, edge cases
- **Integration Tests**: End-to-end workflows, cross-framework communication

### Testing Tools

- pytest: Test runner
- Hypothesis: Property-based testing
- pytest-cov: Coverage reporting
- pytest-mock: Mocking utilities

## Deployment

### Local Development

```bash
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
pip install -e .
```

### Production Deployment

1. Set up Python environment (3.9+)
2. Install dependencies
3. Configure MCP tool endpoints
4. Set environment variables
5. Run application

### Docker Deployment (Future)

```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["smart-budget-advisor"]
```

## Monitoring and Observability

### Logging

- Structured JSON logs
- Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
- Separate log files for different components
- Log rotation and retention policies

### Metrics (Future)

- Transaction processing rate
- Agent execution time
- MCP tool response time
- Error rates by type
- Memory and CPU usage

### Alerting (Future)

- Critical error notifications
- Performance degradation alerts
- MCP tool availability monitoring
- State corruption detection

## Maintenance and Operations

### Regular Tasks

- Review and rotate logs
- Monitor disk space usage
- Update dependencies
- Review error patterns
- Optimize performance bottlenecks

### Troubleshooting

- Check logs for error details
- Verify MCP tool availability
- Validate input data format
- Review state integrity
- Test with sample data

## Future Roadmap

### Phase 1 (Current)

- ✅ Multi-agent architecture
- ✅ A2A protocol implementation
- ✅ MCP tool integration
- ✅ Property-based testing

### Phase 2 (Next 3 months)

- Web-based UI
- Real-time transaction import
- Advanced anomaly detection
- Machine learning for forecasting

### Phase 3 (6-12 months)

- Mobile application
- Multi-user support
- Cloud deployment
- Advanced analytics dashboard

### Phase 4 (12+ months)

- AI-powered financial coaching
- Integration with banking APIs
- Automated bill payment
- Investment recommendations
