
# Customer Calling Agent – System Architecture

## 1. Introduction

The system uses three AI agents connected through LangGraph.

1. Calling Agent
2. Detail Agent
3. Decision Agent

LangChain provides model and runnable interfaces.

RAG retrieves answers from the FAQ and price list.

## 2. Architecture Diagram

```mermaid
flowchart TD
    A([Start])
    B[Load Appointment]
    C[Calling Agent]
    D{Customer Response}

    E[FAQ Retrieval]
    F[Detail Agent]
    G[Decision Agent]

    H[Confirm Appointment]
    I[Cancel Appointment]
    J[Reschedule Appointment]
    K[Fill Waiting List]

    L[Human Escalation]
    M[(PostgreSQL)]
    N[(MongoDB)]

    A --> B
    B --> C
    C --> D

    D -->|FAQ| E
    E --> C

    D -->|Confirm| F
    D -->|Reschedule| F
    D -->|Cancel| G
    D -->|Invalid / No answer| G
    D -->|Do not call| G

    F --> G

    G -->|Valid confirmation| H
    G -->|Cancellation| I
    I --> K
    G -->|Valid reschedule| J
    G -->|Urgent / Unclear| L

    H --> M
    J --> M
    K --> M
    L --> M

    C --> N
    F --> N
    G --> N
```

## 3. Agent Responsibilities

### Calling Agent

Responsibilities:

- Load customer appointment.
- Generate the opening message.
- Accept customer responses.
- Classify confirmation, cancellation and rescheduling.
- Handle invalid responses.
- Record no-answer events.
- Handle FAQ questions.

### Detail Agent

Responsibilities:

- Extract appliance.
- Extract appliance problem.
- Extract customer landmark.
- Extract preferred time slot.
- Support Hindi and English.
- Generate structured JSON.

Example:

```json
{
  "language": "hi",
  "appliance": "refrigerator",
  "problem": "not cooling",
  "landmark": "City Mall",
  "preferred_slot": "09:00-11:00",
  "urgent": false,
  "complete": true
}
```

### Decision Agent

Responsibilities:

- Validate customer details.
- Check technician skills.
- Check technician availability.
- Confirm appointments.
- Cancel appointments.
- Reschedule appointments.
- Fill cancelled slots from waiting list.
- Escalate urgent and unclear cases.

## 4. LangGraph Workflow

LangGraph manages the workflow using shared AgentState.

The graph contains:

- Calling node.
- Detail node.
- Decision node.
- Conditional routing.
- Human escalation path.

The shared state passes customer information and agent decisions between nodes.

## 5. RAG Architecture

The RAG system uses:

- data/faq.md
- data/price_list.json

Workflow:

```text
Customer Question
       |
       v
Question Processing
       |
       v
FAQ Retrieval
       |
       v
Relevant Context
       |
       v
Answer Generation
       |
       v
Customer Response
```

If reliable information is unavailable, the system informs the customer and requests human assistance.

## 6. Database Architecture

### PostgreSQL

Stores:

- Customers
- Appointments
- Technicians
- Waiting list
- Call responses

### MongoDB

Stores:

- Conversation transcripts
- Extracted JSON
- Agent decision logs

## 7. LangSmith

LangSmith can trace:

- Agent execution.
- Model inputs and outputs.
- Workflow errors.
- Execution latency.
- Intermediate steps.

Tracing is enabled using environment variables and actual LangSmith credentials.

## 8. Safety

Urgent reports such as gas smell, smoke or burning smell are sent for human review.

The system does not automatically assign a technician to urgent cases.
