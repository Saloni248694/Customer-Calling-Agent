
# Integration Design – Customer Calling Agent

## 1. Overview

The Customer Calling Agent integrates with an existing home appliance repair booking platform.

Its purpose is to:
- Confirm scheduled customer visits.
- Collect appliance problem details.
- Reschedule or cancel appointments.
- Fill cancelled slots using waiting-list customers.
- Escalate urgent and unclear cases to human representatives.

The current implementation uses mock customer data and text-based calling simulation.

## 2. System Architecture

```mermaid
flowchart TD
    A[Existing Booking Platform]
    B[Integration API]
    C[PostgreSQL Database]
    D[Call Queue]
    E[Telephony Provider]
    F[Webhook Receiver]
    G[LangGraph Workflow]
    H[Calling Agent]
    I[Detail Agent]
    J[FAQ RAG]
    K[Decision Agent]
    L[MongoDB]
    M[Human Review]

    A --> B
    B --> C
    B --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> C
    K --> L
    K --> M
    K --> A
```

## 3. API Design

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/call-jobs | Schedule customer calls |
| POST | /api/v1/webhooks/telephony | Receive customer responses |
| GET | /api/v1/appointments/{id} | Retrieve appointment |
| POST | /api/v1/appointments/{id}/decision | Update appointment |
| GET | /api/v1/human-review | Retrieve escalated cases |
| POST | /api/v1/human-review/{id}/resolve | Resolve escalation |

### Example API request

```json
{
  "appointment_id": 101,
  "customer_id": 201,
  "phone": "9999999999",
  "language": "en"
}
```

### Example response

```json
{
  "status": "accepted",
  "message": "Customer call scheduled successfully"
}
```

## 4. Webhooks

The telephony provider sends events to the webhook receiver.

Supported events:

- call.initiated
- call.answered
- call.completed
- call.no_answer
- call.failed
- customer.input_received

Example webhook:

```json
{
  "event_id": "EVT101",
  "call_id": "CALL101",
  "appointment_id": 101,
  "event_type": "customer.input_received",
  "response": "1",
  "timestamp": "2026-12-28T10:00:00Z"
}
```

Webhook signatures must be validated before processing.

## 5. Database Design

### PostgreSQL

Stores structured relational data.

Tables:

1. customers
2. appointments
3. technicians
4. technician_skills
5. waiting_list
6. call_responses
7. escalations

Why PostgreSQL?

- Supports relational data.
- Supports transactions.
- Provides foreign-key constraints.
- Prevents duplicate technician bookings through unique constraints.
- Maintains consistent appointment information.

Example SQL query:

```sql
SELECT
    t.name AS technician,
    a.visit_date,
    a.slot,
    c.name AS customer,
    c.appliance
FROM appointments a
JOIN customers c
    ON a.customer_id = c.id
JOIN technicians t
    ON a.technician_id = t.id
WHERE a.visit_date = CURRENT_DATE + 1
  AND a.status IN ('scheduled', 'confirmed')
ORDER BY t.name, a.slot;
```

### MongoDB

Stores flexible conversational information.

Collections:

- call_transcripts
- extracted_details
- agent_decision_logs

Example document:

```json
{
  "appointment_id": 101,
  "customer": "Ananya Iyer",
  "language": "en",
  "transcript": [
    {
      "role": "agent",
      "text": "Press 1 to confirm, 2 to cancel."
    },
    {
      "role": "customer",
      "text": "1"
    }
  ],
  "decision": "confirm",
  "reason": "Customer confirmed appointment."
}
```

Example query to find human-review cases:

```javascript
db.agent_decision_logs.find({
    decision: "human_review"
})
```

Why MongoDB?

- Stores flexible JSON documents.
- Supports variable-length transcripts.
- Stores extracted structured information.
- Maintains detailed agent execution logs.

## 6. Double Booking Prevention

A technician must not receive two appointments for the same date and slot.

Use a database-level unique constraint on:

```sql
UNIQUE (technician_id, visit_date, slot)
```

For production, use a partial unique index so cancelled or unassigned appointments do not block availability.

All booking changes must happen inside database transactions.

## 7. Failure Handling

| Failure | Handling |
|---|---|
| Customer does not answer | Save no-answer status |
| Invalid key | Reprompt customer |
| Unclear response | Human escalation |
| Unknown FAQ question | Human follow-up |
| Burning smell or sparks | Urgent escalation |
| Technician unavailable | Retain original appointment |
| Database failure | Roll back transaction |
| Duplicate webhook | Idempotency check |
| Telephony failure | Retry with limits |
| Model failure | Human fallback |

## 8. Security

- Use HTTPS.
- Protect API keys.
- Validate webhook signatures.
- Apply authentication and authorization.
- Never log passwords or API credentials.
- Respect customer do-not-call preferences.
- Obtain consent before making real calls.

## 9. Conclusion

The proposed integration connects the existing booking platform with the three-agent LangGraph workflow.

PostgreSQL manages transactional booking information, while MongoDB stores conversational information.

Human escalation ensures that uncertain and urgent cases are not processed automatically.
