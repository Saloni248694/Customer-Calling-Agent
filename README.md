# AI-Powered Customer Calling Agent
### AI/ML Intern Assignment – Voice AI Agent

A multi-agent customer calling and appointment management system for a home appliance repair service. The system simulates customer calls, confirms repair visits, collects appliance details, manages technician availability, fills cancelled appointments from a waiting list, and escalates unclear or urgent cases to human representatives.

**Project type:** AI/ML Intern Assignment  
**Language:** Python 3.11+  
**Database:** PostgreSQL and MongoDB  
**Agent framework:** LangGraph and LangChain  
**Knowledge retrieval:** ChromaDB  
**Interface:** Text simulation and Streamlit dashboard

---

## 1. Project Overview

The home appliance repair service has:

- 10 initially booked customer visits.
- 3 technicians with different appliance skills.
- 4 customers on a waiting list.
- 4 available appointment time slots.

The purpose of this project is to automate appointment confirmation through an AI-based calling workflow.

The system uses three main agents:

1. **Calling Agent:** Simulates a customer phone call and identifies whether the customer wants to confirm, cancel, reschedule, or request additional information.
2. **Detail Agent:** Extracts appliance problems, landmarks, preferred time slots, and language from English or Hindi customer responses.
3. **Decision Agent:** Checks technician skills and availability, confirms or reschedules visits, fills cancelled slots from the waiting list, and escalates cases requiring human intervention.

The agents are connected using LangGraph.

All customer information and appointments are mock data for demonstration purposes.

---

## 2. System Architecture

```text
                Customer
                   |
                   v
             Calling Agent
                   |
          Classify customer reply
                   |
          +--------+---------+
          |        |         |
        Confirm  Cancel   Reschedule
          |        |         |
          v        v         |
       Detail   Decision     |
       Agent      Agent      |
          |        |         |
          v        |         |
    Extract details|         |
          |        |         |
          +--------+---------+
                   |
                   v
             Decision Agent
                   |
          +--------+---------+
          |        |         |
       Confirm  Reschedule Cancel
          |        |         |
          v        v         v
       Validate technician availability
                   |
          +--------+---------+
          |                  |
       Available        Unavailable
          |                  |
          v                  v
     Update booking     Human review
          |
          v
     Save results
          |
          +------------------+
                   |
             PostgreSQL
             MongoDB
```

### Human Handoff

Cases are sent for human review when:

- The customer reports a safety issue.
- Customer details are incomplete.
- The requested time is unclear.
- The requested technician is unavailable.
- The customer gives repeated invalid inputs.
- The FAQ system cannot find a reliable answer.

---

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| LangGraph | Agent workflow, state management and conditional routing |
| LangChain | Runnable components, model integration and structured extraction |
| PostgreSQL | Structured customer, appointment and technician data |
| SQLAlchemy | Database ORM |
| MongoDB | Call transcripts and agent decision logs |
| ChromaDB | Vector database for FAQ and price retrieval |
| LangSmith | Agent tracing and debugging |
| Streamlit | Dashboard |
| FastAPI | API integration layer |
| Pydantic | Configuration and data validation |

### Mock LLM Mode

The project includes a rule-based mock model in `app/agents/mock_llm.py`.

This allows the workflow to run without an external model API key.

The mock implementation supports English and Hindi text classification, appliance recognition, problem extraction, landmark extraction, time-slot recognition and safety detection.

**Important:** Mock mode is used for local demonstrations. It should not be described as a production LLM deployment.

---

## 4. Project Structure

```text
Customer Calling Agent/
│
├── app/
│   ├── agents/
│   │   ├── calling.py
│   │   ├── decision.py
│   │   ├── detail.py
│   │   ├── mock_llm.py
│   │   └── retriever.py
│   │
│   ├── dashboard/
│   │   └── dashboard.py
│   │
│   ├── db/
│   │   ├── models.py
│   │   ├── mongo.py
│   │   └── postgres.py
│   │
│   ├── graph/
│   │   ├── state.py
│   │   ├── storage.py
│   │   └── workflow.py
│   │
│   ├── rag/
│   │   ├── embeddings.py
│   │   └── ingest.py
│   │
│   ├── config.py
│   └── seed.py
│
├── data/
│   ├── customers.json
│   ├── faq.md
│   ├── price_list.json
│   ├── technicians.json
│   └── waitlist.json
│
├── tests/
│   ├── test_agents.py
│   └── test_db.py
│
├── chroma_data/
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

Generated folders such as `chroma_data`, `.venv`, `__pycache__` and `.pytest_cache` should not be committed.

---

## 5. Installation and Setup

### Prerequisites

- Python 3.11 or newer.
- PostgreSQL.
- MongoDB.
- Git (optional).

### Step 1: Clone or open the project

```bash
git clone <your-repository-url>
cd "Customer Calling Agent"
```

Alternatively, open the existing project directory.

### Step 2: Create a virtual environment

Windows:

```bash
python -m venv .venv
```

Activate it:

```bash
.venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file in the project root.

Example configuration:

```env
LLM_MODE=mock

DATABASE_URL=postgresql+pg8000://postgres:YOUR_PASSWORD@localhost:5432/customer_calling_agent

MONGO_URI=mongodb://localhost:27017/

MONGO_DATABASE=customer_calling_agent

LANGCHAIN_TRACING_V2=false

LANGCHAIN_API_KEY=

LANGCHAIN_PROJECT=customer-calling-agent
```

Replace the PostgreSQL password with your local database password.

Do not upload real credentials or API keys to GitHub.

Check `app/config.py`, `app/db/postgres.py` and `app/db/mongo.py` for the exact environment variable names expected by your implementation.

### Step 5: Start database services

Ensure PostgreSQL and MongoDB are running.

Create the PostgreSQL database:

```sql
CREATE DATABASE customer_calling_agent;
```

### Step 6: Initialize mock data

Run:

```bash
python -m app.seed
```

This initializes the demonstration data according to the project's seed implementation.

### Step 7: Initialize the FAQ vector database

Run:

```bash
python -m app.rag.ingest
```

This reads the FAQ and price list and indexes the documents into ChromaDB.

---

## 6. Running the Agents

### Run a customer call simulation

Example:

```bash
python -m app.graph.workflow --appointment 1 --reply "1" --reply "AC is not cooling, near City Mall"
```

The system processes the replies through the calling, detail and decision agents.

### Example cancellation

```bash
python -m app.graph.workflow --appointment 2 --reply "2"
```

### Example rescheduling

```bash
python -m app.graph.workflow --appointment 3 --reply "3" --reply "Washing machine is not spinning, landmark: City Mall, preferred_slot: 14:00-16:00"
```

Use appointment IDs that exist in your seeded database.

### Run the dashboard

```bash
streamlit run app/dashboard/dashboard.py
```

The dashboard provides a visual interface for inspecting the project, subject to the implemented dashboard features.

---

## 7. Agent Responsibilities

### 7.1 Calling Agent

File: `app/agents/calling.py`

The Calling Agent:

- Loads customer and appointment information.
- Generates the initial call message.
- Requests confirmation, cancellation or rescheduling.
- Classifies customer responses.
- Handles invalid menu choices.
- Answers FAQ questions through retrieval.
- Detects safety-related language.
- Records the conversation turns.

Example opening:

"Hello Ananya. Your AC repair visit is scheduled for tomorrow. Reply 1 to confirm, 2 to cancel, or 3 to reschedule."

### 7.2 Detail Agent

File: `app/agents/detail.py`

The Detail Agent extracts:

- Appliance type.
- Appliance problem.
- Address landmark.
- Preferred appointment slot.
- Customer language.
- Urgent safety indicators.

Example customer response:

"Fridge thanda nahi kar raha, landmark City Mall."

Expected structured output:

```json
{
  "language": "hi",
  "appliance": "refrigerator",
  "problem": "फ्रिज ठंडा नहीं कर रहा",
  "landmark": "City Mall",
  "preferred_slot": "09:00-11:00",
  "urgent": false,
  "complete": true
}
```

The exact output depends on the information provided and the existing booking details.

### 7.3 Decision Agent

File: `app/agents/decision.py`

The Decision Agent:

- Checks technician appliance skills.
- Checks technician availability.
- Confirms appointments.
- Reschedules appointments.
- Cancels appointments.
- Assigns eligible waiting-list customers to freed slots.
- Sends urgent or unclear cases for human review.

Available slots:

| Slot |
|---|
| 09:00-11:00 |
| 11:00-13:00 |
| 14:00-16:00 |
| 16:00-18:00 |

A technician must have the required appliance skill and an available slot.

The database also has a unique technician/date/slot constraint to prevent duplicate bookings.

---

## 8. Database Design

The system uses PostgreSQL and MongoDB for different kinds of information.

### PostgreSQL

PostgreSQL stores structured relational information:

- Customers.
- Appointments.
- Technicians.
- Waiting-list entries.
- Escalations and structured scheduling records, where implemented.

Why PostgreSQL?

These records have relationships and require consistent updates. Appointment scheduling also needs database constraints to prevent the same technician from being assigned to two appointments in the same slot.

### MongoDB

MongoDB stores flexible conversation information:

- Call transcripts.
- Extracted customer JSON.
- Agent decision logs.
- Human handoff records, where implemented.

Why MongoDB?

Conversation records can vary in structure depending on the customer response, language and agent outcome. MongoDB supports flexible document storage.

### Scheduling Safety

A unique database constraint protects the technician, date and time-slot combination.

Before assignment, the Decision Agent checks:

1. Technician skill compatibility.
2. Technician availability.
3. Existing appointment conflicts.

The database constraint provides an additional protection against duplicate bookings.

### SQL Query: Tomorrow's Schedule

Example query:

```sql
SELECT
    a.visit_date,
    a.slot,
    t.name AS technician_name,
    c.name AS customer_name,
    c.appliance,
    a.status
FROM appointments a
JOIN technicians t
    ON a.technician_id = t.id
JOIN customers c
    ON a.customer_id = c.id
WHERE a.visit_date = CURRENT_DATE + INTERVAL '1 day'
  AND a.status IN ('scheduled', 'confirmed', 'rescheduled')
ORDER BY
    t.name,
    a.slot;
```

Note: Adjust table and column names if they differ from `app/db/models.py`.

### MongoDB Query: Find Human Review Cases

Example:

```javascript
db.agent_decision_logs.find({
    $or: [
        { status: "escalated" },
        { outcome: "human_handoff" }
    ]
})
```

The actual collection name and document field names should match `app/db/mongo.py` and the persistence implementation.

---

## 9. RAG: FAQ and Price Retrieval

The project contains a small FAQ and price list.

Files:

```text
data/faq.md
data/price_list.json
```

The documents are indexed using ChromaDB.

### Retrieval Workflow

```text
Customer Question
       |
       v
FAQ Retriever
       |
       v
ChromaDB Similarity Search
       |
       v
Relevance Check
       |
   +---+---+
   |       |
Relevant  Not Relevant
   |       |
   v       v
Answer   Human Review
```

The retriever uses:

- ChromaDB.
- LangChain document retrievers.
- FeatureHashEmbeddings.
- Similarity scoring.
- Lexical relevance checks.

If a reliable answer cannot be found, the system does not invent a price or service policy. It asks for human assistance.

**Price disclaimer:** All prices in the demonstration price list are illustrative and are not actual company quotations.

---

## 10. Required Test Scenarios

The following scenarios are required by the assignment.

| No. | Customer behaviour | Expected handling |
|---|---|---|
| 1 | Presses 7 | Invalid input message and human review after repeated invalid input |
| 2 | Does not answer | Record no-answer outcome and preserve booking |
| 3 | Presses 1, then says they will not be home | Detect conflict and avoid blindly confirming |
| 4 | Says sometime after lunch, maybe | Treat the preferred slot as unclear and escalate |
| 5 | Requests an already occupied slot | Keep original booking |
| 6 | Reports burning smell | Urgent human review; no automatic assignment |
| 7 | Asks unknown repair cost | FAQ fallback and human review |
| 8 | Says do not call again | Record do-not-call preference and preserve appointment |

These are the acceptance scenarios. Individual end-to-end test results should be recorded after running each scenario.

---

## 11. Automated Testing

The project includes:

```text
tests/test_agents.py
tests/test_db.py
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

### Current Verified Test Result

The latest test run completed successfully:

```text
Ran 25 tests in 7.573s

OK
```

The tests cover:

- Cancellation and waiting-list replacement.
- Technician skill and availability.
- Confirmation.
- Rescheduling.
- Busy-slot protection.
- Do-not-call handling.
- FAQ responses.
- Hindi and English extraction.
- Safety escalation.
- Invalid inputs.
- Database connections.
- Unique technician-slot constraint.

Passing these 25 tests does not by itself establish that all eight assignment acceptance scenarios have passed end-to-end.

---

## 12. LangSmith Observability

LangSmith is included in the project dependencies.

It can be used to trace:

- Calling Agent execution.
- Detail extraction.
- Decision Agent execution.
- Workflow routing.
- Errors and human handoffs.

To enable tracing, configure:

```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_api_key
LANGCHAIN_PROJECT=customer-calling-agent
```

Run a successful example and an unsuccessful or escalated example.

Required submission evidence:

1. One successful LangSmith trace.
2. One failed or human-handoff LangSmith trace.

**Status:** Trace screenshots or shareable links must be added after capturing actual runs. Do not use fabricated trace links.

---

## 13. Fine-Tuning Data

No model training is required.

The assignment requires 10 sample examples in JSONL format to demonstrate how Hindi and English customer responses map into structured JSON.

Expected location:

```text
data/training_examples.jsonl
```

Each line should contain one independent JSON object with:

- Input customer text.
- Language.
- Expected structured output.

Example:

```json
{"input":"AC is not cooling, landmark near City Mall","output":{"language":"en","appliance":"ac","problem":"not cooling","landmark":"City Mall","preferred_slot":"09:00-11:00","urgent":false,"complete":true}}
```

Add 9 more examples covering Hindi, English, appliance problems, scheduling and urgent cases.

The JSONL file should be validated before submission.

---

## 14. Integration Design

The system can be integrated with an existing home appliance booking platform.

### Proposed API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/calls/start` | Start appointment confirmation |
| POST | `/api/calls/webhook` | Receive telephony response |
| GET | `/api/appointments/{id}` | Retrieve appointment |
| PATCH | `/api/appointments/{id}` | Update appointment |
| GET | `/api/technicians/availability` | Check technician availability |
| POST | `/api/escalations` | Create human-review request |

These are proposed integration endpoints, not claims that all endpoints are currently implemented.

### Webhooks

The telephony provider can send webhook events for:

- Call initiated.
- Call answered.
- Key pressed.
- Speech received.
- Call completed.
- No answer.
- Call failed.

### Failure Handling

| Failure | Handling |
|---|---|
| Customer does not answer | Save no-answer result |
| Invalid key | Ask again, then escalate |
| Speech recognition fails | Request repetition or human review |
| FAQ unavailable | Human review |
| Technician unavailable | Preserve original booking |
| Database error | Return safe error and log internally |
| Duplicate booking | Reject conflicting assignment |
| Urgent safety issue | Human intervention |

### Integration Flow

```text
Existing Booking Platform
          |
          v
      API Layer
          |
          v
    Calling Service
          |
          v
      LangGraph
          |
    +-----+------+
    |            |
    v            v
 PostgreSQL    MongoDB
    |            |
    +-----+------+
          |
          v
  Updated Appointment
          |
          v
 Existing Booking Platform
```

A real telephony integration should only call customers who have given appropriate consent. The current project uses text simulation and mock customer data.

---

## 15. Security and Privacy

- Use mock customer information for demonstrations.
- Store credentials in environment variables.
- Do not commit `.env`.
- Do not publish real phone numbers or personal addresses.
- Apply access controls to appointment and transcript data.
- Log errors without exposing database credentials.
- Respect do-not-call requests.
- Escalate urgent safety reports to a human.

---

## 16. Current Project Status

### Verified

- Three-agent workflow structure.
- LangGraph conditional routing.
- English and Hindi mock extraction.
- FAQ and price retrieval implementation.
- PostgreSQL and MongoDB integration modules.
- Technician skill and availability checks.
- Cancellation and waiting-list replacement logic.
- Unique technician-slot database constraint.
- 25 automated tests passing.

### Remaining verification and submission work

- Verify all eight assignment scenarios end-to-end.
- Create and validate 10 JSONL examples.
- Verify MongoDB transcript and decision-log persistence.
- Capture one successful and one failed/handoff LangSmith trace.
- Complete integration design diagram and documentation evidence.
- Record the three-minute demo video.
- Verify final README instructions against the actual database configuration.

---

## 17. Demo Video Plan (3 Minutes)

**0:00–0:30 – Introduction**

Explain the problem and show the project structure.

**0:30–1:00 – Calling Agent**

Show a simulated customer confirmation and cancellation.

**1:00–1:30 – Detail Agent**

Demonstrate English and Hindi extraction into structured JSON.

**1:30–2:10 – Decision Agent**

Demonstrate technician assignment, cancellation replacement and busy-slot protection.

**2:10–2:40 – RAG and Human Handoff**

Ask an FAQ question and demonstrate an urgent or unanswered question.

**2:40–3:00 – Databases and Testing**

Show PostgreSQL, MongoDB, LangSmith evidence and the passing test suite.

---

## 18. Conclusion

This project demonstrates a multi-agent workflow for automated home appliance repair appointment management.

It combines conversational input handling, structured information extraction, retrieval-based FAQ answering, technician scheduling, waiting-list management and human escalation.

The architecture uses LangGraph to coordinate agents and PostgreSQL and MongoDB to maintain operational and conversational data.

The implementation is designed as a mock-data demonstration and can be extended with a real LLM, speech recognition, telephony provider and existing booking platform APIs.

---

**Project:** Customer Calling Agent  
**Assignment:** AI/ML Intern – Voice AI Agent  
**Implementation:** Python, LangGraph, LangChain, PostgreSQL, MongoDB and ChromaDB