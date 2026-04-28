# Agent-to-Agent (A2A) Protocol Documentation

## Overview

The Agent-to-Agent (A2A) Protocol enables seamless communication between AI agents built with different frameworks (ADK and CrewAI). It provides a standardized message format, schema validation, and reliable delivery mechanisms.

## Protocol Architecture

```
┌─────────────────────┐         A2A Message          ┌─────────────────────┐
│  Transaction        │ ──────────────────────────▶  │  Spending           │
│  Classifier (ADK)   │                              │  Analyzer (CrewAI)  │
└─────────────────────┘                              └─────────────────────┘
                                                               │
                                                               │ A2A Message
                                                               ▼
                                                      ┌─────────────────────┐
                                                      │  Budget             │
                                                      │  Advisor (CrewAI)   │
                                                      └─────────────────────┘
```

## Message Format

### Base Message Structure

All A2A messages follow this base structure:

```python
class A2AMessage(BaseModel):
    message_id: str          # Unique identifier (UUID)
    from_agent: str          # Source agent name
    to_agent: str            # Destination agent name
    timestamp: datetime      # Message creation time
    payload_type: str        # Type of payload data
    payload: dict            # Message payload
```

### Message Types

#### 1. Transaction Message

Sent from Transaction Classifier to Spending Analyzer.

```python
class TransactionMessage(A2AMessage):
    payload_type: str = "categorized_transactions"
    payload: List[CategorizedTransaction]
```

**Example**:
```json
{
    "message_id": "550e8400-e29b-41d4-a716-446655440000",
    "from_agent": "transaction_classifier",
    "to_agent": "spending_analyzer",
    "timestamp": "2024-01-15T10:30:00Z",
    "payload_type": "categorized_transactions",
    "payload": [
        {
            "id": "txn_001",
            "date": "2024-01-15T10:30:00",
            "description": "Whole Foods Market",
            "amount": 125.50,
            "currency": "USD",
            "merchant": "Whole Foods",
            "category": "Groceries",
            "confidence_score": 0.95,
            "normalized_amount_usd": 125.50
        }
    ]
}
```

#### 2. Analysis Message

Sent from Spending Analyzer to Budget Advisor.

```python
class AnalysisMessage(A2AMessage):
    payload_type: str = "analysis_report"
    payload: AnalysisReport
```

**Example**:
```json
{
    "message_id": "660e8400-e29b-41d4-a716-446655440001",
    "from_agent": "spending_analyzer",
    "to_agent": "budget_advisor",
    "timestamp": "2024-01-15T10:35:00Z",
    "payload_type": "analysis_report",
    "payload": {
        "stats": {
            "period_start": "2024-01-01T00:00:00",
            "period_end": "2024-01-31T23:59:59",
            "total_spending": 1250.50,
            "category_totals": {
                "Groceries": 450.25,
                "Dining": 235.80,
                "Transportation": 150.00
            },
            "category_averages": {
                "Groceries": 112.56,
                "Dining": 47.16,
                "Transportation": 50.00
            },
            "transaction_counts": {
                "Groceries": 4,
                "Dining": 5,
                "Transportation": 3
            },
            "top_merchants": [
                ["Whole Foods", 450.25],
                ["Starbucks", 125.50]
            ]
        },
        "anomalies": [
            {
                "transaction": {...},
                "deviation_percentage": 150.5,
                "reason": "Transaction amount 150% above category average",
                "severity": "high"
            }
        ],
        "monthly_trends": {
            "2024-01": {
                "Groceries": 450.25,
                "Dining": 235.80
            }
        },
        "generated_at": "2024-01-15T10:35:00Z"
    }
}
```

## Protocol Implementation

### Sending Messages

```python
from src.utils.a2a_protocol import A2AProtocolHandler
from src.models.financial_models import TransactionMessage, CategorizedTransaction

# Initialize handler
handler = A2AProtocolHandler()

# Create message
message = TransactionMessage(
    message_id=str(uuid.uuid4()),
    from_agent="transaction_classifier",
    to_agent="spending_analyzer",
    timestamp=datetime.now(),
    payload_type="categorized_transactions",
    payload=categorized_transactions
)

# Send message
success = handler.send_message(
    from_agent="transaction_classifier",
    to_agent="spending_analyzer",
    payload=message
)
```

### Receiving Messages

```python
from src.utils.a2a_protocol import A2AProtocolHandler

# Initialize handler
handler = A2AProtocolHandler()

# Receive message
message = handler.receive_message(agent="spending_analyzer")

if message:
    # Validate message schema
    if handler.validate_message(message.dict()):
        # Process message
        transactions = message.payload
        # ... process transactions
```

## Message Validation

### Schema Validation

All messages are validated against Pydantic schemas before transmission:

```python
def validate_message(self, message: dict) -> bool:
    """Validate message against schema."""
    try:
        # Check required fields
        required_fields = ["message_id", "from_agent", "to_agent", 
                          "timestamp", "payload_type", "payload"]
        if not all(field in message for field in required_fields):
            return False
        
        # Validate payload type
        if message["payload_type"] not in VALID_PAYLOAD_TYPES:
            return False
        
        # Validate payload structure
        if message["payload_type"] == "categorized_transactions":
            TransactionMessage(**message)
        elif message["payload_type"] == "analysis_report":
            AnalysisMessage(**message)
        
        return True
    except Exception as e:
        logger.error(f"Message validation failed: {e}")
        return False
```

### Payload Validation

Each payload type has specific validation rules:

**Categorized Transactions**:
- Must be a list of CategorizedTransaction objects
- Each transaction must have valid category
- Confidence scores must be between 0.0 and 1.0
- Amounts must be positive

**Analysis Report**:
- Must contain stats, anomalies, and monthly_trends
- Stats must have valid date range
- Category totals must sum correctly
- Anomalies must reference valid transactions

## Error Handling

### Retry Mechanism

The A2A protocol implements automatic retry with exponential backoff:

```python
def retry_send(self, message: dict, max_retries: int = 3) -> bool:
    """Retry message transmission with exponential backoff."""
    for attempt in range(max_retries):
        try:
            success = self._send_internal(message)
            if success:
                return True
            
            # Exponential backoff: 1s, 2s, 4s
            wait_time = 2 ** attempt
            time.sleep(wait_time)
            
        except Exception as e:
            logger.warning(f"Retry attempt {attempt + 1} failed: {e}")
            if attempt == max_retries - 1:
                logger.error(f"All retry attempts exhausted for message {message['message_id']}")
                return False
    
    return False
```

### Error Types

**1. Validation Errors**
- Invalid message schema
- Missing required fields
- Invalid payload type

**2. Transmission Errors**
- Network timeout
- Connection refused
- Agent not available

**3. Processing Errors**
- Payload deserialization failure
- Schema mismatch
- Data corruption

### Error Response Format

```json
{
    "error": true,
    "error_type": "ValidationError",
    "message": "Invalid message schema",
    "details": {
        "field": "payload",
        "reason": "Missing required field 'category'"
    },
    "timestamp": "2024-01-15T10:30:00Z",
    "message_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

## Cross-Framework Communication

### ADK to CrewAI

```python
# In ADK Agent
from adk import Agent
from src.utils.a2a_protocol import A2AProtocolHandler

class TransactionClassifierAgent(Agent):
    def __init__(self):
        super().__init__()
        self.a2a_handler = A2AProtocolHandler()
    
    def send_to_analyzer(self, transactions):
        message = TransactionMessage(
            message_id=str(uuid.uuid4()),
            from_agent="transaction_classifier",
            to_agent="spending_analyzer",
            timestamp=datetime.now(),
            payload=transactions
        )
        self.a2a_handler.send_message(
            from_agent=self.name,
            to_agent="spending_analyzer",
            payload=message
        )
```

### CrewAI to CrewAI

```python
# In CrewAI Agent
from crewai import Agent, Task
from src.utils.a2a_protocol import A2AProtocolHandler

class SpendingAnalyzerAgent:
    def __init__(self):
        self.a2a_handler = A2AProtocolHandler()
        self.agent = Agent(
            role="Spending Analyzer",
            goal="Analyze spending patterns",
            backstory="Expert financial analyst"
        )
    
    def receive_transactions(self):
        message = self.a2a_handler.receive_message("spending_analyzer")
        return message.payload if message else None
    
    def send_to_advisor(self, analysis):
        message = AnalysisMessage(
            message_id=str(uuid.uuid4()),
            from_agent="spending_analyzer",
            to_agent="budget_advisor",
            timestamp=datetime.now(),
            payload=analysis
        )
        self.a2a_handler.send_message(
            from_agent="spending_analyzer",
            to_agent="budget_advisor",
            payload=message
        )
```

## Message Queue

The A2A protocol uses an in-memory message queue for reliable delivery:

```python
class MessageQueue:
    def __init__(self):
        self._queue = {}  # {agent_name: [messages]}
        self._lock = threading.Lock()
    
    def enqueue(self, agent: str, message: A2AMessage):
        with self._lock:
            if agent not in self._queue:
                self._queue[agent] = []
            self._queue[agent].append(message)
    
    def dequeue(self, agent: str) -> Optional[A2AMessage]:
        with self._lock:
            if agent in self._queue and self._queue[agent]:
                return self._queue[agent].pop(0)
            return None
```

## Monitoring and Logging

All A2A communications are logged for debugging and auditing:

```python
# Message sent
logger.info(f"A2A: Sent message {message_id} from {from_agent} to {to_agent}")

# Message received
logger.info(f"A2A: Received message {message_id} by {to_agent}")

# Validation failed
logger.error(f"A2A: Validation failed for message {message_id}: {error}")

# Retry attempt
logger.warning(f"A2A: Retry attempt {attempt} for message {message_id}")
```

## Best Practices

1. **Always validate messages** before sending and after receiving
2. **Use unique message IDs** (UUID4) for tracking
3. **Include timestamps** for debugging and ordering
4. **Implement idempotency** to handle duplicate messages
5. **Log all communications** for audit trails
6. **Handle errors gracefully** with retries and fallbacks
7. **Test cross-framework** communication thoroughly
8. **Monitor message queue** size to prevent memory issues

## Testing

### Unit Tests

```bash
pytest tests/unit/test_a2a_protocol.py -v
```

### Property-Based Tests

```bash
pytest tests/property/test_a2a_protocol_properties.py -v
```

### Integration Tests

```bash
pytest tests/integration/test_cross_framework_communication.py -v
```

## Troubleshooting

### Message Not Received

1. Check if destination agent is running
2. Verify agent name matches exactly
3. Check message queue for pending messages
4. Review logs for transmission errors

### Validation Failures

1. Verify payload matches expected schema
2. Check for missing required fields
3. Validate data types match schema
4. Review Pydantic validation errors

### Performance Issues

1. Monitor message queue size
2. Check for message processing bottlenecks
3. Optimize payload size if needed
4. Consider async processing for large payloads

## Future Enhancements

- **Async message delivery** for improved performance
- **Message persistence** to disk for recovery
- **Priority queues** for urgent messages
- **Message compression** for large payloads
- **Distributed messaging** for multi-node deployments
